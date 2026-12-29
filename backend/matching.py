import io
import os
import re
import unicodedata
from functools import lru_cache
from math import exp, radians, cos, hypot

import cv2
import numpy as np
from fastapi import HTTPException
from PIL import Image, ImageOps
from sklearn.feature_extraction.text import HashingVectorizer
from sqlalchemy import text

lexical = HashingVectorizer(
    analyzer="char_wb", ngram_range=(3, 5), n_features=2048, alternate_sign=False
)


def clean_photo(raw):
    if not raw:
        return None
    if len(raw) > 5 * 1024**2:
        raise HTTPException(413, "Image exceeds 5 MB")
    try:
        with Image.open(io.BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as im:
            if im.width * im.height > 16000000:
                raise ValueError()
            photo = ImageOps.exif_transpose(im).convert("RGB")
            photo.thumbnail((960, 960))
            buf = io.BytesIO()
            photo.save(buf, "JPEG", quality=86)
            return buf.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422, "Choose a valid JPEG, PNG or WebP up to 16 MP")


TEXT_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
IMAGE_MODEL = "sentence-transformers/clip-ViT-B-32"
ALERT_THRESHOLD = 55


@lru_cache(maxsize=4)
def load_encoder(name, download=False):
    """Only explicit setup may fetch weights. Local overrides must be directories."""
    from pathlib import Path
    from sentence_transformers import SentenceTransformer

    key = "MINILM_DIR" if name == TEXT_MODEL else "CLIP_DIR"
    directory = os.getenv(key)
    if directory and not Path(directory).is_dir():
        raise ValueError(f"{key} must name a local model directory")
    return SentenceTransformer(
        directory or name,
        local_files_only=bool(directory) or not download,
        trust_remote_code=False,
    )


def models():
    return load_encoder(TEXT_MODEL), load_encoder(IMAGE_MODEL)


def normalized(values):
    vector = np.asarray(values, dtype=np.float32)
    norm = np.linalg.norm(vector)
    if vector.ndim != 1 or not np.isfinite(norm) or norm <= 0:
        raise ValueError("Invalid embedding")
    return (vector / norm).tolist()


def edge_profile(rgb):
    gray = cv2.resize(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), (96, 96))
    edges = cv2.Canny(gray, 60, 140)
    if np.count_nonzero(edges) < 32:
        return None
    return normalized(cv2.resize(edges, (8, 8), interpolation=cv2.INTER_AREA).flatten())


def encode(report):
    title = f"{report.title} {report.category} {report.description}"
    title += " " + " ".join(
        getattr(report, k, "") or "" for k in ("brand", "colour", "distinctive")
    )
    image = None
    if report.photo:
        try:
            with Image.open(
                io.BytesIO(report.photo), formats=["JPEG", "PNG", "WEBP"]
            ) as source:
                if source.width * source.height > 16000000:
                    raise ValueError()
                image = source.convert("RGB")
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
            raise HTTPException(
                422, "Unreadable report photo. Replace it before indexing."
            ) from exc
    mode = os.getenv("MATCH_ENGINE", "local")
    visual = None
    edges = None
    if mode == "semantic":
        try:
            language, clip = models()
            words = normalized(language.encode(title, normalize_embeddings=True))
            if len(words) != 384:
                raise ValueError("Incorrect MiniLM dimensions")
            if image:
                visual = normalized(clip.encode(image, normalize_embeddings=True))
                if len(visual) != 512:
                    raise ValueError("Incorrect CLIP dimensions")
        except Exception as exc:
            raise HTTPException(
                503, "Semantic models unavailable. Check model setup."
            ) from exc
    elif mode == "local":
        words = lexical.transform([title]).toarray()[0].tolist()
        if image:
            rgb = np.array(image)
            edges = edge_profile(rgb)
            hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
            hist = cv2.calcHist(
                [hsv], [0, 1, 2], None, [12, 4, 4], [0, 180, 0, 256, 0, 256]
            )
            visual = normalized(hist.flatten())
    else:
        raise HTTPException(503, "Unknown matching engine")
    return dict(mode=mode, text=words, image=visual, edges=edges)


def vector_available(db):
    return (
        db.bind.dialect.name == "postgresql"
        and os.getenv("PGVECTOR") != "off"
        and db.scalar(
            text(
                "SELECT to_regtype('vector') IS NOT NULL AND EXISTS (SELECT 1 FROM pg_extension WHERE extname='vector')"
            )
        )
    )


def similarity(db, a, b, pg):
    if len(a) != len(b):
        raise HTTPException(409, "Embedding dimensions differ. Reindex reports.")
    if not any(a) or not any(b):
        return 0.0
    if pg:
        score = db.scalar(
            text("SELECT 1 - (CAST(:a AS vector) <=> CAST(:b AS vector))"),
            {"a": str(a), "b": str(b)},
        )
    else:
        score = np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.clip(score, 0, 1)) if np.isfinite(score) else 0.0


def phrase(value):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", value).casefold()))


def compare(db, left, right, pg, *, baseline=False):
    a, b = left.features, right.features
    if a["mode"] != b["mode"]:
        raise HTTPException(409, "Reindex reports after changing matching engines")
    days = abs((left.day - right.day).days)
    factors = {"text": similarity(db, a["text"], b["text"], pg), "date": exp(-days / 7)}
    notes = [f"{days} day apart" if days == 1 else f"{days} days apart"]
    if a["image"] and b["image"]:
        factors["image"] = similarity(db, a["image"], b["image"], pg)
        if a.get("edges") and b.get("edges"):
            shape = similarity(db, a["edges"], b["edges"], False)
            factors["image"] = 0.65 * factors["image"] + 0.35 * shape
            notes.append("Compared colour and edge layout")
    else:
        notes.append("Photo comparison unavailable")
    if left.lat is not None and right.lat is not None:
        digits = (
            2 if getattr(left, "org_id", None) != getattr(right, "org_id", None) else 3
        )
        lat1, lat2, lon1, lon2 = [
            round(v, digits) for v in (left.lat, right.lat, left.lng, right.lng)
        ]
        delta = (lon1 - lon2 + 180) % 360 - 180
        meters = 111320 * hypot(lat1 - lat2, delta * cos(radians((lat1 + lat2) / 2)))
        factors["location"] = exp(-meters / 500)
        notes.append(f"Pins about {round(meters)} m apart")
    else:
        place = (
            phrase(left.location)
            if getattr(left, "org_id", None) == getattr(right, "org_id", None)
            else ""
        )
        factors["location"] = float(bool(place) and place == phrase(right.location))
        notes.append(
            "Same place name" if factors["location"] else "Different place names"
        )
    weights = dict(text=40, image=35, date=10, location=15)
    total = sum(weights[k] * v for k, v in factors.items()) / sum(
        weights[k] for k in factors
    )
    checks = {}
    for attr in ("brand", "colour"):
        first, second = [phrase(getattr(obj, attr, "") or "") for obj in (left, right)]
        if not first or not second:
            notes.append(attr.capitalize() + " missing")
        elif first == second:
            checks["same_" + attr] = True
            notes.append("Same " + attr)
        else:
            total *= 0.85
            checks["attribute_conflict"] = True
            notes.append("Different " + attr + " reduced the score")
    categories = {phrase(left.category), phrase(right.category)}
    category_conflict = len(categories) > 1 and not categories.intersection(
        {"", "other"}
    )
    if category_conflict:
        total *= 0.65
        notes.append("Different categories reduced the score")
    if a["mode"] == "local" and factors["text"] < 0.2 and "image" in factors:
        total = min(total, 0.49)
        notes.append("Limited text overlap limits the score to 49% or less")
    checks["category_conflict"] = bool(category_conflict)
    checks["same_category"] = len(categories) == 1 and not categories.intersection(
        {"", "other"}
    )
    if checks["same_category"]:
        notes.append("Same item category")
    checks["sparse"] = all(
        not (
            set(phrase(getattr(obj, "description", "") or "").split())
            - set(phrase(obj.title + " " + obj.category).split())
            - {
                "unknown",
                "none",
                "details",
                "no",
                "other",
                "available",
                "lost",
                "found",
                "item",
            }
        )
        for obj in (left, right)
    )
    review = []
    if not baseline:
        # The event dates describe loss and discovery, irrespective of submission order.
        if {getattr(left, "kind", None), getattr(right, "kind", None)} == {
            "lost",
            "found",
        }:
            lost, found = (left, right) if left.kind == "lost" else (right, left)
            if (lost.day - found.day).days > 1:
                if a["mode"] == "semantic":
                    total *= 0.85
                checks["reversed"] = True
                review.append(
                    "Found more than a day before loss"
                    + (", score reduced" if a["mode"] == "semantic" else "")
                )
            if category_conflict:
                review.append("Conflicting categories")
            if a["mode"] == "semantic" and round(factors["text"] * 100) < 55:
                review.append("Limited text similarity")
    notes.extend(review)
    result = dict(
        checks=checks,
        score=round(total * 100),
        reasons={k: round(v * 100) for k, v in factors.items()},
        engine=a["mode"],
        explanation=notes,
    )
    result["manual_review_only"] = (
        not baseline and _pair_decision(result, ALERT_THRESHOLD, False)[0] != "strong"
    )
    return result


def _pair_decision(result, threshold, phase3):
    s = result["reasons"]
    checks = result.get("checks", {})
    semantic = result["engine"] == "semantic"
    if checks.get("category_conflict") and (semantic or not phase3):
        return (
            "incompatible",
            "Different item categories. Check the reports before proceeding.",
        )
    if checks.get("reversed") and (semantic or not phase3):
        return "uncertain", "The discovery predates the loss. Verify the dates."
    if phase3:
        if (semantic and s["text"] < 55) or result["score"] < 55:
            return "uncertain", "Below the previous alert threshold."
        return "strong", "Previous notification rule."
    if result["score"] < 40:
        return "incompatible", "Insufficient overall similarity."
    if checks.get("attribute_conflict"):
        return "uncertain", "Check the conflicting brand or colour."
    if checks.get("sparse"):
        return (
            "uncertain",
            "Both descriptions lack detail. Compare identifying features.",
        )
    if s["text"] < (40 if semantic else 20):
        return (
            "uncertain",
            "Too little text support. A similar photo alone is insufficient.",
        )
    if semantic and s["text"] < 55:
        if not (
            checks.get("same_brand")
            and s.get("image", 0) >= 80
            and s["date"] >= 65
            and s["location"] >= 80
        ):
            return "uncertain", "Weak text similarity needs independent support."
        reason = "Matching brand, photo, location and date support a weaker text match."
    else:
        reason = "Text and overall similarity meet the notification criteria."
    if result["score"] >= threshold:
        return "strong", reason
    if (
        semantic
        and "image" not in s
        and checks.get("same_category")
        and s["text"] >= 55
        and s["date"] >= 65
        and result["score"] >= threshold - 10
    ):
        return (
            "strong",
            "Without a photo, matching category, text and close dates support this suggestion.",
        )
    return "uncertain", "Overall similarity needs a closer check."


def decisions(ranked, *, threshold=ALERT_THRESHOLD, phase3=False):
    """Classify the ranked window without changing rank, scores or the input."""
    assessed = []
    for i, (row, result) in enumerate(ranked):
        tier, reason = _pair_decision(result, threshold, phase3)
        if i >= 5 and tier == "strong":
            tier, reason = (
                "uncertain",
                "Only the first five candidates qualify for alerts.",
            )
        assessed.append((row, result, tier, reason))
    eligible = [result for _, result, tier, _ in assessed if tier == "strong"]
    for row, result, tier, reason in assessed:
        signals = result["reasons"]
        if tier == "strong":
            for alternative in eligible:
                evidence = alternative["reasons"]
                if (
                    alternative["score"] <= result["score"]
                    or evidence.keys() != signals.keys()
                    or evidence["text"] <= signals["text"]
                ):
                    continue
                if result["engine"] == "semantic":
                    if evidence["date"] < signals["date"]:
                        continue
                    if (
                        not phase3
                        and alternative["score"] - result["score"] <= 5
                        and result.get("checks", {}).get("same_brand")
                        and min(
                            signals.get("image", 0),
                            signals["location"],
                            signals["date"],
                        )
                        >= 80
                    ):
                        reason = "Despite a close alternative, the brand, photo, place and date support this suggestion."
                        continue
                elif any(evidence[k] < value for k, value in signals.items()):
                    continue
                tier, reason = (
                    "uncertain",
                    "A stronger candidate has better text and overall similarity.",
                )
                break
        public_result = result.copy()
        public_result.pop("checks", None)
        yield (
            row,
            dict(
                public_result,
                decision=tier,
                decision_reason=reason,
                manual_review_only=tier != "strong",
            ),
        )


def alert_candidates(
    ranked, *, baseline=False, threshold=ALERT_THRESHOLD, phase3=False
):
    if baseline:
        yield from ((r, s) for r, s in ranked[:5] if s["score"] >= ALERT_THRESHOLD)
        return
    for row, result in decisions(ranked[:5], threshold=threshold, phase3=phase3):
        if result["decision"] == "strong":
            yield row, result


def inference_status():
    """Run the same preprocessing and encoders as report submission on synthetic input."""
    from types import SimpleNamespace

    mode = os.getenv("MATCH_ENGINE", "local")
    if mode == "local":
        return {"engine": mode}
    if mode != "semantic":
        raise RuntimeError("Unknown MATCH_ENGINE")
    sample = io.BytesIO()
    Image.new("RGB", (96, 64), "navy").save(sample, "PNG")
    features = encode(
        SimpleNamespace(
            title="Blue wallet",
            category="Wallets",
            description="Leather card holder",
            photo=clean_photo(sample.getvalue()),
        )
    )
    return {
        "engine": features["mode"],
        "startup_probe": "synthetic",
        "text": {"model": TEXT_MODEL, "dimensions": len(features["text"])},
        "image": {"model": IMAGE_MODEL, "dimensions": len(features["image"])},
    }

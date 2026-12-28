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
    for attr in ("brand", "colour"):
        first, second = [phrase(getattr(obj, attr, "") or "") for obj in (left, right)]
        if not first or not second:
            notes.append(attr.capitalize() + " missing")
        elif first == second:
            notes.append("Same " + attr)
        else:
            total *= 0.85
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
    review = []
    if a["mode"] == "semantic" and not baseline:
        # The event dates describe loss and discovery, irrespective of submission order.
        if {left.kind, right.kind} == {"lost", "found"}:
            lost, found = (left, right) if left.kind == "lost" else (right, left)
            if (lost.day - found.day).days > 1:
                total *= 0.85
                review.append("Found more than a day before loss, score reduced")
            if category_conflict:
                review.append("Conflicting categories")
            if round(factors["text"] * 100) < ALERT_THRESHOLD:
                review.append("Insufficient text support")
    notes.extend(reason + " (manual review only)" for reason in review)
    return dict(
        manual_review_only=bool(review),
        score=round(total * 100),
        reasons={k: round(v * 100) for k, v in factors.items()},
        engine=a["mode"],
        explanation=notes,
    )


def alert_candidates(ranked, *, baseline=False):
    """Filter only outbound alerts. Never remove a result from the match list."""
    eligible = [
        (row, result)
        for row, result in ranked[:5]
        if result["score"] >= ALERT_THRESHOLD
        and (baseline or not result.get("manual_review_only"))
    ]
    for row, result in eligible:
        signals = result["reasons"]

        def stronger(alternative):
            evidence = alternative["reasons"]
            return (
                alternative["score"] > result["score"]
                and evidence.keys() == signals.keys()
                and evidence["text"] > signals["text"]
                and (
                    evidence["date"] >= signals["date"]
                    if result["engine"] == "semantic"
                    else all(evidence[k] >= value for k, value in signals.items())
                )
            )

        if baseline or not any(stronger(other) for _, other in eligible):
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

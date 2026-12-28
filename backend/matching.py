import io
import os
from functools import lru_cache
from math import exp, radians, cos, hypot

import cv2
import numpy as np
from fastapi import HTTPException
from PIL import Image, ImageOps
from sklearn.feature_extraction.text import HashingVectorizer
from sqlalchemy import text

lexical = HashingVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                            n_features=2048, alternate_sign=False)


def clean_photo(raw):
    if not raw:
        return None
    if len(raw) > 5 * 1024 ** 2:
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
    except (OSError, ValueError, Image.DecompressionBombError):
        raise HTTPException(422, "Choose a valid JPEG, PNG or WebP up to 16 MP")


@lru_cache(maxsize=1)
def models():
    from sentence_transformers import SentenceTransformer
    return (SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2"),
            SentenceTransformer("sentence-transformers/clip-ViT-B-32"))


def encode(report):
    title = f"{report.title} {report.category} {report.description}"
    image = Image.open(io.BytesIO(report.photo)) if report.photo else None
    mode = os.getenv("MATCH_ENGINE", "local")
    visual = None
    if mode == "semantic":
        try:
            language, clip = models()
            words = language.encode(title, normalize_embeddings=True)
            if image:
                visual = clip.encode(image, normalize_embeddings=True)
        except Exception as exc:
            raise HTTPException(503, "Semantic models unavailable. Check model setup.") from exc
    elif mode == "local":
        words = lexical.transform([title]).toarray()[0]
        if image:
            hsv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2HSV)
            hist = cv2.calcHist([hsv], [0, 1, 2], None, [12, 4, 4], [0, 180, 0, 256, 0, 256])
            visual = cv2.normalize(hist, None).flatten()
    else:
        raise HTTPException(503, "Unknown matching engine")
    return dict(mode=mode, text=words.tolist(), image=visual.tolist() if visual is not None else None)


def vector_available(db):
    return (db.bind.dialect.name == "postgresql" and os.getenv("PGVECTOR") != "off"
            and db.scalar(text("SELECT EXISTS (SELECT 1 FROM pg_extension WHERE extname='vector')")))


def similarity(db, a, b, pg):
    if pg:
        score = db.scalar(text("SELECT 1 - (CAST(:a AS vector) <=> CAST(:b AS vector))"),
                          {"a": str(a), "b": str(b)})
    else:
        score = np.dot(a, b)
    return float(np.clip(score, 0, 1)) if np.isfinite(score) else 0.0


def compare(db, left, right, pg):
    a, b = left.features, right.features
    if a["mode"] != b["mode"]:
        raise HTTPException(409, "Reindex reports after changing matching engines")
    days = abs((left.day - right.day).days)
    factors = {"text": similarity(db, a["text"], b["text"], pg), "date": exp(-days / 7)}
    if a["image"] and b["image"]:
        factors["image"] = similarity(db, a["image"], b["image"], pg)
    if left.lat is not None and right.lat is not None:
        meters = 111320 * hypot(left.lat - right.lat, (left.lng - right.lng)
                                * cos(radians((left.lat + right.lat) / 2)))
        factors["location"] = exp(-meters / 500)
    else:
        factors["location"] = float(left.location.casefold() == right.location.casefold())
    weights = dict(text=40, image=35, date=10, location=15)
    total = sum(weights[k] * v for k, v in factors.items()) / sum(weights[k] for k in factors)
    return dict(score=round(total * 100), reasons={k: round(v * 100) for k, v in factors.items()},
                engine=a["mode"])


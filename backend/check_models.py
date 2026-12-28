"""Verify local inference before changing MATCH_ENGINE or reindexing."""

import argparse
import sys

from dotenv import load_dotenv
from PIL import Image

from matching import load_encoder, normalized, TEXT_MODEL, IMAGE_MODEL


def check(download=False):
    failures = []
    for model, dimension, samples in [
        (TEXT_MODEL, 384, ["black leather wallet", "green travel umbrella"]),
        (
            IMAGE_MODEL,
            512,
            [Image.new("RGB", (224, 224), color) for color in ("black", "red")],
        ),
    ]:
        try:
            encoder = load_encoder(model, download)
            vectors = [
                normalized(encoder.encode(x, normalize_embeddings=True))
                for x in samples
            ]
            if any(len(v) != dimension for v in vectors) or vectors[0] == vectors[1]:
                raise ValueError("Unexpected embedding size or identical outputs")
            print(f"{model} passed two inference probes ({dimension} dimensions)")
        except Exception as exc:
            failures.append(model)
            print(f"{model} failed ({type(exc).__name__}): {exc}", file=sys.stderr)
    if failures:
        raise RuntimeError("Unavailable encoders: " + ", ".join(failures))


if __name__ == "__main__":
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download", action="store_true", help="Allow downloads from Hugging Face"
    )
    args = parser.parse_args()
    try:
        check(args.download)
    except Exception as error:
        print(f"Model check failed ({type(error).__name__}): {error}", file=sys.stderr)
        sys.exit(1)

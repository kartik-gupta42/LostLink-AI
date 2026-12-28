"""Verify local inference before changing MATCH_ENGINE or reindexing."""
import argparse
import sys

from dotenv import load_dotenv
from PIL import Image

from matching import models, normalized


def check(download=False):
    language, clip = models(download=download)
    sample = Image.new("RGB", (224, 224), "black")
    words = normalized(language.encode("black leather wallet", normalize_embeddings=True))
    image = normalized(clip.encode(sample, normalize_embeddings=True))
    if (len(words), len(image)) != (384, 512):
        raise ValueError("Unexpected MiniLM or CLIP output dimensions")
    print(f"MiniLM: {len(words)} dimensions. CLIP: {len(image)} dimensions.")


if __name__ == "__main__":
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Allow downloads from Hugging Face")
    args = parser.parse_args()
    try:
        check(args.download)
    except Exception as error:
        print(f"Model check failed ({type(error).__name__}): {error}", file=sys.stderr)
        sys.exit(1)

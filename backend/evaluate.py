"""Evaluate labeled, consented lost/found records without touching the database."""
import argparse
import json
from datetime import date
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, model_validator

from matching import ALERT_THRESHOLD, clean_photo, compare, encode


class Sample(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: int = Field(gt=0)
    item: str = Field(min_length=1)
    author: str = Field(min_length=1)
    kind: Literal["lost", "found"]
    title: str = Field(min_length=3)
    category: str = Field(min_length=2)
    description: str = Field(min_length=5)
    location: str = Field(min_length=2)
    day: date
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)
    image: str | None = None

    @model_validator(mode="after")
    def coordinates(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Both coordinates are required for a pin")
        return self


def load_samples(path):
    from types import SimpleNamespace
    reports = []
    ids = set()
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        sample = Sample.model_validate_json(line)
        if sample.id in ids:
            raise ValueError("Report IDs must be unique")
        ids.add(sample.id)
        report = SimpleNamespace(**sample.model_dump(), photo=None)
        if report.image:
            photo = (path.parent / report.image).resolve()
            if not photo.is_relative_to(path.parent.resolve()):
                raise ValueError("Photo must be inside the dataset directory")
            with photo.open("rb") as source:
                report.photo = clean_photo(source.read(5242881))
        report.features = encode(report)
        reports.append(report)
    return reports


def evaluate(reports, text_only=False):
    found = [r for r in reports if r.kind == "found"]
    lost = [r for r in reports if r.kind == "lost"]
    if not found or not lost:
        raise ValueError("Include lost and found reports")
    ranks = []
    alerts = false_alerts = 0
    for query in lost:
        scored = []
        for r in found:
            if r.author == query.author:
                continue
            result = compare(None, query, r, False)
            scored.append((result["reasons"]["text"] if text_only else result["score"], r))
        scored.sort(key=lambda pair: (-pair[0], pair[1].id))
        rank = next((i for i, (_, r) in enumerate(scored, 1) if r.item == query.item), None)
        if rank:
            ranks.append(rank)
        for score, candidate in scored[:5]:
            if score >= ALERT_THRESHOLD:
                alerts += 1
                false_alerts += int(candidate.item != query.item)
    if not ranks:
        raise ValueError("No eligible positive pairs. Check item and author labels.")
    return {
        "engine": lost[0].features["mode"], "queries": len(lost),
        "queries_with_match": len(ranks), "found_reports": len(found),
        "hit_at_1": sum(r == 1 for r in ranks) / len(ranks),
        "hit_at_5": sum(r <= 5 for r in ranks) / len(ranks),
        "mean_reciprocal_rank": sum(1 / r for r in ranks) / len(ranks),
        "alerts": alerts, "false_alerts": false_alerts,
        "false_alert_share": false_alerts / alerts if alerts else None,
    }


if __name__ == "__main__":
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    reports = load_samples(parser.parse_args().dataset)
    print(json.dumps({"combined": evaluate(reports),
                      "text_only": evaluate(reports, text_only=True)}, indent=2))

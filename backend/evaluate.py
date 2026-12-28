"""Evaluate labeled, consented lost/found records without touching the database."""

import argparse
from time import perf_counter
from statistics import mean, median
from tempfile import TemporaryDirectory
import json
from datetime import date
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, model_validator

from matching import alert_candidates, ALERT_THRESHOLD, clean_photo, compare, encode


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
    colour: str = ""
    brand: str = ""
    distinctive: str = ""

    @model_validator(mode="after")
    def coordinates(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Both coordinates are required for a pin")
        return self


def load_samples(path, *, scenario="full"):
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
        if scenario == "no-images":
            report.image = None
        elif scenario == "no-descriptions":
            report.description = ""
        if report.image:
            photo = (path.parent / report.image).resolve()
            if not photo.is_relative_to(path.parent.resolve()):
                raise ValueError("Photo must be inside the dataset directory")
            with photo.open("rb") as source:
                report.photo = clean_photo(source.read(5242881))
        started = perf_counter()
        report.features = encode(report)
        report.encode_ms = (perf_counter() - started) * 1000
        reports.append(report)
    return reports


def evaluate(reports, text_only=False, image_only=False, *, baseline=False):
    start = perf_counter()
    recall = []
    precision = []
    negatives = 0
    found = [r for r in reports if r.kind == "found"]
    lost = [r for r in reports if r.kind == "lost"]
    if not found or not lost:
        raise ValueError("Include lost and found reports")
    ranks = []
    alerts = false_alerts = 0
    for query in lost:
        scored = []
        comparisons = {}
        for r in found:
            if r.author == query.author:
                continue
            result = compare(None, query, r, False, baseline=baseline)
            comparisons[r.id] = result
            score = result["reasons"]["text"] if text_only else result["score"]
            if image_only:
                score = result["reasons"].get("image")
            scored.append((score if score is not None else -1, r))
        scored.sort(key=lambda pair: (-pair[0], pair[1].id))
        positives = sum(r.item == query.item for _, r in scored)
        negatives += len(scored) - positives
        scored = [row for row in scored if row[0] >= 0]
        if positives:
            hits = sum(r.item == query.item for _, r in scored[:5])
            precision.append(hits / 5)
            recall.append(hits / positives)
        rank = next(
            (i for i, (_, r) in enumerate(scored, 1) if r.item == query.item), None
        )
        if rank:
            ranks.append(rank)
        if text_only or image_only:
            selected = [r for score, r in scored[:5] if score >= ALERT_THRESHOLD]
        else:
            pairs = [(r, comparisons[r.id]) for _, r in scored[:5]]
            selected = [r for r, _ in alert_candidates(pairs, baseline=baseline)]
        alerts += len(selected)
        false_alerts += sum(r.item != query.item for r in selected)
    if not recall:
        raise ValueError("No eligible positive pairs. Check item and author labels.")
    return {
        "engine": lost[0].features["mode"],
        "queries": len(lost),
        "queries_with_match": len(recall),
        "precision_at_5": sum(precision) / len(recall),
        "recall_at_5": sum(recall) / len(recall),
        "false_positive_rate": false_alerts / negatives if negatives else None,
        "ranking_ms_per_query": 1000 * (perf_counter() - start) / len(lost),
        "found_reports": len(found),
        "precision_at_1": ranks.count(1) / len(recall),
        "correct_first": ranks.count(1),
        "hit_at_1": sum(r == 1 for r in ranks) / len(recall),
        "hit_at_5": sum(r <= 5 for r in ranks) / len(recall),
        "mean_reciprocal_rank": sum(1 / r for r in ranks) / len(recall),
        "alerts": alerts,
        "false_alerts": false_alerts,
        "false_alert_share": false_alerts / alerts if alerts else None,
    }


def arrival_replay(reports):
    """Treat input order as arrival order. Count pairs, not individual inbox entries."""
    counts = {key: dict(correct=0, incorrect=0) for key in ("baseline", "filtered")}
    for index, query in enumerate(reports):
        for key, values in counts.items():
            pairs = [
                (r, compare(None, query, r, False, baseline=key == "baseline"))
                for r in reports[:index]
                if r.kind != query.kind and r.author != query.author
            ]
            pairs.sort(key=lambda pair: (-pair[1]["score"], pair[0].id))
            for r, _ in alert_candidates(pairs, baseline=key == "baseline"):
                values["correct" if r.item == query.item else "incorrect"] += 1
    return counts


def generate_fixture(folder):
    """Deterministic synthetic shapes, ambiguous negatives and absent matches."""
    from PIL import Image, ImageDraw

    path = folder / "synthetic.jsonl"
    rows = []
    for i in range(36):
        name, synonym = [
            ("backpack", "rucksack"),
            ("wallet", "purse"),
            ("phone", "handset"),
            ("book", "notebook"),
        ][i % 4]
        colour = ["blue", "red", "green"][(i // 4) % 3]
        for side, kind in enumerate(("lost", "found")):
            if (i >= 32 and not side) or (28 <= i < 32 and side):
                continue
            row = dict(
                id=len(rows) + 1,
                author=f"synthetic-{i}-{side}",
                kind=kind,
                item=f"object-{i}",
                title=f"{colour} {synonym if side else name}",
                category=name,
                colour=colour,
                description=[
                    "small striped case",
                    "large with a patch",
                    "plain fabric",
                ][i // 12],
                location=["Lobby", "Desk", "Garden"][
                    (i + int(side and i % 5 == 0)) % 3
                ],
                day=f"2026-01-{1 + i % 22 + side:02d}",
            )
            if (i + side) % 6:
                img = Image.new("RGB", (96, 96), "white")
                draw = ImageDraw.Draw(img)
                x = 12 + i % 4 * 5 + side * 3
                draw.rectangle((x, 10, 86, 72 + i // 12 * 5), fill=colour)
                draw.line((x, 12, 72, 55 + i % 10), fill="black", width=4)
                row["image"] = str(row["id"]) + ".png"
                img.save(folder / row["image"])
            rows.append(json.dumps(row))
    path.write_text("\n".join(rows), encoding="utf8")
    return path


if __name__ == "__main__":
    load_dotenv()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, nargs="?")
    parser.add_argument("--source", choices=["synthetic", "consented"], required=True)
    parser.add_argument(
        "--scenario", choices=["full", "no-images", "no-descriptions"], default="full"
    )
    args = parser.parse_args()
    if args.dataset is None:
        if args.source != "synthetic":
            parser.error("Provide a consented JSONL file")
        with TemporaryDirectory() as tmp:
            reports = load_samples(generate_fixture(Path(tmp)), scenario=args.scenario)
    else:
        reports = load_samples(args.dataset, scenario=args.scenario)
    durations = [r.encode_ms for r in reports]
    timing = dict(
        first_ms=durations[0],
        remaining_mean_ms=mean(durations[1:]) if len(durations) > 1 else None,
        median_ms=median(durations),
        with_images=sum(bool(r.image) for r in reports),
        reports=len(reports),
    )
    print(
        json.dumps(
            {
                "source": args.source,
                "scenario": args.scenario,
                "encoding": timing,
                "fixture": "shapes-v1" if not args.dataset else "provided",
                "combined_baseline": evaluate(reports, baseline=True),
                "combined": evaluate(reports),
                "arrival_order": arrival_replay(reports),
                "reverse_order": arrival_replay(reports[::-1]),
                "image_only": evaluate(reports, image_only=True),
                "text_only": evaluate(reports, text_only=True),
            },
            indent=2,
        )
    )

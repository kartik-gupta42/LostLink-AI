from datetime import date
from types import SimpleNamespace
import json

import cv2
import numpy as np
import pytest
from fastapi import HTTPException

from evaluate import evaluate, load_samples
from matching import ALERT_THRESHOLD, compare, encode, normalized


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("MATCH_ENGINE", "local")


def example(**changes):
    values = dict(
        id=1,
        author="a",
        item="one",
        kind="lost",
        title="Black wallet",
        category="Wallets",
        description="Small leather wallet",
        location="Main Library",
        day=date(2026, 1, 1),
        lat=None,
        lng=None,
        photo=None,
    )
    values.update(changes)
    report = SimpleNamespace(**values)
    report.features = encode(report)
    return report


def scene(vertical=True):
    image = np.zeros((128, 128, 3), np.uint8)
    image[32:96, 48:80] = 255
    return cv2.imencode(".png", image if vertical else image.transpose(1, 0, 2))[
        1
    ].tobytes()


def test_shared_color_does_not_trigger_alert():
    left = example(photo=scene())
    right = example(
        title="USB drive",
        description="Metal storage stick",
        category="Other",
        photo=scene(),
    )
    result = compare(None, left, right, False)
    assert result["reasons"]["image"] == 100
    assert result["score"] < ALERT_THRESHOLD
    assert any("text overlap" in note for note in result["explanation"])


def test_object_layout_and_legacy_features():
    left, right = example(photo=scene()), example(photo=scene(False))
    result = compare(None, left, right, False)
    assert result["reasons"]["image"] < 100
    left.features.pop("edges")
    assert compare(None, left, right, False)["reasons"]["image"] == 100


def test_places_and_categories():
    original = example()
    same = example(location="MAIN   Library!")
    different = example(category="Bags")
    assert compare(None, original, same, False)["score"] == 100
    assert compare(None, original, different, False)["score"] < 80
    a, b = example(lat=0, lng=179.999), example(lat=0, lng=-179.999)
    assert 60 <= compare(None, a, b, False)["reasons"]["location"] <= 70


@pytest.mark.parametrize("bad", [[0, 0], [1, float("nan")], [[1]], [float("inf")]])
def test_reject_invalid_embeddings(bad):
    with pytest.raises(ValueError):
        normalized(bad)


def test_missing_model_never_silently_falls_back(monkeypatch):
    def unavailable():
        raise OSError("missing weights")

    monkeypatch.setattr("matching.models", unavailable)
    monkeypatch.setenv("MATCH_ENGINE", "semantic")
    with pytest.raises(HTTPException) as error:
        example()
    assert error.value.status_code == 503


def test_mixed_versions_need_reindex():
    left, right = example(), example()
    right.features["mode"] = "semantic"
    with pytest.raises(HTTPException) as error:
        compare(None, left, right, False)
    assert error.value.status_code == 409


def test_evaluation_denominators_and_ties():
    rows = [
        example(),
        example(id=2, author="b", kind="found", item="two"),
        example(id=3, author="c", kind="found"),
        example(id=4, item="missing"),
    ]
    metrics = evaluate(rows)
    assert metrics["queries_with_match"] == 1 and metrics["queries"] == 2
    assert metrics["hit_at_1"] == 0 and metrics["hit_at_5"] == 1
    assert metrics["mean_reciprocal_rank"] == 0.5
    assert metrics["false_alert_share"] == 0.75
    with pytest.raises(ValueError, match="eligible"):
        evaluate([example(), example(id=2, kind="found")])


def test_evaluation_input(tmp_path):
    path = tmp_path / "labeled.jsonl"
    row = vars(example()).copy()
    del row["features"], row["photo"]
    row["day"] = row["day"].isoformat()
    path.write_text(
        json.dumps(row) + "\n" + json.dumps(dict(row, id=2, author="b", kind="found"))
    )
    assert evaluate(load_samples(path))["queries"] == 1
    path.write_text(json.dumps(dict(row, image="../private.jpg")))
    with pytest.raises(ValueError, match="inside"):
        load_samples(path)


def test_modalities_with_missing_images():
    rows = [example(), example(id=2, author="b", kind="found")]
    assert evaluate(rows)["precision_at_5"] == 0.2
    assert evaluate(rows, image_only=True)["recall_at_5"] == 0
    assert evaluate(rows, text_only=True)["recall_at_5"] == 1
    assert evaluate(rows)["false_positive_rate"] is None


def test_synthetic_benchmark(tmp_path):
    from evaluate import generate_fixture

    reports = load_samples(generate_fixture(tmp_path))
    result = evaluate(reports)
    baseline = evaluate(reports,baseline=True)
    for key in ("precision_at_5","recall_at_5","hit_at_1","mean_reciprocal_rank"):
        assert result[key]==baseline[key]
    assert baseline["alerts"]==84 and baseline["false_alerts"]==56
    assert result["false_alerts"]<baseline["false_alerts"]
    assert result["alerts"]-result["false_alerts"]==28
    assert result["queries"] == 32 and result["queries_with_match"] == 28
    assert all(r.encode_ms >= 0 for r in reports)
    assert result["false_positive_rate"] == result["false_alerts"] / (32 * 32 - 28)


def test_corrupt_stored_image():
    with pytest.raises(HTTPException) as error:
        example(photo=b"unreadable")
    assert error.value.status_code == 422


def test_renormalized_weights():
    a, b = example(), example(location="elsewhere")
    assert compare(None, a, b, False)["score"] == round(100 * 50 / 65)
    a, b = example(photo=scene()), example(location="elsewhere", photo=scene())
    assert compare(None, a, b, False)["score"] == 85


def test_alert_filter_requires_comparable_clear_evidence():
    from matching import alert_candidates

    def pair(name, score, text, place=80, image=None):
        reasons = dict(text=text, location=place, date=100)
        if image is not None:
            reasons["image"] = image
        return name, dict(score=score, reasons=reasons, engine="local")

    rows = [
        pair("best", 90, 95),
        pair("tie", 90, 80),
        pair("nearby", 80, 70, 100),
        pair("photo", 77, 70, image=50),
        pair("weaker", 70, 60),
    ]
    assert [r for r, _ in alert_candidates(rows)] == ["best", "tie", "nearby", "photo"]
    assert len(list(alert_candidates(rows, baseline=True))) == 5
    assert list(alert_candidates([pair("low", 54, 60)])) == []
    assert len(rows) == 5
    for _, result in rows:
        result["engine"] = "semantic"
    # Semantic dominance allows a different place when text, date and total support it.
    assert [r for r, _ in alert_candidates(rows)] == ["best", "tie", "photo"]
    rows[2][1]["reasons"]["date"] = 100
    for _, result in rows[:2]:
        result["reasons"]["date"] = 50
    assert "nearby" in [r for r, _ in alert_candidates(rows)]


def test_image_preprocessing_and_local_cosine():
    from matching import clean_photo, similarity
    from PIL import Image
    from io import BytesIO

    src = BytesIO()
    Image.new("RGBA", (1600, 800), (0, 140, 255, 200)).save(src, "PNG")
    raw = clean_photo(src.getvalue())
    with Image.open(BytesIO(raw)) as image:
        assert (
            image.mode == "RGB" and image.size == (960, 480) and image.format == "JPEG"
        )
    vector = example(photo=raw).features["image"]
    assert len(vector) == 192 and similarity(
        None, vector, vector, False
    ) == pytest.approx(1)
    assert similarity(None, [1, 0], [0, 1], False) == 0


def test_semantic_chronology_and_manual_review():
    from matching import alert_candidates

    lost = example(day=date(2026, 1, 3))
    found = example(kind="found")
    for row in [lost, found]:
        row.features["mode"] = "semantic"
    legacy = compare(None, lost, found, False, baseline=True)
    result = compare(None, lost, found, False)
    assert result == compare(None, found, lost, False)
    assert result["score"] < legacy["score"]
    assert result["manual_review_only"]
    assert any("before loss" in note for note in result["explanation"])
    assert not list(alert_candidates([(found, result)]))
    found.day = date(2026, 1, 2)
    assert not compare(None, lost, found, False)["manual_review_only"]
    found.kind = "lost"
    found.day = date(2026, 1, 1)
    assert compare(None, lost, found, False) == compare(
        None, lost, found, False, baseline=True
    )


def test_semantic_photo_alone_and_incompatible_categories():
    from matching import alert_candidates

    lost, found = example(), example(kind="found")
    for row in [lost, found]:
        row.features = dict(mode="semantic", image=[1, 0], text=[1, 0])
    found.features["text"] = [0, 1]
    weak = compare(None, lost, found, False)
    assert weak["score"] == 60 and weak["manual_review_only"]
    assert not list(alert_candidates([(found, weak)]))
    found.features["text"] = [1, 0]
    found.category = "Glasses"
    conflict = compare(None, lost, found, False)
    assert conflict["score"] == 65 and conflict["manual_review_only"]
    found.category = "Other"
    strong = compare(None, lost, found, False)
    assert not strong["manual_review_only"]
    assert list(alert_candidates([(found, strong)]))


def test_missing_evidence_scenarios(tmp_path):
    from evaluate import generate_fixture

    path = generate_fixture(tmp_path)
    no_images = load_samples(path, scenario="no-images")
    no_text = load_samples(path, scenario="no-descriptions")
    assert [(r.id, r.item) for r in no_images] == [(r.id, r.item) for r in no_text]
    assert all(r.features["image"] is None for r in no_images)
    assert all(not r.description and any(r.features["text"]) for r in no_text)
    assert evaluate(no_images, image_only=True)["precision_at_1"] == 0


def test_pretrained_alert_regression(tmp_path, monkeypatch):
    import os
    from evaluate import generate_fixture, arrival_replay

    if os.getenv("TEST_MODELS") != "1":
        pytest.skip("Requires cached model weights")
    monkeypatch.setenv("MATCH_ENGINE", "semantic")
    rows = load_samples(generate_fixture(tmp_path))
    before, after = evaluate(rows, baseline=True), evaluate(rows)
    assert after["false_alerts"] < before["false_alerts"]
    assert after["alerts"] - after["false_alerts"] == 28
    assert after["recall_at_5"] == before["recall_at_5"] == 1
    assert after["precision_at_1"] >= before["precision_at_1"]
    assert after["mean_reciprocal_rank"] >= before["mean_reciprocal_rank"]
    for order in (rows, rows[::-1]):
        replay = arrival_replay(order)
        assert replay["filtered"]["incorrect"] < replay["baseline"]["incorrect"]
        assert replay["filtered"]["correct"] == 28


def test_validation_manifest(tmp_path):
    from validation_fixture import generate
    from collections import Counter

    path = generate(tmp_path)
    rows = load_samples(path)
    assert len(rows) == 36
    assert sum(bool(r.photo) for r in rows) == 30
    assert Counter(Counter(r.item for r in rows).values()) == {2: 14, 1: 8}
    assert all(len({r.kind for r in rows if r.item == label}) == count
               for label, count in Counter(r.item for r in rows).items())
    assert evaluate(rows)["queries_with_match"] == 14
    original = path.read_bytes()
    assert generate(tmp_path).read_bytes() == original


def test_photo_limits_and_decoder_errors(monkeypatch):
    from matching import clean_photo
    from PIL import Image
    from io import BytesIO

    with pytest.raises(HTTPException) as error:
        clean_photo(bytes(5 * 1024**2 + 1))
    assert error.value.status_code == 413
    data = BytesIO()
    Image.new("1", (4001, 4000)).save(data, "PNG")
    with pytest.raises(HTTPException) as error:
        clean_photo(data.getvalue())
    assert error.value.status_code == 422

    def malformed(*args, **kwargs):
        raise SyntaxError("decoder detail")
    monkeypatch.setattr(Image, "open", malformed)
    with pytest.raises(HTTPException) as error:
        clean_photo(b"invalid")
    assert error.value.status_code == 422
    assert "decoder detail" not in error.value.detail


def test_notification_policy_evidence_windows():
    from matching import decisions, alert_candidates

    def pair(name, score, words, photo=95, **checks):
        signals = dict(text=words, date=87, location=100)
        if photo is not None:
            signals["image"] = photo
        return name, dict(engine="semantic", reasons=signals, score=score, checks=checks)

    def decision(row):
        return next(decisions([row]))[1]["decision"]

    assert decision(pair("visual only", 60, 0)) != "strong"
    assert decision(pair("conflict", 65, 99, category_conflict=True)) == "incompatible"
    assert decision(pair("brand", 84, 99, attribute_conflict=True)) == "uncertain"
    assert decision(pair("old", 80, 97, reversed=True)) == "uncertain"
    assert decision(pair("sparse", 100, 100, sparse=True)) == "uncertain"
    assert decision(pair("supported", 72, 44, same_brand=True)) == "strong"
    assert decision(pair("weak", 72, 44)) == "uncertain"
    assert decision(pair("no photo", 50, 60, None, same_category=True)) == "strong"
    assert decision(pair("no category", 50, 60, None)) == "uncertain"
    candidates = [
        pair("best", 88, 76),
        pair("close", 86, 65, same_brand=True),
        pair("weaker", 70, 64, same_brand=True),
    ]
    assert [k for k, _ in alert_candidates(candidates)] == ["best", "close"]
    assert [k for k, _ in alert_candidates(candidates, phase3=True)] == ["best"]
    assert len(list(decisions(candidates))) == 3
    assert len(list(alert_candidates([candidates[0]] * 6))) == 5


@pytest.mark.parametrize("description", ["", "Black wallet", "No details available"])
def test_sparse_description_stays_reviewable(description):
    from matching import decisions

    left = example(description=description)
    right = example(kind="found", description=description)
    outcome = next(decisions([(right, compare(None, left, right, False))]))[1]
    assert outcome["decision"] == "uncertain"
    assert "detail" in outcome["decision_reason"]


def test_phase3_notification_replay(tmp_path, monkeypatch):
    import os
    from calibrate import sweep
    from validation_fixture import generate

    if os.getenv("TEST_MODELS") != "1":
        pytest.skip("Requires cached model weights")
    monkeypatch.setenv("MATCH_ENGINE", "semantic")
    rows = load_samples(generate(tmp_path))
    results = sweep(rows)
    before, after = results["phase3"], results[55]
    assert (before["tp"], before["fp"], before["fn"]) == (7, 11, 7)
    assert after["tp"] > before["tp"] and after["fp"] <= before["fp"]
    assert after["tp"] + after["fn"] == 14
    assert evaluate(rows)["recall_at_5"] == 1

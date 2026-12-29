"""Compare notification policies on separate, fixed synthetic corpora."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from evaluate import evaluate, generate_fixture, load_samples
from matching import alert_candidates, compare, ALERT_THRESHOLD, decisions
from validation_fixture import generate


def sweep(rows):
    queries = [q for q in rows if q.kind == "lost"]
    gallery = [r for r in rows if r.kind == "found"]
    windows = []
    positives = negatives = 0
    for q in queries:
        pairs = [
            (r, compare(None, q, r, False)) for r in gallery if r.author != q.author
        ]
        pairs.sort(key=lambda pair: (-pair[1]["score"], pair[0].id))
        positives += sum(q.item == r.item for r, _ in pairs)
        negatives += sum(q.item != r.item for r, _ in pairs)
        windows.append((q, pairs[:5]))
    metrics = evaluate(rows)
    print(
        {
            k: metrics[k]
            for k in (
                "precision_at_1",
                "precision_at_5",
                "recall_at_5",
                "mean_reciprocal_rank",
            )
        }
    )
    results = {}
    for threshold in ("phase3", 45, 50, 55, 60, 65, 70, 75):
        kw = {"phase3": True} if threshold == "phase3" else {"threshold": threshold}
        tp = fp = 0
        for q, pairs in windows:
            for r, _ in alert_candidates(pairs, **kw):
                if q.item == r.item:
                    tp += 1
                else:
                    fp += 1
        start = perf_counter_ns()
        for _ in range(100):
            for _, pairs in windows:
                list(alert_candidates(pairs, **kw))
        us = (perf_counter_ns() - start) / 1000 / 100 / len(windows)
        results[threshold] = dict(
            tp=tp,
            fp=fp,
            fn=positives - tp,
            precision=round(tp / (tp + fp), 4) if tp + fp else None,
            recall=round(tp / positives, 4),
            fpr=round(fp / negatives, 4),
            decision_us=round(us, 2),
        )
        print(threshold, json.dumps(results[threshold]))
    for q, pairs in windows:
        old = {r.id for r, _ in alert_candidates(pairs, phase3=True)}
        for rank, (r, s) in enumerate(decisions(pairs), 1):
            if r.item == q.item and (r.id not in old or s["decision"] != "strong"):
                print(
                    q.id,
                    r.id,
                    rank,
                    s["score"],
                    s["reasons"],
                    "prior",
                    r.id in old,
                    s["decision"],
                    s["decision_reason"],
                )
    return results


if __name__ == "__main__":
    os.environ["MATCH_ENGINE"] = "semantic"
    with TemporaryDirectory() as tmp:
        print("Calibration: shapes-v1")
        train = sweep(load_samples(generate_fixture(Path(tmp))))
        choices = [
            t
            for t in train
            if isinstance(t, int)
            and t >= 55
            and train[t]["fp"] <= train["phase3"]["fp"]
            and train[t]["fn"] == 0
        ]
        print(
            "Lowest non-decreasing cutoff retaining all positives within previous FP budget:",
            min(choices, default=None),
            "configured:",
            ALERT_THRESHOLD,
        )
        print("Diagnostic evaluation: Phase 3 scenarios")
        sweep(load_samples(generate(Path(tmp))))

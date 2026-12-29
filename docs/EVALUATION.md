# Evaluate matching on labeled recovery data

## Final local replay, 29 December 2026

The unchanged synthetic Phase 3 manifest has 36 reports, 30 pictures, 14 labelled targets and 310 negative pairs. MiniLM produced 384 dimensions and CLIP 512. Ranking took a mean 3.11 ms per query on precomputed features. Precision@1 was 11/14, Precision@5 was 20%, Recall@5 was 100% and MRR was 0.8929.

| Rule | TP | FP | FN | Alert precision | Alert recall | FPR |
|---|---:|---:|---:|---:|---:|---:|
| Phase 3 replay | 7 | 11 | 7 | 38.89% | 50% | 3.55% |
| Current Phase 4 | 10 | 10 | 4 | 50% | 71.43% | 3.23% |

No weight, threshold or label changed in this completion pass. The missed cases and remaining incorrect alerts below warrant independent field testing. No consented field data was available.

Twelve warm trials per operation used synthetic inputs. Median times in milliseconds were 8.354 for MiniLM, 106.447 for CLIP, 0.425 for cleaning a 384×256 PNG, 0.178 for a scoped count query and 1.002 / 1.223 for bound pgvector self-comparisons at 384 / 512 dimensions. One warmup preceded each set. These are local operation timings.

The public-search run used 64 reports, 16 warmups and 800 timed reads across eight workers. It took 5.08 s at 157.47 requests/s with zero errors. Median, p95 and p99 were 43.36, 95.88 and 208.04 ms. No production throughput estimate follows from this short run.

Collect consented, anonymized lost and found reports. Keep the dataset outside the repository, or in the ignored .local directory. Remove private notes, identifiers, photo metadata and contact details. Assign a random item label to each physical object and a separate pseudonym to each reporter. Include visually similar distractors and queries with no match.

Use UTF-8 JSON Lines, one object per line. The following fictional record illustrates the format. Supply both lost and found records for an actual run.

```json
{"id":1,"item":"object-A","author":"member-8","kind":"lost","title":"Black wallet","category":"Wallets","description":"Leather with a zip","location":"Library","day":"2026-10-01","image":"photos/wallet.jpg"}
```

IDs must be unique positive integers. Image is optional and relative to the dataset directory. Optional lat and lng must appear together. A positive pair shares an item label and has different authors. A same-author pair is excluded. No database connection is used.

From backend run the following with your actual data path.

```powershell
.\.venv\Scripts\python.exe evaluate.py ..\.local\evaluation\reports.jsonl --source consented
```

Run once per engine on exactly the same records. MATCH_ENGINE selects the engine. Leave reports for the same physical object in one split. Tune weights on a development set and evaluate on separate held-out items. Keep a dated record of the dataset size, class distribution, model versions and parameters.

- Hit at 1 and 5 measure the share of eligible lost queries with at least one correct candidate in the first one or five results.
- Mean reciprocal rank averages the inverse rank of the first correct result. Ranking metrics exclude queries with no eligible positive. The output gives both counts.
- Baseline alert counts simulate the top five candidates scoring at least 55 for each lost query against all found reports. False alert share includes unmatched queries and is null if no alerts fire. This static simulation does not reproduce chronological delivery.
- The text-only baseline uses the text component without image, place, date or category penalties. Category is part of the encoded text.

Synthetic unit tests exercise arithmetic and edge cases only. Do not present them as model accuracy.

For generated fixtures use --source synthetic. Include optional brand, colour and distinctive fields. Use one eligible candidate pool per run, since the offline CLI does not apply live tenant policies. The image-only run excludes unscorable pairs from ranking. Precision@5 divides hits by five, and recall@5 divides by eligible positives per matched query. False-positive rate divides false alerts by all eligible negative pairs. Ranking milliseconds per query exclude feature extraction and include the full comparison calculation even for component baselines.

A Windows smoke run used three synthetic lost queries, five found records and solid-colour images. Two queries had matching labels. Local combined scoring emitted three alerts including one incorrect alert. These fixtures only check the pipeline. They cannot establish model performance.

## Original baseline on Windows

From backend, use the configured environment and omit the dataset path to generate shapes-v1 in a temporary directory. The script makes no changes to the application database.

```powershell
$env:MATCH_ENGINE = "local"
python evaluate.py --source synthetic
```

The fixture generates 32 lost and 32 found reports with unique authors, 28 correct pairs, four unmatched queries, four extra distractors and 53 generated pictures. It varies wording, colour, date, place and missing images. There are 996 negative pairs. The same objects are used for each comparison. Use --source consented only with an explicit, approved JSONL dataset.

| Local features on shapes-v1 | Precision@5 | Recall@5 | False alerts / negatives | Rank ms/query |
|---|---:|---:|---:|---:|
| Text | 0.200 | 1.000 | 120 / 996 | 14.35 |
| Image | 0.129 | 0.643 | 112 / 996 | 15.03 |
| Combined | 0.200 | 1.000 | 56 / 996 | 16.00 |

Encoding took 19.17 ms for the first report and averaged 2.26 ms for subsequent reports on this Windows run. Times include the encoder call, exclude file reads and initial sanitization, and vary by hardware. Median encoding time across all reports was 1.84 ms. Rankings include the full scoring function for all baselines. No pretrained inference latency was measured.

Each matched query has one positive, so precision@5 cannot exceed 0.20 here. Combined false-positive rate was 5.62% of negative pairs, while 56 of 84 generated alerts were incorrect. Alert usefulness needs separate validation. The text-only baseline had a higher hit@1 than combined (28 versus 24 correct first results). Avoid tuning thresholds to this toy fixture.

For a separate pretrained run, install the optional dependencies and verify both encoders first. Set MATCH_ENGINE to semantic only in the evaluation terminal and repeat the command. Check the engine field of each result and restore the previous environment setting. Keep synthetic and consented results separate.

## Alert selection experiment on shapes-v1

Run python evaluate.py --source synthetic from backend with MATCH_ENGINE=local. The command compares combined_baseline and combined on the same 64 encoded reports. Independent text and image baselines still use the original threshold. The CLI also evaluates pairs as reports arrive, once in file order and once in reverse. A pair counts once even if two recipients see it.

Of 56 false alerts, 50 shared category and colour with the query, 48 were ranked below first place, and eight were ranked first. In the four matched queries with an incorrect first result, exact place agreement helped a distractor beat the correct item despite weaker text. A first-result-only policy would therefore discard four correct alerts. No held-out evidence justifies changing the ranking weights.

The new notification rule suppresses only a weaker local candidate when another in the same top five has strictly stronger text and total scores, identical available signals and no worse individual component. Ties and differences in photo availability remain eligible. Browse results are unchanged.

| Static lost-to-found comparison | Baseline | Filtered |
|---|---:|---:|
| Precision@5 | 0.200 | 0.200 |
| Recall@5 | 1.000 | 1.000 |
| Hit@1 | 24/28 | 24/28 |
| Correct alert pairs | 28 | 28 |
| Incorrect alert pairs | 56 | 20 |
| False-positive rate | 56/996 (5.62%) | 20/996 (2.01%) |
| Incorrect share of alerts | 56/84 (66.67%) | 20/48 (41.67%) |
| Ranking and alert selection ms/query | 15.36 | 16.72 |

The ceiling for Precision@5 is 1/5 with one labelled positive per eligible query. The four unmatched queries still contribute negatives. Median local encoding was 1.46 ms per report. Input-order replay reduced incorrect pairs from 56 to 36. Reverse-order replay reduced them from 56 to 35. Both retained 28 correct pairs. An earlier report cannot compete against an item that has yet to arrive. These replays assume one eligible pool and do not simulate closures or user edits.

This synthetic fixture informed the investigation. It cannot independently validate generalization. A real correct candidate could have weaker evidence than a distractor and lose an alert. Validate alert recall on a separate consented dataset before broad use. This experiment used local features. A separate pretrained run follows.

## Pretrained semantic evaluation, 28 December 2026

Real pretrained inference on synthetic shapes-v1, using the same 64 reports, 53 pictures, 28 eligible positive pairs and 996 negatives. The CPU run used sentence-transformers 5.7.0 and torch 2.16.0+cpu. Cached snapshots were all-MiniLM-L6-v2 at 1110a243fdf4706b3f48f1d95db1a4f5529b4d41 and clip-ViT-B-32 at 327ab6726d33c0e22f920c83f2ff9e4bd38ca37f.

```powershell
Set-Location backend
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
$env:OMP_NUM_THREADS = "2"
$env:MATCH_ENGINE = "semantic"
.\.venv\Scripts\python.exe evaluate.py --source synthetic
```

| Signals | Precision@5 | Recall@5 | Hit@1 | Incorrect alerts / negatives | Rank ms/query |
|---|---:|---:|---:|---:|---:|
| MiniLM text | 0.200 | 1.000 | 28/28 | 132/996 | 4.99 |
| CLIP image | 0.121 | 0.607 | 6/28 | 113/996 | 4.84 |
| Combined semantic | 0.200 | 1.000 | 23/28 | 103/996 | 6.28 |

First encoding including cold model loading took 8.72 s. Subsequent reports averaged 88.39 ms and median across all reports was 99.31 ms. Ranking is timed separately using in-memory NumPy, excluding API and database overhead. The app-level HTTP test is in [TESTING.md](../TESTING.md).

Combined MRR was 0.8929. Of 131 static alert pairs, 103 were incorrect, giving a 10.34% false-positive rate across negative pairs and a 78.63% incorrect share among alerts. The arrival and reverse replays produced 107 and 106 incorrect pairs respectively, with 28 correct in both. The stronger-candidate filter is local only. At identical weights the unfiltered local baseline had 56 incorrect alerts and 24 correct first results. This fixture offers no evidence that the semantic engine improves alert precision. Its generated shapes and repeated descriptions are unsuitable for real-world accuracy claims. No weights or thresholds were tuned.

## Phase 2 | 28 December 2026

The unmodified f7f65a2 run reproduced 103 incorrect semantic alerts and 56 unfiltered local alerts (20 with the existing local filter). MiniLM and combined Precision@5 were both 0.20 and combined Recall@5 was 1.00. No generator or label changes. Cached MiniLM and CLIP ran offline. From backend in PowerShell run

```powershell
$env:MATCH_ENGINE = "semantic"
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
$env:OMP_NUM_THREADS = "2"
foreach ($scenario in "full","no-images","no-descriptions") {
    .\.venv\Scripts\python.exe evaluate.py --source synthetic --scenario $scenario
}
```

Each row uses 28 positive queries for ranking. The four unmatched queries contribute to alert counts. Precision@1 equals hits at one. Precision@5 has a ceiling of 0.20 with one positive per query. FPR divides incorrect pairs by 996 negatives. The paired run uses identical encodings for combined_baseline and combined. Timings are single-run in-memory comparison means in milliseconds per query, excluding inference and database latency.

| Input and method | P@1 | P@5 | R@5 | MRR | First /28 | Correct alerts | Incorrect | FPR | ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniLM | 1.000 | .200 | 1.000 | 1.0000 | 28 | 28 | 132 | 13.25% | 4.64 |
| CLIP | .214 | .121 | .607 | .3649 | 6 | 17 | 113 | 11.35% | 4.99 |
| Combined before | .821 | .200 | 1.000 | .8929 | 23 | 28 | 103 | 10.34% | 4.76 |
| Combined after | .857 | .200 | 1.000 | .9226 | 24 | 28 | 15 | 1.51% | 5.15 |
| No images before | .821 | .200 | 1.000 | .8929 | 23 | 28 | 60 | 6.02% | 4.60 |
| No images after | .857 | .200 | 1.000 | .9226 | 24 | 28 | 10 | 1.00% | 3.96 |
| No descriptions before | .750 | .200 | 1.000 | .8393 | 21 | 28 | 85 | 8.53% | 4.65 |
| No descriptions after | .821 | .200 | 1.000 | .8929 | 23 | 28 | 40 | 4.02% | 5.13 |

The stress tests strip one field from all 64 records after input validation. Without descriptions, title, category and attributes remain. Normal API submissions still require a description. Arrival replay reduced incorrect pairs from 107 to 23 in file order and 106 to 28 in reverse. All four replays retained 28 correct pairs. Replays count pair decisions when a new report arrives, without retracting earlier alerts.

### Diagnosis

Of 103 false alerts, 95 shared category, 60 shared colour, 42 had identical generic descriptions, 84 had image scores of at least 90 and 70 had text scores of at least 70. These counts overlap. 68 shared a place and 45 were over a week apart. All five wrong first choices had matching locations and lower text similarity than the correct different-location item. For query 41, distractor 61 scored 81 against true report 42 at 79. Both had image score 99. The distractor was found nine days before loss. None of the five errors was a first-place tie. Nine false alerts tied the highest score including unmatched queries. No repeated title, description, date, location and category tuple was present. Brand was absent throughout, so brand changes had no evidence.

The original semantic policy sent every qualifying top-five pair. The date penalty alone left 84 false pairs. Pair-level restrictions excluded 20 chronology conflicts, seven category conflicts and four weak-text pairs, leaving 53. Stronger alternatives suppressed another 38. Of the remaining 15, all shared category and 11 shared location. Alert precision rose from 28/131 to 28/43. Higher precision on this development fixture does not establish real-world accuracy. All positives here have reliable dates and categories. Test on held-out, consented reports with date mistakes, synonyms and real photos before generalizing.

## Phase 3 validation on 29 December 2026

The independent scenario manifest in backend/validation_fixture.py assigns identity before scoring. Reproduce from backend in PowerShell with the cached models available. Use a dedicated output folder under .local. The generator replaces only its generated scene files and manifest there.

```powershell
$env:MATCH_ENGINE = "semantic"
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
$env:OMP_NUM_THREADS = "2"
.\.venv\Scripts\python.exe validation_fixture.py
.\.venv\Scripts\python.exe evaluate.py ..\.local\phase3\scenarios\scenarios.jsonl --source synthetic
```

There are 18 losses, 18 finds, 14 true pairs, 310 negative pairs and 30 synthetic illustrations. The descriptions include paraphrases, sparse details, conflicting brands and colours, a reversed date, missing photos, different places and lookalikes. Objects include wallets, phones, a laptop, bags, keys, paperwork, clothing, accessories, books and audio devices. An initial exploratory run used finer category names. The final manifest maps phones and laptops to Electronics and paperwork to Other to match the UI. Item identities and the scoring pipeline stayed fixed. This is a small synthetic challenge set with shared drawings and templates. There are no real-world photographs or verified recovery outcomes.

| Method | P@1 | P@5 | Recall@5 | MRR | Correct alerts | Incorrect alerts | FPR | Ranking ms/query |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniLM | 78.57% | 20% | 100% | .8810 | 11 | 18 | 5.81% | 2.76 |
| CLIP | 57.14% | 12.86% | 64.29% | .6071 | 9 | 66 | 21.29% | 2.77 |
| Combined legacy | 78.57% | 20% | 100% | .8929 | 12 | 18 | 5.81% | 2.72 |
| Combined current | 78.57% | 20% | 100% | .8929 | 7 | 11 | 3.55% | 2.78 |

The existing CLI ranks only the 14 queries with eligible positives for P@k, recall and MRR. One positive per matched query caps P@5 at 20%. All 18 queries count for alerts. Both combined methods put 11 true pairs first and 14 in the first five. Ranking uses NumPy and excludes encoding and database work. The first report including model loading took 8.36 seconds. The remaining 35 averaged 75.79 ms.

**Alert quality did not improve overall.** Static alert precision fell from 12/30 (40%) to 7/18 (38.89%). Alert recall fell from 12/14 (85.71%) to 7/14 (50%). The phone with the cracked camera, document folder and power bank missed the text threshold. The laptop had a reversed date. The earbud match lost to a competing candidate. The second smartphone and keys were below 55 in both runs. Input-order replay produced 7 correct and 9 incorrect alerts and reverse replay produced 7 and 11, compared with 12 and 18 in both legacy replays. No thresholds or weights were fitted to this set. Measure alert recall separately from ranked retrieval on a consented holdout before recommending automatic notifications at scale.

## Phase 4 | Notification calibration, 29 December 2026

Before changes at ca2959b the stored Phase 3 manifest and illustrations matched a fresh generation byte for byte. Running the cached pretrained encoders reproduced 7 true alerts, 11 false alerts, 7 misses and all 14 positives within five. No labels, scores, weights or models were changed. The Phase 3 replay here includes its date penalty and previous text and dominance gates. The older combined_baseline field in evaluate.py denotes a different, earlier policy.

From backend with the two models already installed, run

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
$env:OMP_NUM_THREADS = "2"
.\.venv\Scripts\python.exe calibrate.py
```

Calibration uses the separate shapes-v1 fixture (28 positives and 996 negatives). The selection rule takes the smallest cutoff at or above the original 55 that keeps all 28 true alerts and stays within the previous 15 false alerts. At 45, 50, 55, 60 and 65 the new policy gave 28 true and 10 false alerts. At 70 and 75 it gave 28 true and 9 or 7 false alerts respectively. The selected default stays at 55 to avoid imposing a higher cutoff based on simple shapes. This is a conservative selection rule, not a claim of optimality.

The evaluation below uses the unchanged 36 scenarios (14 positives, 310 negatives). These examples informed the rule design, so this is diagnostic reuse of a development set. Neither corpus is a blind holdout. Candidate labels never enter notification decisions. TP, FP and FN count candidate pairs before grouping per-recipient messages. No manual-review requests count as automatic alerts.

| Policy or standard cutoff | TP | FP | FN | Alert precision | Alert recall | FPR | Decision microseconds/query |
|---|---:|---:|---:|---:|---:|---:|---:|
| Phase 3 | 7 | 11 | 7 | 38.89% | 50.00% | 3.55% | 6.06 |
| 45 | 10 | 10 | 4 | 50.00% | 71.43% | 3.23% | 7.28 |
| 50 | 10 | 10 | 4 | 50.00% | 71.43% | 3.23% | 6.76 |
| **55** | **10** | **10** | **4** | **50.00%** | **71.43%** | **3.23%** | **6.55** |
| 60 | 9 | 10 | 5 | 47.37% | 64.29% | 3.23% | 6.34 |
| 65 | 8 | 8 | 6 | 50.00% | 57.14% | 2.58% | 6.90 |
| 70 | 7 | 7 | 7 | 50.00% | 50.00% | 2.26% | 6.55 |
| 75 | 5 | 6 | 9 | 45.45% | 35.71% | 1.94% | 5.98 |

Every threshold uses the same ranked list. P@1 was 11/14 (78.57%), P@5 was 20%, Recall@5 was 100% and MRR was 0.8929 both before and after. Only queries with a positive enter ranking metrics. All queries enter alert counts. The single relevant item per matched query caps P@5 at 20%. On shapes-v1 P@1 was 85.71%, P@5 was 20%, Recall@5 was 100% and MRR was 0.9226.

Decision times are means across 100 repeated passes over precomputed top-five windows using the same replay harness. They exclude model loading, ranking, SQL, writes, network and notification display. They cannot establish a meaningful speed difference. A separate loopback HTTP check measured 10 sequential submissions of distinct synthetic found reports with photos through the immediate owner inbox GET. Median was 147.54 ms and maximum was 162.11 ms. The eleventh identical submission left 10 owner notices. No polling delay or external delivery is included.

### Every previously missed pair

Scores are rounded component similarities out of 100. A dash means one or both photos were unavailable. All seven had compatible categories. The folder used Other, so it lacked a specific category signal.

| Synthetic IDs | Item and rank | Total | Text | Image | Date | Place | Previous cause and current outcome |
|---|---|---:|---:|---:|---:|---:|---|
| 3/21 | Handset, 2 | 66 | 48 | 97 | 100 | 100 | Text below 55. Blue versus navy still needs review. |
| 4/22 | Smartphone, 1 | 48 | 60 | - | 75 | 0 | Below 55 after missing photo and different locations. Brief finder description. Now eligible on category, text and dates. |
| 5/23 | Laptop, 1 | 69 | 68 | 94 | 65 | 100 | Reported found three days before loss. The 0.85 penalty reduced 81 to 69. Review remains necessary. |
| 7/25 | Keys, 1 | 51 | 62 | - | 87 | 0 | Missing photos and different places left the score below 55. Now eligible through text, category and dates. |
| 8/26 | Folder, 1 | 60 | 38 | - | 87 | 100 | Brief description, no comparable photo and insufficient text. Still for review. |
| 12/30 | Earbuds, 2 | 84 | 64 | 97 | 100 | 100 | Candidate 36 scored 86 with text 67 and equal date. Close alternatives with corroboration can now both qualify. |
| 14/32 | Power bank, 1 | 76 | 46 | 97 | 87 | 100 | Text failed despite brand, place, date and image agreement. Now eligible. |

Four prior misses recovered. One previously correct sweatshirt alert (9/27, score 72) moved to review because the brands conflict. This leaves four missed automatic alerts. Ten incorrect automatic pairs remain, half of the total. Validate on consented photographs, ambiguous dates, additional brands and multiple organizations before making real-world claims.

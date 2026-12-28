# Evaluate matching on labeled recovery data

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

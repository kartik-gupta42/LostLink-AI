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
- Alert counts simulate the top five candidates scoring at least 55 for each lost query against all found reports. False alert share includes unmatched queries and is null if no alerts fire. This static simulation does not reproduce chronological delivery.
- The text-only baseline uses the text component without image, place, date or category penalties. Category is part of the encoded text.

Synthetic unit tests exercise arithmetic and edge cases only. Do not present them as model accuracy.

For generated fixtures use --source synthetic. Include optional brand, colour and distinctive fields. Use one eligible candidate pool per run, since the offline CLI does not apply live tenant policies. The image-only run excludes unscorable pairs from ranking. Precision@5 divides hits by five, and recall@5 divides by eligible positives per matched query. False-positive rate divides false alerts by all eligible negative pairs. Ranking milliseconds per query exclude feature extraction and include the full comparison calculation even for component baselines.

A Windows smoke run used three synthetic lost queries, five found records and solid-colour images. Two queries had matching labels. Local combined scoring emitted three alerts including one incorrect alert. These fixtures only check the pipeline. They cannot establish model performance.

## Reproducible baseline on Windows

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

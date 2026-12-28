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

# Matching design

Only open opposite-type reports by different users qualify. The score is a weighted average of available factors, rounded to a percentage. It is a ranking heuristic, not an ownership probability.

| Factor | Weight | Computation |
|---|---:|---|
| Text | 40 | Cosine similarity of title, category and description |
| Image | 35 | Cosine similarity when both photos exist |
| Location | 15 | exp(−approximate metres / 500) for paired coordinates, otherwise exact case-insensitive place match |
| Date | 10 | exp(−absolute day gap / 7) |

Missing photos remove the image weight from the denominator. Negative cosine values clamp to zero. The UI shows the best ten candidates and the component values. A new report triggers notices for up to five pairs scoring 55 or higher. These weights and threshold are initial design choices.

Local mode uses normalized hashed character n-grams and OpenCV HSV histograms. Similar colors can produce false matches. Semantic mode uses Sentence Transformers all-MiniLM-L6-v2 for language and clip-ViT-B-32 for photos. Model initialization is lazy. Missing models produce an explicit error. Switching modes requires reindexing.

Embeddings live in JSON so both modes share a schema. If the vector extension exists, PostgreSQL computes cosine distance through vector casts. Otherwise NumPy takes dot products of normalized vectors. No approximate index is used.

For evaluation, obtain consent for a labeled set of paired reports and distractors. Split by physical item, hold out a test set, measure recall at 1 and 5, reciprocal rank and false alert rate, and compare with text-only ranking. No accuracy claim is made here.

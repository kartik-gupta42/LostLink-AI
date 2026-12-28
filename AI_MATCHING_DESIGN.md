# Matching design

An open report can match an open report of the opposite kind from a different account. Only the report author can request its ranked list. Private evidence, verification notes and contact details never enter the embeddings.

| Signal | Weight | Computation |
|---|---:|---|
| Text | 40 | Cosine similarity of title, category and public description |
| Image | 35 | Image similarity when both reports have a photo |
| Location | 15 | exp(−metres / 500) for two pins, otherwise equality of normalized place names |
| Date | 10 | exp(−absolute day gap / 7) |

The algorithm divides the weighted sum by the available weights. It clips negative cosine similarities to zero. Missing images remove the entire image weight. Place names ignore case, punctuation and repeated whitespace. Distance uses a campus-scale approximation.

## Engines

Local mode uses normalized character n-grams and OpenCV HSV histograms. When both photos have enough edges, image similarity combines 65% colour and 35% spatial edge density in an 8 by 8 grid. Old records without edge features continue using colour. Reindex to add the new feature to older photos.

Semantic mode uses Sentence Transformers all-MiniLM-L6-v2 for language and clip-ViT-B-32 for photos. Only explicit setup can fetch weights. Normal requests load from the local cache. Unavailable models produce HTTP 503. Mixed engines or incompatible vector dimensions require reindexing.

JSON stores the feature arrays. PostgreSQL uses pgvector cosine distance when installed. Otherwise NumPy computes cosine similarity. The small edge descriptors always use NumPy. There is no approximate index.

## Ranking and notifications

Different named categories multiply the combined score by 0.65 unless one category is Other. A local photo match with text similarity below 20% cannot exceed 49%. This reduces alerts based on colour alone but can miss genuine matches with different descriptions. These are uncalibrated defaults. The percentage describes similarity, not the probability of ownership.

The UI shows up to ten candidates in descending score order, with report ID breaking ties. It includes component values and explains missing photos, location comparisons and penalties. New reports trigger notices for up to five candidates scoring at least 55%.

## Evaluation

See [the evaluation guide](docs/EVALUATION.md) for the input schema, text-only baseline and metric definitions. No real-world accuracy estimate has been established.

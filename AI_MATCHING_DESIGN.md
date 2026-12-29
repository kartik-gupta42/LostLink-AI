# Matching design

An open report can match an open report of the opposite kind from a different account. The author requests personal matches. Admins can compare non-private items in their own operations queue. Private evidence, verification notes and contact details never enter the embeddings.

| Signal | Weight | Computation |
|---|---:|---|
| Text | 40 | Cosine similarity of title, category, description, brand, colour and distinctive features |
| Image | 35 | Image similarity when both reports have a photo |
| Location | 15 | exp(−metres / 500) for two pins, otherwise equality of normalized place names |
| Date | 10 | exp(−absolute day gap / 7) |

The algorithm divides the weighted sum by the available weights. It clips negative cosine similarities to zero. Missing images remove the entire image weight. Place names ignore case, punctuation and repeated whitespace. Distance uses a campus-scale approximation.

## Engines

Local mode uses normalized character n-grams and OpenCV HSV histograms. When both photos have enough edges, image similarity combines 65% colour and 35% spatial edge density in an 8 by 8 grid. Old records without edge features continue using colour. Reindex to add the new feature to older photos.

Semantic mode uses Sentence Transformers all-MiniLM-L6-v2 for language and clip-ViT-B-32 for photos. Only explicit setup can fetch weights. Normal requests load from the local cache. Semantic startup fails if either model cannot run. Encoding errors during report handling return HTTP 503. Mixed engines or incompatible vector dimensions require reindexing.

JSON stores the feature arrays. PostgreSQL uses pgvector cosine distance when installed. Otherwise NumPy computes cosine similarity. The small edge descriptors always use NumPy. There is no approximate index.

## Ranking and notifications

Different named categories multiply the combined score by 0.65 unless one category is Other. A local photo match with text similarity below 20% cannot exceed 49%. This reduces alerts based on colour alone but can miss genuine matches with different descriptions. These are uncalibrated defaults. The percentage describes similarity, not the probability of ownership.

The UI shows up to ten candidates in descending score order, with report ID breaking ties. It includes component values and explains missing photos, location comparisons and penalties. New reports consider the first five candidates scoring at least 55%. For local features only, suppress an alert if another qualifying candidate has the same available components, a higher total, higher text similarity and equal or better values on every component. The check uses displayed integer scores. Keep ties, different evidence sets and trade-offs. All suggestions remain available in their original rank order. The filter never reads item labels or controls claim eligibility. See the evaluation guide for the risk of missed alerts.

## Evaluation

See [the evaluation guide](docs/EVALUATION.md) for the input schema, text-only baseline and metric definitions. No real-world accuracy estimate has been established.

## Eligibility and privacy

Private candidates are excluded. Public sharing requires platform discovery enabled, active organizations with public and share enabled on both sides, two public reports and a date gap within both windows. Cross-workspace pins are rounded to two decimals before comparison. Identical free-text place names in different organizations give no location credit. The external summary omits photos, descriptions, exact place names and contacts. External recommendations require staff coordination. They do not authorize cross-tenant claims.

Each conflicting supplied brand or colour multiplies the score by 0.85. Missing attributes are explained. Same-kind duplicate review uses the same comparison within the organization. An administrator explicitly dismisses or merges a pair. The lower ID survives and the secondary record remains linked in history.

## Inference checks

The loader caches each encoder by model ID and download mode. A configured local directory prevents network fetches for that encoder. Semantic indexing requires MiniLM vectors of length 384 and CLIP vectors of length 512 when images are supplied. Unreadable stored photos raise a validation error. A missing model produces a service error in explicitly selected semantic mode. Local mode stays independent of the optional packages. For measured synthetic results and their limits see [Evaluation](docs/EVALUATION.md).

## Verified semantic runtime

On 28 December 2026 the Windows API loaded both models from the local cache with hub and Transformers network access disabled. The startup check runs the ordinary clean_photo and encode functions with a generated PNG and a fictional description. It publishes only engine, model IDs, measured lengths and the synthetic probe label under /api/health. Subsequent calls reuse the process cache. The independent HTTP test additionally checked actual report ingestion and match retrieval.

Revision 003 stores embeddings in reports.features as JSON. PostgreSQL casts each compatible pair to vector for cosine comparison. No fixed vector columns needed resizing. Semantic text vectors have 384 values and CLIP image vectors have 512. A missing image leaves the image field null. Reindexing is ordered by report ID and updates derived features only in a single transaction. Stop concurrent writes before switching because locking existing rows does not prevent new inserts.

Scores retain the 40/35/15/10 weights. Component values are rounded for display after scoring. Local and semantic alerts have different evidence requirements. See the [measured comparison](docs/EVALUATION.md) before interpreting the alert threshold.

## Semantic matching, phase 2

For opposite kinds, compare actual event days regardless of submission order. Discovery more than one day before loss multiplies similarity by 0.85. This uses the existing attribute penalty scale and allows a day for uncertainty. A conflict of this kind, two different specific categories, or displayed text similarity below 55 sets manual_review_only and explains why. The top ten remain browsable under the existing access rules. No automatic alert is sent for these pairs. Same-kind duplicate checks skip these rules.

Among the remaining top five scoring at least 55, another eligible candidate with the same available signals suppresses a notification only if it has strictly higher total and text scores and at least equal date similarity. Matching location or similar imagery alone cannot override that rule. Equal scores and different photo availability prevent suppression by this comparison. The flag describes pair-level restrictions only. A false flag does not guarantee delivery.

Incorrect dates, inconsistent category names and paraphrases with low text scores may suppress genuine alerts. A different item with better text and date scores can suppress a visually stronger candidate. Review the ranked list when evidence is ambiguous. These rules do not change the ownership workflow, embeddings, permissions, database or model weights. No reindex is required.

## Phase 4 notification policy

This supersedes the earlier notification rules. MiniLM and CLIP, component weights, score penalties, ordering and database schema are unchanged. No reindex is needed. A decision describes current eligibility. An alert is considered when an open report is created. Refreshes, edits and viewing a match do not deliver additional automatic messages.

- Strong candidates are eligible in the top five. The default score cutoff is 55. Semantic text normally needs 55. Text between 40 and 54 needs the same supplied brand, image and location at least 80, and date at least 65. When photo comparison is unavailable, text at least 55, date at least 65 and the same specific category permit a total up to ten points below the cutoff, subject to the overall floor of 40.
- Uncertain candidates remain visible for manual review. Examples include reversed dates by more than one day, inconsistent supplied brand or colour, two descriptions without extra detail, inadequate textual support, competing evidence and results outside the automatic window. The text floor for local features is 20. Sparse description detection uses token overlap and a small English filler list. It cannot infer all generic descriptions.
- Incompatible candidates have conflicting specific categories or insufficient overall similarity. A chronology contradiction takes review priority over a low total when categories agree. Authorized searches and ranked lists retain the candidate. No score is evidence of ownership.

The earlier stronger-candidate rule still applies within the eligible window. A semantic runner-up within five points can remain eligible if its supplied brand matches and image, date and location are each at least 80. An automatic match is a suggestion to verify identity through the ordinary private claim workflow.

The current top ten are computed after permission and date-window checks. For an uncertain same-organization pair, submission sends one review request per eligible organization owner or administrator other than the submitting author. It references only the local report ID. Reviewers use Custody and Review matches. No new queue table or automatic claim is created. If no eligible reviewer exists, the user can still inspect the list. Private submissions send no alerts. Cross-organization suggestions retain consent and redaction checks and do not forward manual reviews between organizations. Administrator rankings use their local candidate pool, so comparisons may differ from an author's shared view.

Automatic notices are grouped by workspace and recipient per submission, with the highest eligible score first. Exact repeat submissions by the same author with an open matching copy skip delivery while preserving both reports. The comparison includes normalized photo bytes, visible details, placement, contact preference and visibility. Private proof is excluded. PostgreSQL serializes this check per author. Edited copies, different authors and near-duplicates may still produce new messages. The policy is not an exactly-once guarantee across arbitrary retries or a substitute for duplicate moderation.

See [evaluation and limits](docs/EVALUATION.md).

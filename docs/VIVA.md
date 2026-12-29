# LostLink AI viva practice

**1. Why split React and FastAPI?** React maintains navigation, forms and display state. FastAPI validates requests and enforces permissions even if a client skips the interface.

**2. How does a report move through REST?** The client posts multipart form data to /api/reports. The server validates the JSON details, checks workspace rules, sanitizes any photo, generates features and commits the record. A GET request retrieves ranked candidates.

**3. Why use PostgreSQL?** Foreign keys, uniqueness constraints and row locks let the service coordinate claims and custody in transactions.

**4. What does pgvector do here?** The service binds feature arrays and casts them to vectors for cosine distance. The arrays live in JSON. There is no indexed nearest-neighbour search in this implementation.

**5. What is an embedding?** It is a numeric representation learned by a model. Normalization gives a nonzero vector unit length so its direction can be compared consistently.

**6. Why two pretrained models?** MiniLM represents short text in 384 dimensions. CLIP represents photos in 512 dimensions. Each modality is compared with its own counterpart.

**7. What is cosine similarity?** The dot product divided by both vector lengths. The pgvector distance operator returns cosine distance, so the code subtracts that distance from one.

**8. What if no photo exists?** Omit the image factor and divide the remaining weighted sum by 65. The explanation indicates the missing comparison.

**9. Why can a high score trigger manual review?** A conflicting brand or a found date before the loss can outweigh the score. The seeded second backpack demonstrates this at 82.

**10. Why does 20% Precision@5 coexist with 100% Recall@5?** There is one labelled target per paired query. One hit occupies one of five result slots and retrieves the entire relevant set.

**11. How do alert errors differ from ranking errors?** Ranking measures the order of candidates. Alert evaluation counts eligible pairs. Ten true and ten false alerts yield 50% precision. Four missed positives reduce recall to 10/14.

**12. How is tenant isolation enforced?** FastAPI checks the session and active membership, resolves the workspace and scopes queries. Sharing requires public reports and compatible policies. Staff assignments narrow operational access.

**13. Can a JWT be revoked?** Yes. Its identifier must match an unexpired database session for the same user. Logout and global suspension remove session records.

**14. Why Argon2?** It makes password guesses computationally and memory intensive. The library manages salts. The login path also performs a dummy verification for unknown accounts.

**15. How do mailbox codes work?** A random eight-digit code is bound to the email and purpose with a keyed digest. It expires after ten minutes, has five guesses and is consumed on success. The tests intercept delivery.

**16. What if two reviewers approve concurrently?** Each locks the relevant reports in a consistent order and refreshes the claim. Once one reviewer reserves the item the second receives a conflict.

**17. Is scanning a QR code evidence of ownership?** No. A passport link enables a finder to submit a sighting. A custody link identifies a staff record. A separate human decision is required.

**18. How do notifications reconnect?** EventSource reconnects and the visible client polls every 30 seconds. An invalidation prompts a fresh authorized read. Read history remains in PostgreSQL.

**19. What risks remain?** QR URLs may be copied, broad visual similarity can cause false alerts, demo registration can reveal duplicates and local throttling does not coordinate multiple workers.

**20. What would you validate next?** Use consented cross-venue cases, hold out entire objects, measure incorrect alerts per user and latency at increasing corpus sizes, then verify real email, speech and assistive technology with permission.

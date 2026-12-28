# HTTP API

All paths below are relative to /api. Use the frontend proxy at http://localhost:5177/api. Use http://127.0.0.1:8017/openapi.json for generated request types. Send X-LostLink with value 1 on every write and retain the session cookie. Swagger's default interactive requests need this additional header.

| Method and path | Permission | Payload or result |
|---|---|---|
| GET /health | Public | Database and vector availability |
| POST /register, /login | Public | email and password, plus name on registration. Returns profile and sets cookie |
| GET /me, POST /logout | Current browser | Read profile or clear session |
| PATCH /me | Member | Change display name using name |
| POST /me/password | Member | current and password, each 10 to 128 characters. Rotates all sessions |
| POST /me/sign-out-all | Member | Revoke all sessions and clear the cookie |
| GET /reports/{id}/edit | Author | Editable report including private verification detail |
| PUT /reports/{id} | Author | Multipart details and optional replacement photo or remove_photo=true. Kind is immutable |
| POST /reports/{id}/withdraw | Author | Remove an open report from matching and keep it in history |
| GET /reports | Member | Open reports plus personal history |
| POST /reports | Member | Multipart details JSON string and optional photo file |
| GET /reports/{id}/photo | Member with access | Sanitized JPEG |
| GET /reports/{id}/matches | Open report author | Ranked candidates, score, engine, reasons |
| POST /claims | Member | found ID, optional lost ID, evidence of 12–1000 characters |
| GET /claims | Member | Own claim history. Admins see review queue with evidence for independent review |
| POST /claims/{id}/decision | Independent admin | action of approve, reject or handover and note of 5–300 characters |
| GET /analytics | Admin | Report and claim states, counts by category |
| GET /notices, POST /notices/read | Member | Inbox and mark all read |
| POST /passports, GET /passports | Member | Create with label or list personal tags |
| GET /passports/{id}/qr, DELETE /passports/{id} | Owner | PNG or permanent revocation |
| POST /return/{token} | Tag holder | location string. One accepted message per minute per tag |

Example details field

```json
{"kind":"lost","title":"Black wallet","category":"Wallets","description":"Small leather wallet","day":"2026-10-01","location":"Library","secret":"Green lining"}
```

Optional lat and lng must be supplied together. Responses use 401 for missing authentication, 403 for permission, 404 for unavailable resources, 409 for stale transitions or duplicates, 413 for large files, 422 for invalid data, 429 for tag cooldown and 503 for unavailable models.

Editing and withdrawal require an open report without pending or approved claims. An edit recomputes features without sending a second batch of alerts. The owner edit view is private.

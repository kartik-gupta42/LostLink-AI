# HTTP API

## Additional API routes, revisions 004 and 005

All paths below use the /api prefix. Include X-LostLink: 1 on writes and the selected X-Organization header on workspace requests. See the running [OpenAPI schema](http://127.0.0.1:8017/docs) for exact payload types.

| Method and path | Use |
|---|---|
| GET /auth/options | Registration requirement and configured mail availability |
| POST /auth/code | Email and purpose of registration or password reset |
| POST /auth/reset | Email, eight-digit code and new password |
| POST /me/code | Authenticated purpose query of verification or password change |
| POST /me/verify | Consume a verification code |
| GET /accounts · POST /accounts/{uid}/{state} | Platform account list and active or suspended status |
| POST /members/{uid}/{state} | Workspace membership status |
| POST /complaints/{rid}?reason=spam | Flag visible, open reports by another member |
| GET /complaints | Workspace admin queue |
| POST /complaints/{rid}/{uid}/{decision} | Mark reviewed or dismissed separately from report moderation |
| GET /insights · GET /platform/insights | Inclusive start and end dates in ISO format, admin and platform scope respectively |

The authenticated reports list accepts visibility of public, organization or private and sort of newest, oldest, day or title. Filters narrow the authorized result set. A verified password change also requires a code. Mail configuration failures return 503 and throttling returns 429.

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

## Organization routes

Use X-Organization with a numeric ID or workspace as a query parameter for media and event streams. Omission selects the account home. GET /me identifies the account. GET /workspace returns the active membership. All paths below use /api.

| Operation | Access and behavior |
|---|---|
| GET /public | Anonymous open summaries with offset and limit, country, city, org_id, category, brand, colour, q, kind, start and end |
| GET /reports and /totals | Member search adds place_id, location, status, mine and explore. Limit defaults to 50 and caps at 100. Totals count visible open reports |
| GET or POST /organizations | Memberships and invitations or a pending application |
| POST /organizations/{id}/accept | Invited account |
| GET or PUT /organization, GET or POST /organization/logo | Members read, owner updates. Upload a multipart photo |
| PUT /organization/policy | Owner sets public, share and window in days |
| GET or POST /places | Members list, admins create using name, kind, optional parent and paired coordinates |
| GET or POST /members | Admins list, owner invites by registered email, role and optional place_id |
| GET /audit | Organization admins see recent events |
| GET or PUT /platform | Platform analytics or registration and public_search switches |
| POST /platform/{id}/members or /platform/{id}/{status} | Platform assignment or active and suspended transitions |
| GET /operations | Staff and admins list eligible reports |
| POST /operations/{id}/custody | Staff or admin sends status accepted, stored or transferred with note |
| GET /operations/{id}/qr or /history, GET /custody/{token} | Authorized staff and admins only |
| GET /operations/{id}/similar | Admin compares duplicates by default. Use duplicates=false for opposite kinds |
| POST /operations/{id}/moderate or /operations/{id}/duplicates/{other} | Admin query action hide or restore, merge or dismiss respectively |
| POST /claims/{id}/evidence | Independent reviewer requests more information and claimant answers, both using note |
| GET /events?workspace={id} | Authenticated event stream with notice ID updates |

Report details accept brand, colour, distinctive, contact (in-app or staff), place_id and visibility (organization, public or private). Public visibility requires permission. Guests cannot submit reports. A custody tag prevents report edits and withdrawal.

## Notification decisions

GET /api/reports/{rid}/matches and GET /api/operations/{rid}/similar?duplicates=false include decision (strong, uncertain or incompatible), decision_reason and manual_review_only for each suggested pair. Existing score, reasons, explanation and engine fields remain. manual_review_only is true when automatic delivery is suppressed. Neither flag confirms earlier delivery or claim eligibility. The administrator endpoint remains workspace scoped. Duplicates use their separate moderation workflow. Reading these endpoints does not enqueue notifications. See [decision rules](AI_MATCHING_DESIGN.md).

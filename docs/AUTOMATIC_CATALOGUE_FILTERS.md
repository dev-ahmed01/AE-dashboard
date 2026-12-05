# Automatic catalogue filtering — staged implementation

## Baseline audit (5 December 2026)
The approved Kingston prototype in Clone uses 21 logical controls (including query and sort), rather than 100 independent tags. Options within amenities, payment, room type etc. are values, not fields. Compare Clone main commit 76af3d7 with AE-dashboard baseline 042e5c4.

The dashboard already owns properties, rooms, tenancy plans, amenities, landmarks, policies and approved publication snapshots. Do not maintain a second manually edited tag list. The production /api/listing-catalogue currently exposes a limited summary; /listings renders all cards, and archive.js only filters query, type and bills client-side. The demo prototype is NOT the production source of truth.

The canonical registry is apps/api/filter_registry.py. 'ready' means a direct field exists, not that archive integration is finished. 'normalize' requires deterministic interpretation; 'gap' requires new structured source data. Unknown is not false. Do not derive guarantor, sharing, student eligibility, locality or commute from arbitrary descriptions. Do not map review count to actual popularity without an explicit, approved definition.

## Phases and acceptance gates
1. Registry and audit: full coverage of controls, stable keys, correct scopes, explicit gaps, tests.
2. Normalization: canonical room and amenity IDs and exact approved aliases, unknown terms preserved; no fuzzy or AI inference at query time. Verify existing labels and no negative inference.
3. Search: normalized property/room/tenancy projection from approved snapshot, operational withdrawals honored, same-room/same-tenancy predicates, freshness and matching rate, pagination and counts. Initially validate with fixtures; indexed SQL projection and load test required before production scale. No illustrative data.
4. UI: use existing approved archive shell and admin section styles. Wire all supported controls to server queries; disable unsupported controls rather than pretend. Preserve mobile behavior, save state, reset and navigation. Add staff readiness view derived from the same source, no separate tagging step. Browser QA desktop/mobile.
5. Bulk imports: linked property, room, tenancy, amenity and policy records; dry-run validation, stable provider IDs, duplicate detection, isolated drafts, repeatable imports, rollback and per-row diagnostics. Test 100/1000 records.
6. Evidence-assisted extraction: authorised inputs, confidence and evidence, human approval; no fabricated terms, no automatic publish. Secure file handling and provider data licensing.
7. Partner integrations: approved feed adapters, freshness, withdrawals, audit history, monitoring, reconciliation and recovery.

Do not deploy a phase before its acceptance gate passes. Existing public UI and live inventory remain unchanged until verified integration. Record all decisions, benchmark results and failure cases in this document as work proceeds.

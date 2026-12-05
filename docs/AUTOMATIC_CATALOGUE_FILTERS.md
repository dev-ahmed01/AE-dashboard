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


## Phase 3 reference search contract
`POST /api/listing-search` accepts a validated JSON filter request and returns distinct matching property cards, the cheapest qualifying rate for the requested currency/period, room IDs, bounded pages and current-result facet counts. It reads published snapshots only, excluding demo, archived and legacy rows without an approved snapshot. Operational withdrawals are respected by published_property. Rates must have a check date within the previous 30 days (inclusive), and only explicitly available non-illustrative plans qualify. Room prices are inherited when a plan's own price is null. A missing or unconfirmed rate never satisfies a budget. A property with no confirmed candidate may still appear in an unfiltered property search. No manual tags or duplicate editing.

Example request: `{"room_type":"Studio","budget":350,"move_in_month":9,"move_in_year":2027,"amenities":["Gym"],"page":1,"page_size":24}`.

Supported fields: q, city, university, room_type, budget, currency, period, bills, amenities, move_in_month, move_in_year, duration, min_room_size, max_flat_residents, occupancy (explicit individual/couples only), accessibility, pets, sort (default/low/high/rated), page, page_size. Unknown options and unsupported fields are rejected, not ignored. The flats field represents total residents sharing a flat, not other flatmates; the UI must reflect that distinction. Guests, group bookings, popularity, payment, guarantor, locality, commute, sharing preference and student type are deliberately unsupported until reliable source fields exist. Amenity/accessibility claims specific to a room must match that room. Exact university labels are used until a canonical university registry exists. Facet counts describe current matching properties, not counts with the current facet removed.

The endpoint is additive; the existing /listings and /api/listing-catalogue are unchanged. This reference implementation batches room loading but scans all published snapshots and sorts in memory. Before production rollout, implement indexed relational projection, freshness/withdrawal synchronization, SQL query and load tests on PostgreSQL. The 1,000-property synthetic correctness regression does not establish database throughput or latency. Phase 4 must preserve the existing UI and wire only verified supported controls.


## Phase 3B indexed database projection
Migration 0016_catalogue_index creates catalogue_property_index, catalogue_candidate_index and catalogue_property_facet; it backfills existing approved publication snapshots in the migration transaction. Publishing updates the projection in the same database transaction; archiving/restoring/deleting clears it. Search joins the currently published property/version and currently active, available room, preventing unpublished edits or operational withdrawals from leaking. Price freshness and valid move-in/end dates are evaluated at request time without a cron dependency. Queries use indexed city, room type, rate, date and facet lookups. SQL performs filtering, distinct property counts, min matching rate, sorting and pagination; only the selected page is hydrated. PostgreSQL requests use repeatable-read isolation to keep page and facet counts consistent under concurrent updates. The original Python engine remains a reference oracle for regression testing.

A dedicated CI PostgreSQL 16 database checks migration compatibility and 1,000 properties / 10,000 candidate rows. This is a database correctness/scale regression, not a production latency benchmark. Actual production-sized load testing, query plans, and concurrency measurements remain required before claiming capacity. No changes to current public HTML or dashboard UI in this phase.

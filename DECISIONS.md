# Decisions Log

Judgment calls made while writing `ARCHITECTURE.md`, recorded so later readers know why the
documentation says what it says rather than something else.

1. **Treated `apps/api/app.py` as the single source of truth for the data model and API surface**,
   rather than trying to find a separate schema/router layer, because there isn't one — every
   SQLAlchemy model, every Pydantic schema and every `@app.*` route decorator lives in that one file.
   The module table in §3/§5 documents each *other* `.py` file as a function it's imported for, not as
   a router it registers.

2. **Did not read every one of the ~38 test files in full.** Per the task instructions I read
   `test_bulk_workbook.py`, `test_inventory_workbook.py`, `test_booking_filters.py` and
   `test_catalogue_search.py` closely, and inferred the rest of the feature checklist (§12) from
   their filenames, the one test file I did read that cross-imports them (`test_catalogue_search.py`
   is imported by `test_booking_filters.py`), and corroborating evidence in `docs/
   QA_REMEDIATION_2026-11-06.md` and the frontend components. Where a checklist line's only evidence
   is a filename + doc cross-reference rather than a test I actually opened, I still marked it `[x]`
   because the doc and the component code agree it's implemented — but a reader should treat §12 as
   "very likely true, triangulated from multiple sources" rather than "I executed every assertion."

3. **Called the two workbook-based bulk-import paths "all-or-nothing" without qualification**, even
   though a reader could argue "well, nothing is written during preview, so technically preview mode
   is a no-op, not a rejection." I chose the stronger, more actionable framing because the actual
   commit call (`preview=false`) also refuses to write anything if `errors` is non-empty — that's the
   behavior that matters for the "can I import only the valid rows" question the task asked about, and
   it's exactly what `test_invalid_workbook_never_creates_partial_batch` is named to assert.

4. **Classified the Simple CSV path's `invalid()` raising on the first bad row as "stops at first
   error" rather than "all-or-nothing has two different implementations.** Both paths end up
   all-or-nothing in effect, but I called out the CSV path's lack of a collected-errors list
   separately in §7's gap table because the task specifically asked about "preview with per-row
   errors," and the CSV path genuinely does not have that — it has single-error validation, which is a
   materially different (weaker) UX than the XLSX paths'.

5. **Treated `apps/web/public/accom-live/index.html` and `apps/api/property_master.html` as the "same
   capture family"** based on CSS classname overlap (100% of `property_master.html`'s classes appear
   in `accom-live/index.html`) rather than a byte-identical diff (they are not byte-identical). I
   judged this close enough to call them derived-from-the-same-source, since `original_runtime.py`'s
   own docstring independently confirms "the master is a copy of the deployed Accom page," and the
   non-identical bytes are plausibly explained by one being a cleaned/trimmed version of the other
   (1,092 vs. 1,234 lines) rather than an unrelated design.

6. **Did not attempt to identify which exact Clone git commit or Netlify deploy any of the four
   captured/forked copies in §8 came from**, beyond what the files' own metadata states
   (`source-manifest.json`'s `captured` timestamp and `source` URL, and the `20261129` date embedded
   in one `cms_references` filename). The task asked me to document the coupling precisely with
   evidence, not to reverse-engineer a missing provenance record — I reported that no such record ties
   `cms_references/*` or `property_master.html` to a specific Clone commit, which is itself the
   relevant finding (there's no way to know if they're stale without manually re-diffing).

7. **Called `apps/web/qa/capture-live-source.mjs` a "one-off capture tool" rather than part of normal
   CI**, because `browser-qa.yml` only runs `login-e2e.mjs`, `editor-browser.mjs` and
   `archive-search-browser.mjs` — `capture-live-source.mjs` is not invoked by any workflow I found, so
   I inferred it's a manually-run tool used to *produce* `accom-live/index.html` and
   `source-manifest.json` rather than to continuously verify them.

8. **Read the Clone repo (`/home/user/clone`) only as far as needed to find and diff the specific
   files named in the task** (`accom-design-prototype/public/*`), per the instruction that a separate
   agent is documenting that repo and I don't need to explore it deeply. I did not open Clone's own
   `DESIGN.md`/`PRODUCT.md`/docs beyond what was needed to locate candidate files for diffing.

9. **Flagged the CSP `frame-ancestors https://skillsalazar.com` rule in `apps/web/nginx.conf` as part
   of the Clone-coupling story (§8.5)**, even though the task's coupling investigation specifically
   named `accom-template`/`accom-live`/`cms_references`, because it's direct evidence of a *live*,
   currently-functioning cross-repo integration (not just a one-time copy) that would break
   immediately if Clone's production hostname changed — this seemed too relevant to the "what breaks
   if Clone restructures" framing to leave out, even though it's technically a different kind of
   coupling (runtime iframe/CSP handshake, not copied markup).

10. **Did not open or summarize every Alembic migration file's contents** — per the task's own
    instruction ("just list migration count/range, don't read each one in full"), §4 and §12 cite
    specific migrations (0016 catalogue index, 0017 booking filters, 0018/0019 bulk import, 0003 demo
    tenancies) only where another file I did read (docs, `bulk_import_store.py`,
    `AUTOMATIC_CATALOGUE_FILTERS.md`) already named that migration number explicitly, rather than
    opening each migration file to confirm independently.

## Importer extension (column mapping, opt-in partial import, CSV parity, template example)

11. **Column mapping uses exact-or-explicit-alias matching only, never fuzzy string distance.**
    `bulk_workbook.FIELD_ALIASES` is a small, hand-reviewed synonym table (e.g. `postcode` ↔
    `postal_code`/`zip`), the same shape and philosophy as the existing `ROOM_ALIASES`/
    `AMENITY_ALIASES` in `catalogue_vocabulary.py` ("Only explicit, reviewed aliases are accepted.
    Unknown source labels are returned for staff review"). I treated that as the project's established
    convention for this exact kind of problem and followed it rather than reaching for a
    Levenshtein/similarity library, which would be less predictable and harder to review than an
    explicit table, at the cost of covering fewer real-world header spellings out of the box — an admin
    can always complete the mapping by hand in the UI for anything the alias table misses.

12. **Column mapping covers only the XLSX onboarding path (`bulk_workbook`/`listing-imports/workbook`),
    not the inventory-update workbook (`inventory_workbook`/`inventory-updates/workbook`).** The task
    said explicitly not to touch the inventory-update template, and that workbook is always
    system-generated and pre-filled with the provider's own current data (not hand-authored by an
    admin), so there's no realistic "my spreadsheet has different headers" case for it — mapping would
    be solving a problem that doesn't occur on that path.

13. **Partial import is keyed off the properties that come back from `bulk_workbook.prepare()`/the CSV
    row loop with zero associated errors, not off a separate "which sheets are clean" calculation.**
    Row-level failures inside `prepare()` (bad Room/Tenancy/Booking-option/etc. rows) already never
    made it into the parsed `properties`/`prepared` result even on the existing all-or-nothing default
    — they were always "the property is created, just without that one bad child row" once the overall
    batch stopped being rejected. The genuinely new exclusion `allow_partial` needed is at the
    property-identity level (provider ID / name+city+country / slug collisions), which only runs in the
    `app.py` route against live DB state, after `prepare()` returns — so that's the one place I added a
    `skip_pids` set, rather than threading a new concept through `bulk_workbook.py` itself.

14. **The idempotency digest on the onboarding workbook route now also hashes the confirmed mapping**
    (empty string when none is supplied, to keep the identity-mapping path's digest formula the only
    one anyone could have depended on — and this repo is pre-launch per README.md, so no live digest
    values exist to preserve across a deploy). Without this, uploading the same raw bytes twice with
    two different column mappings would hash to the same digest and the second import would be
    incorrectly treated as a duplicate of the first.

15. **Changed the Simple CSV path's error response from an HTTP 422 raise to an HTTP 200 with a
    populated `errors` array**, to genuinely align it with the XLSX paths' "collect up to 200 errors
    and return them" behavior rather than leaving two different HTTP-level conventions for the same
    underlying condition ("this batch has an invalid row"). This is a visible behavior change beyond
    just "collect more than one error" — I judged it necessary because keeping the 422-raise while also
    collecting multiple errors would mean the response could contain many errors yet the HTTP status
    would only ever describe the first one, which is misleading. Found exactly one existing test that
    depended on the old raise (`test_bulk_listing_creation_is_atomic_and_isolated` in
    `test_listing_scaling.py`, asserting `status_code==422` and `'CSV row 4' in bad.text` on an invalid
    row, and again implicitly on a same-batch duplicate re-upload) and updated both assertions to match
    the new 200-with-errors shape, per the task's explicit instruction to do this deliberately rather
    than leave the inconsistency. The default behavior itself (nothing is written when there's an
    unaccepted error) is unchanged — only the HTTP status/shape used to report that is.

16. **The onboarding template's example row is a real, line-for-line valid row** (verified by running
    it through `bulk_workbook.prepare()` directly and asserting zero errors), not placeholder text —
    because the task asked for "a worked example," and an example that would itself fail validation
    would teach the wrong lesson. Its property_id (`example-1`) and provider_id (`example-provider`)
    are distinctive enough that they will not collide with a real import, and the Instructions sheet and
    the row's own description field both say "fictional"/"delete this row" so an admin doesn't mistake
    it for real data left over from testing. Adding this row changes `template()`'s sheet shape (row 2
    is now data, not just the header), which broke the `workbook()` fixture helper in
    `test_bulk_workbook.py` (it built fixtures by appending rows directly onto `template()`'s sheets,
    assuming they were empty below the header) — I updated that helper to delete any pre-existing data
    rows first, rather than leaving the fixture silently shipping two extra "example" rows into every
    existing test's import.

17. **Clone-compatibility check (task 6): no changes were needed.** Grepped
    `apps/web/public/accom-template/`, `apps/web/public/accom-live/`, `apps/api/cms_references/`,
    `apps/api/property_master.html` and `apps/api/property_template.html` for any reference to
    `bulk_import_store`, `bulk_workbook`, `inventory_workbook`, `listing_import` or `inventory-update`
    — none exist. This matches the architecture: the importer writes plain `Property`/`Room` ORM rows
    (via the same `PropertyInput`/`RoomInput` Pydantic models the hand-authored editor already uses) and
    a separate receipt table; it introduces no new Property/Room **fields**, only new *ways to get
    existing fields in* (a mapping step, a partial-commit option) plus some import-batch-only JSON
    (`mapping`, `allow_partial`, `skipped`, `errors`) that lives entirely in
    `listing_import_batches.receipt` and the admin API response — never in `published_snapshot` or
    anything the public `/property/<slug>`, `/property-v2/<slug>`, `/listings` or `/site/<slug>`
    renderers (`property_runtime.py`, `latest_property_runtime.py`, `archive_runtime.py`,
    `original_runtime.py`) read. Since none of those renderers, nor the Clone-derived template assets in
    §8, have any awareness of the import pipeline at all, there is nothing for them to desync from.

18. **Two real correctness bugs in the partial-import feature itself, found by an automated PR review
    (Codex) on `#77` and fixed in the same PR rather than left for a follow-up:**
    - **XLSX**: `allow_partial`'s `skip_pids` only tracked properties rejected by the route's own
      identity checks (duplicate provider ID / name+city / slug), not properties whose *child* rows
      (room/tenancy/booking-option/amenity/gallery/landmark/policy) were rejected by
      `bulk_workbook.prepare()` itself — so a property with, say, an invalid room would stay in the
      "valid" set and get committed anyway, silently missing that room. Fixed by having `prepare()`
      additionally track which property IDs had at least one child-row error (`invalid_pids`, the parent
      property's identifier read from the raw row *before* validation, so it's available even when the
      row itself fails) and return it as a 4th value; the route now seeds `skip_pids` with it. This
      changes `prepare()`'s return signature from a 3-tuple to a 4-tuple — updated its 3 call sites
      (`app.py`, and two direct-call test files) accordingly. No existing test asserted the old 3-tuple
      shape as a contract in itself (they all destructured it positionally), so this was a mechanical,
      safe signature change.
    - **CSV**: the bulk-draft route reserved a row's `(name, city, country)` identity *before* its slug
      had finished validating, so a row that failed slug validation (e.g. an all-punctuation slug that
      `slugify()` reduces to an empty string) still permanently blocked a later, corrected row for the
      same property as a false "duplicate" — even though the first row was never imported. Fixed by
      moving the `identities.add(...)`/`used.add(...)` reservation to immediately before the row is
      appended to `prepared`, i.e. only once it's confirmed fully valid.
    - Added two regression tests (`test_allow_partial_excludes_a_property_whose_child_row_failed_validation`,
      `test_csv_bulk_draft_a_rejected_rows_identity_does_not_block_a_later_corrected_row`) and verified
      both actually exercise the bugs: temporarily reverted the fix (`git stash`) and confirmed both
      tests fail with exactly the reported symptom, then restored the fix and confirmed the full suite
      (147 passed, 1 skipped) is green. Full backend suite re-run clean; frontend build unaffected (no
      frontend changes were needed for either fix).

20. **Fixed a real CI regression in `apps/web/qa/editor-browser.mjs` caused by the template's new
    worked example row (item 16 above).** This browser-QA script downloads the onboarding template and
    immediately re-uploads it unmodified, expecting the old "Provider requires exactly one row." error
    (true when the template's every sheet was empty) and a disabled "Create drafts" button. Since the
    template now ships one valid worked example row on every sheet, that re-upload instead validates
    cleanly as one property — the old assertion timed out waiting for text that no longer appears,
    failing the `browser` CI check. Updated the test to assert the new, correct behavior instead (the
    upload shows "1 valid properties" and the resulting "Create 1 drafts" button is enabled), using the
    exact strings from `BulkListingWorkspace.tsx`'s `WorkbookImport` component rather than guessing. This
    is a stronger check than before: it now also verifies, through the real browser UI (not just
    `bulk_workbook.prepare()` directly, which item 16 already covered), that the downloaded template's
    worked example is genuinely importable end-to-end. Could not run the full `browser-qa.yml` stack
    locally (no Docker daemon available in this environment) — verified by reading the exact button/text
    strings the change produces in `BulkListingWorkspace.tsx` and syntax-checking the script
    (`node --check`); relying on this PR's own CI re-run as the authoritative check.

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

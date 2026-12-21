# Architecture — Accom by Emlen dashboard (AE-dashboard)

Snapshot of what exists in this repository **today**, on branch `restructure/pro-setup`. Written as a
regression checklist: before changing anything, this is the behavior that must still work afterward.

---

## 1. Overview

"Accom by Emlen — Category Page Manager" is an admin dashboard for a student-accommodation
business. It is **not** the public marketing site — that is the sister repository
`dev-ahmed01/Clone` (live at `skillsalazar.com`, checked out locally at `/home/user/clone`). This
dashboard:

- Manages accommodation listings (properties, rooms, tenancy plans, booking options) as real
  relational data with draft/publish workflow, not as freeform page HTML.
- Serves a handful of its own public pages directly from FastAPI (`/listings`, `/property/<slug>`,
  `/property-v2/<slug>`, `/site/<slug>`, legal pages) that render the approved Accom visual design
  using live database content — these are the pages the Clone site's dashboard-login bridge and any
  future integration would link into.
- Runs a student account area (enquiries, saved properties, cashback, internships) for
  prospective/registered students.
- Has exactly **one** admin module in its own left-nav: **Category**, with three tabs — **All
  Pages**, **Add Page**, **Upload Template** — per `README.md` and `docs/QA_REMEDIATION_2026-11-06.md`.
  Rooms, enquiries, cashback, staff and audit history are reached as expandable sections inside All
  Pages, not as separate sidebar items.
- Is explicitly documented as "an improved development foundation, not a verified live launch"
  (README.md) — SMTP, HTTPS, MFA/SSO, backup/restore rehearsal and content/licensing review are
  called out as still required before real students or real data.

Who uses it: Accom by Emlen staff (admin/editor roles) manage listings and respond to enquiries;
students register, browse the (future) public directory, save properties, submit enquiries and
track cashback/internship status.

## 2. Tech stack

- **Backend**: Python 3.12, FastAPI, SQLAlchemy (declarative ORM, no separate repository layer),
  Alembic migrations, PostgreSQL 16 in production / SQLite in tests, Argon2id password hashing
  (`argon2-cffi`), PyJWT (HS256) bearer tokens, `boto3` against an S3-compatible bucket (MinIO image
  `pgsty/silo`), Pillow for image processing (EXIF strip, re-encode), BeautifulSoup4 for HTML
  parsing/templating, openpyxl for the XLSX bulk-import workbooks.
- **Frontend**: React 19 + TypeScript, Vite 6 build, no router/state library — a single `App.tsx`
  (~1050 lines) drives all admin views via `window.location.pathname`; plain `fetch` wrapped in a
  small `api<T>()` helper; `lucide-react` for icons. No CSS framework — hand-written CSS files per
  area (`styles.css`, `admin-workspace.css`, `student-dashboard.css`, `student-design-tokens.css`,
  `account-auth.css`).
- **Infra**: Docker Compose (three variants — local `compose.yaml`, `compose.shared-ingress.yaml` for
  staging behind a shared Caddy gateway, `compose.production.yaml` for the real Contabo VPS), Nginx
  (unprivileged image) serving the built SPA and reverse-proxying `/api/*` and the server-rendered
  public routes to the API container, PostgreSQL 16, MinIO-compatible object storage.
- **CI/CD**: GitHub Actions — `ci.yml` (unit tests + Docker image smoke test + a dedicated Postgres
  integration job), `browser-qa.yml` (Playwright-driven browser QA), `contabo-release.yml` (a full
  backup/restore "production recovery rehearsal" against disposable infrastructure).

## 3. Folder layout

```
ae-dashboard/
├── README.md, BUILD_PLAN.md            # product framing, WE-comparison, schema v1, rollout plan
├── docs/
│   ├── QA_REMEDIATION_2026-11-06.md     # regression log / manual acceptance checklist
│   ├── AUTOMATIC_CATALOGUE_FILTERS.md   # staged plan for search/filtering + bulk import (phases 1–6)
│   ├── LISTING_EDITOR_RULES.md          # repeater UI contract, gallery image layout rules
│   ├── PROPERTY_TEMPLATE_INTEGRATION.md # how the Clone-derived property template is wired in
│   └── STUDENT_DESIGN_SYSTEM.md         # student-portal design-system decisions log
├── .env.example                         # documented env vars, see §9
├── compose.yaml                         # local dev stack (db, minio, api, web)
├── compose.shared-ingress.yaml          # staging on a shared Caddy/VPS ingress network
├── compose.production.yaml              # Contabo production stack, no published ports
├── ops/
│   ├── CONTABO_SHARED_VPS.md            # shared-VPS staging runbook
│   └── contabo/                         # DEPLOY.md + prepare/preflight/deploy/backup/restore/smoke scripts
├── .github/workflows/
│   ├── ci.yml                           # pytest, alembic upgrade check, npm build, 2 Docker smoke jobs, PG job
│   ├── browser-qa.yml                   # Playwright QA against a real running stack
│   └── contabo-release.yml              # backup/encrypt/restore rehearsal on disposable infra
├── apps/api/                            # FastAPI app — see §5 for routes, §4 for models
│   ├── app.py                           # ~2900 lines: models, Pydantic schemas, every route, startup logic
│   ├── <~27 other .py modules>          # one concern each, imported into app.py — see module table below
│   ├── alembic/versions/                # 21 migration files, 0001…0020 (one duplicate "0005")
│   ├── cms_references/                  # captured/derived HTML+JS from the live Clone deployment — §8
│   ├── legal/*.html                     # static legal pages served by the API (ToU, privacy, house rules…)
│   ├── property_master.html             # self-contained capture-family HTML (original_runtime.py) — §8
│   ├── property_template.html           # external-asset "trusted built-in template" (property_runtime.py) — §8
│   ├── tests/                           # ~38 pytest files — see §12
│   └── requirements.lock.txt            # pinned deps used by CI and the Docker image
└── apps/web/
    ├── src/                             # React components — see §6
    ├── public/accom-template/           # CSS/JS assets for property_template.html — §8 (copied from Clone)
    ├── public/accom-live/               # a raw captured snapshot of the live Clone/Netlify page — §8
    ├── qa/*.mjs                         # Playwright browser-QA scripts run by browser-qa.yml — §10/§11
    ├── nginx.conf, Dockerfile, vite.config.ts, tsconfig.json, package.json
```

### Backend module map (one line each)

| Module | Purpose |
|---|---|
| `app.py` | FastAPI app, all SQLAlchemy models, all Pydantic schemas, all routes, auth, startup/bootstrap logic. |
| `property_facts.py` | `PropertyFacts`/`RoomFacts` Pydantic models — structured extra facts stored inside `content_overrides`/room JSON (bills breakdown, cashback amounts, locality, pets, guests, accessibility, cluster size…). |
| `demo_seed.py` | Opt-in local-only seed of one example "iQ Kingston" listing; never runs in production. |
| `bulk_import_store.py` | SQLAlchemy Core table defs for import receipts (`listing_import_batches`, `listing_import_identities`, `listing_inventory_updates`) — no ORM models, just `Table()` objects installed into `Base.metadata`. |
| `property_runtime.py` | Renders `property_template.html` (the "trusted" external-asset template) with live DB content via BeautifulSoup substitution. |
| `catalogue_readiness.py` | Staff-only read-only diagnostic: which search filters a given property can actually satisfy. |
| `catalogue_search.py` | Pure-Python reference search/filter engine (`SearchInput`, `project`, `search`) — the "oracle" that the SQL projection is tested against. |
| `listing_icons.py` | Server-side copy of the icon name → SVG path map and amenity-name → icon/category heuristics (mirrors `listing-icons.tsx`). |
| `native_layout.py` | Canonical ordered list of Listing-Page-2 section ids + which ones are required. |
| `bulk_workbook.py` | XLSX "onboarding" workbook: template generation, strict parsing, per-row validation — see §7. |
| `filter_registry.py` | Canonical, code-owned list of every search-filter control with its readiness status (`available`/`normalize`/`gap`). |
| `inventory_workbook.py` | XLSX "update existing inventory" workbook: export of current rooms + patch-only re-import — see §7. |
| `catalogue_vocabulary.py` | Deterministic alias tables (room type, amenity names, etc.) — explicit mappings only, no fuzzy matching. |
| `native_layout.py` | (see above) |
| `object_backup.py` | Streams the S3 bucket to/from a tar for the age-encrypted backup/restore scripts; no DB logic. |
| `catalogue_index.py` | Installs the three Postgres-only indexed catalogue tables and the SQL-projection search path (`search_sql`) used for scale. |
| `legal_reference.py` | Loads the static "source" legal HTML (Emlen's own, not Accom-approved) used as read-only reference text in the legal editor. |
| `page_content.py` | Stable field-mapping contract for the 13-section "original" master template (`SECTIONS`, `FIELD_BY_KEY`, `valid_styles`, `valid_overrides`). |
| `custom_canvas.py` | Validates the small set of safe authored canvas layers (text/image/button/shape) — no arbitrary HTML/CSS/script. |
| `pricing_binding.py` | Single function (`starting_rate`) that is the one source of truth for a property's advertised "from" price. |
| `original_runtime.py` | Renders every listing through the frozen 13-section `property_master.html` master design + `page_content.py` field contract. |
| `editor_preview.py` | Builds authenticated, non-persistent preview HTML of unsaved draft changes (never writes state, never enables real enquiry submission). |
| `project_inspector.py` | Safe, non-executing discovery of pages inside an uploaded template/project zip — never runs/evaluates code. |
| `template_sample.py` | Builds illustrative unpublished sample pages from the master/reference templates for first-run UX. |
| `latest_property_runtime.py` | Renders the newest captured property design (`cms_references/property-reference-20261129.html`) with live DB facts spliced in — staged rollout path (`/property-v2/<slug>`). |
| `location_binding.py` | Shared address-string formatting used by property detail, map link and archive card renderers. |
| `archive_runtime.py` | Database-backed public listing archive (`/listings`, `/listings/<city>`) rendered inside the captured `archive-latest.html` shell. |

### Frontend file map

| File | Purpose |
|---|---|
| `main.tsx` | Vite/React entry point, mounts `App`. |
| `App.tsx` | The entire admin SPA: routing by pathname, auth/session state, property/room editor, Category tabs, SEO panel, media upload, enquiries/cashback/staff/audit sections, public-page fetch for preview. |
| `AddPageWorkspace.tsx` | "Add Page" tab — choose native property layout vs. an approved HTML template to start a new page. |
| `BulkListingWorkspace.tsx` | The bulk-import UI: Excel workbook / Simple CSV / Update-inventory sub-modes — see §7. |
| `CustomCanvasPanel.tsx` | Drag/resize/style editor for the small set of safe custom canvas layers (text/image/button/shape). |
| `LegalWorkspace.tsx` | Editor for the Legal pages (sections, FAQs, publish) plus `PublicLegal` renderer. |
| `RepeatableField.tsx` | Generic ordered-collection editor (add/remove/move/collapse) reused for highlights, amenities, FAQs, policies, offers, reviews, landmarks, gallery. |
| `StudentDashboard.tsx` | The student-facing account area: overview, profile, tenancies, internships, cashback, saved properties. |
| `TenancyEditor.tsx` | Repeatable editor for a room's tenancy plans and their nested booking options. |
| `VisualLayerPanel.tsx` | Per-field visual-style editor (font/color/etc. overrides) with undo/redo and zoom, for the native layout. |
| `listing-icons.tsx` | Client-side icon picker + amenity-name → icon/category heuristics (mirrors `listing_icons.py`). |
| CSS files | `styles.css` (admin shell/global), `admin-workspace.css` (Category editor), `student-dashboard.css` + `student-design-tokens.css` (student portal), `account-auth.css` (login/signup dialog). |

Frontend talks to the API via **relative `/api/...` paths on the same origin** (Nginx proxies them to
the API container in every Compose variant) — there is no configurable base URL. Auth is a JWT bearer
token kept in `sessionStorage` (`accom_token`) and attached as `Authorization: Bearer <token>` by the
single `api<T>()` helper in `App.tsx`.

## 4. Data model

All tables are defined with SQLAlchemy's `DeclarativeBase` in `apps/api/app.py`, plus two sets of
plain `sa.Table()` definitions installed from `catalogue_index.py` and `bulk_import_store.py`.

### Core ORM tables (`apps/api/app.py`)

- **`users`** — id, name, email (unique), username (optional, unique), password_hash, role
  (`student`/`editor`/`admin`), active, email_verified, auth_version (bumped to invalidate sessions),
  created_at.
- **`student_profiles`** — student_id (PK/FK→users), phone, university, course, country.
- **`student_tenancies`** — id, student_id (FK), property_name, city, room_type, weekly_rent
  (Numeric 10,2), move_in, tenancy_end, address, description, status, created_at. (Student-reported
  tenancy, separate from the admin `rooms`/tenancy-plan data.)
- **`student_internships`** — id, student_id (FK), programme, status, created_at; unique on
  (student_id, programme).
- **`properties`** — id, name, slug (unique), city, country, address, postcode, university,
  description, `content_overrides` (JSON — holds `PropertyFacts` and shared-copy keys),
  `visual_styles` (JSON), `published_snapshot` (JSON — frozen copy of publishable fields + rooms),
  `published_version`, `custom_layers` (JSON list of canvas layers), `highlights`,
  `highlight_descriptions`, `amenities`, `policies`, `payment_policies`, `ambassadors`,
  `section_order`, `faq`, `landmarks`, `gallery`, `floorplans` (all JSON lists), `tour_url`, `offers`,
  `reviews`, `review_source_url`, `review_score` (Numeric 3,1), `review_count`, SEO fields
  (`seo_title`, `meta_description`, `noindex`/`nofollow`/`noarchive`/`noimageindex`/`nosnippet`,
  `canonical_override`), `static_sections` (JSON — locked sections), `published`, `archived`,
  `edit_version` (optimistic-lock counter), `is_demo`, `verified_at`, `updated_at`. Relationship:
  `rooms` (cascade delete).
- **`rooms`** — id, property_id (FK), name, room_type (`En suite`/`Shared`/`Studio`/`Apartment`),
  details, size_sqm (Numeric 8,2), kitchen, bathroom, price (Numeric 12,2), currency, price_period
  (`week`/`month`), available_from (Date), availability (`available`/`enquire`/`unavailable`),
  rate_checked_at (Date), source_url, image_url, image_alt, image_layout (`regular`/`large`),
  `tenancies` (JSON list of tenancy-plan objects, each with nested `booking_options`), edit_version,
  active.
- **`enquiries`** — id, property_id (FK), room_id (FK, nullable), student_id (FK, nullable),
  assigned_to_id (FK→users, nullable), name, email, phone, university, move_in_date, message, status,
  booking_reference, confirmed_at, consent_at, created_at.
- **`saved_properties`** — id, student_id (FK), property_id (FK); unique on the pair.
- **`cashbacks`** — id, enquiry_id (FK, unique — one per enquiry), amount (Numeric 12,2, nullable),
  currency, status (`under_review`/…), notes.
- **`email_verifications`** — id, user_id (FK), token_hash (unique), expires_at.
- **`rate_events`** — id, fingerprint, action, at — used for DB-backed rate limiting (login/signup/enquiry).
- **`enquiry_notes`** — id, enquiry_id (FK), actor_id (FK→users), message, created_at.
- **`media_assets`** — id, object_key (unique), filename, mime_type, alt, bytes, uploaded_by (FK), created_at.
- **`content_templates`** — id, name, source_html (uploaded/sanitized HTML), sections (JSON),
  fields (JSON — Static/Page-variable mapping), approved, updated_at.
- **`editorial_pages`** — id, page_module (default `category`), template_id (FK), title, slug
  (unique), values (JSON), seo_title, meta_description, noindex, published, archived, edit_version,
  published_html, published_version, published_noindex.
- **`cms_defaults`** — id, version, static_sections (JSON), shared_copy (JSON), section_order (JSON) — singleton-ish defaults row.
- **`shared_bindings`** — property_id (PK/FK), keys (JSON) — which content keys a property shares from `cms_defaults`.
- **`seo_redirects`** — id, source (unique), destination, status_code (default 301), active, version.
- **`audit_logs`** — id, actor_id (FK), event, reference, created_at.

### Installed via `catalogue_index.install(Base.metadata)` (Postgres-only indexed search projection, migration `0016`)

- **`catalogue_property_index`**, **`catalogue_candidate_index`**, **`catalogue_property_facet`** —
  derived/denormalized projection of published properties + their available room/tenancy
  "candidates" + facet counts, rebuilt transactionally on publish/archive/restore/delete. Exists
  purely to make `/api/listing-search` fast in Postgres; the pure-Python engine in
  `catalogue_search.py` remains the correctness oracle in tests.

### Installed via `bulk_import_store.install(Base.metadata)` (bulk-import receipts, migrations `0018`/`0019`)

- **`listing_import_batches`** — id (uuid), digest (sha256 of the uploaded file, unique — used for
  idempotency), provider_id, created_at, created_by, count, status (`created`/`rolled_back`), receipt (JSON).
- **`listing_import_identities`** — (provider_id, external_id) composite PK, property_id (FK,
  nullable on delete), batch_id (FK), identity_key (unique hash of name+city+country) — the stable
  mapping from a provider's own IDs to this database's property rows.
- **`listing_inventory_updates`** — id (uuid), digest (unique), provider_id, created_at, created_by,
  property_count, room_count, receipt (JSON) — receipts for the separate "update existing inventory" workbook flow.

### Structured JSON sub-shapes worth knowing (not their own tables)

- **Tenancy plan** (inside `Room.tenancies`): `weeks`, `start`, `end` (ISO dates), `weekly`,
  `monthly`, `academic_year`, `availability`, `illustrative` (bool), `booking_options: BookingOption[]`.
- **Booking option**: `instalments` (1–6), `guarantor`
  (`no_uk_required`/`international_accepted`/`uk_required`), `student_types[]`
  (undergraduate/postgraduate/mature/exchange), `sharing` (`female_only`/`male_only`/`mixed`),
  `group_booking` (bool).
- **Gallery image** (inside `Property.gallery`/`Room` image fields): `{url, alt, category, layout}`
  where `layout` is `regular` or `large` only.
- **Landmark**: `name`, `category`, `detail`/`distance`, `commute_mode` (walk/cycle/transit),
  `commute_minutes`, `commute_checked_at`, `commute_source_url`.
- **`PropertyFacts`** (Pydantic model in `property_facts.py`, serialized into
  `content_overrides['property.facts']`): currency, distance_unit, car_parking, outdoor/indoor games
  text, `additional_bills` (JSON list of `{name, amount}`), bill_wifi/electricity/heating/water/insurance,
  locality, pets/guests/non_students (Yes/No), `accom_cashback`/`property_cashback`/`group_discount`/
  `internship_amount`, offer ordering flags.
- **`RoomFacts`**: `cluster_size`, `max_occupancy`, `dual_occupancy` (Yes/No), `accessibility_features`
  (JSON list of exact labels).

## 5. API surface

All routes are defined directly on `app` in `apps/api/app.py` (no `APIRouter` split). Grouped below
by area; `staff` = `require_admin` (role `admin` or `editor`), `manager` = `require_manager` (role
`admin` only).

**Health / auth / session**
- `GET /api/health`, `GET /api/health/ready`
- `POST /api/auth/register`, `POST /api/auth/verify-email`, `POST /api/auth/login`,
  `POST /api/auth/change-password`, `GET /api/me`

**Public directory / listing search**
- `GET /api/properties`, `GET /api/properties/{slug}`
- `POST /api/listing-search`, `POST /api/listing-search/cards`, `GET /api/listing-catalogue`
- `GET /listings`, `GET /listings/{slug}` (HTML)
- `GET /archive-assets/archive.js`, `GET /archive-assets/property-v2.js`
- `GET /api/admin/cms/cities` (staff)

**Rendered property pages (HTML)**
- `GET /property/{slug}`, `GET /property-v2/{slug}`
- `GET /site/{slug}` (editorial pages)
- `GET /sitemap.xml`, `GET /robots.txt`

**Enquiries (public submission + student self-service)**
- `POST /api/enquiries`
- `GET/PATCH /api/me/profile`, `GET/POST /api/me/tenancies`, `GET/POST /api/me/internships`
- `GET /api/me/overview`
- `POST /api/me/saved/{property_id}`, `DELETE /api/me/saved/{property_id}`

**Admin — properties / rooms (staff unless noted)**
- `GET /api/admin/summary`, `GET /api/admin/properties`
- `POST /api/admin/properties/draft`, `POST /api/admin/properties/bulk-draft` (CSV),
  `POST /api/admin/properties`, `PATCH /api/admin/properties/{id}`, `DELETE /api/admin/properties/{id}`
- `POST /api/admin/properties/{id}/publish`, `.../archive`, `.../restore`
- `POST /api/admin/properties/{id}/rooms`, `PATCH /api/admin/rooms/{id}`
- `GET /api/admin/properties/{id}/preview`, `.../content-map`, `.../filter-readiness`
- `GET`/`POST /api/admin/properties/{id}/preview-draft`, `.../latest-preview`, `POST .../preview-link`

**Admin — bulk import / inventory update (staff, apply = manager) — see §7 for the full flow**
- `GET /api/admin/listing-imports/template`, `GET /api/admin/listing-imports`,
  `GET /api/admin/listing-imports/{batch_id}`, `POST /api/admin/listing-imports/{batch_id}/rollback` (manager)
- `POST /api/admin/listing-imports/workbook`
- `GET /api/admin/inventory-updates/providers`, `.../template`, `GET /api/admin/inventory-updates`,
  `GET /api/admin/inventory-updates/{batch_id}`, `POST /api/admin/inventory-updates/workbook` (apply = manager)

**Admin — CMS defaults / shared content / templates**
- `GET/PATCH /api/admin/cms/defaults`, `GET/PATCH /api/admin/cms/shared-usage[/{id}]`
- `GET /api/admin/cms/reference-layouts[/{kind}]`, `GET /api/template-assets/listing2/{index}`
- `GET /api/admin/templates`, `POST /api/admin/projects/inspect`,
  `POST /api/admin/templates/import-project`, `POST /api/admin/templates`, `PATCH /api/admin/templates/{id}`,
  `POST /api/admin/templates/{id}/fork`, `POST /api/admin/templates/{id}/sections`,
  `GET /api/admin/templates/{id}/preview`

**Admin — editorial pages**
- `GET /api/admin/pages`, `POST /api/admin/pages`, `PATCH /api/admin/pages/{id}`,
  `POST /api/admin/pages/{id}/publish`, `.../archive`, `.../restore`, `DELETE /api/admin/pages/{id}`,
  `GET /api/admin/pages/{id}/preview`

**Admin — enquiries / staff / cashback / audit**
- `GET /api/admin/enquiries`, `PATCH /api/admin/enquiries/{id}`
- `GET/POST /api/admin/enquiries/{id}/notes`
- `GET /api/admin/staff`, `POST /api/admin/staff`, `PATCH /api/admin/staff/{id}` (manager)
- `GET /api/admin/audit` (manager)
- `GET/POST/PATCH /api/admin/cashback[/{id}]`
- `GET /api/admin/student-tenancies`, `GET /api/admin/student-internships`, `PATCH /api/admin/student-internships/{id}`

**Admin — SEO**
- `GET/POST /api/admin/seo/redirects`, `PATCH/DELETE /api/admin/seo/redirects/{id}`, `GET /api/admin/seo/status`

**Admin — legal pages**
- `GET /api/admin/legal`, `PUT /api/admin/legal/{slug}`, `POST /api/admin/legal/{slug}/publish`, `GET /api/legal`

**Admin — media**
- `POST /api/admin/media`, `GET /api/admin/media`, `PATCH /api/admin/media/{id}`,
  `GET /api/admin/media/{id}/usage`, `GET /api/media/{id}`

## 6. Frontend screens (recap, see §3 for file-by-file detail)

- **Admin shell** (`App.tsx`): sign-in, then the single **Category** module with **All Pages / Add
  Page / Upload Template** tabs; the property editor (repeaters for highlights/amenities/gallery/
  FAQs/policies/landmarks/offers/reviews, room + tenancy editor, SEO panel, visual-style/custom-canvas
  panels); expandable Enquiries, Staff, Audit, Cashback sections.
- **Add Page** (`AddPageWorkspace.tsx`): start from the native property layout or an approved HTML
  template.
- **Upload Template** flow lives inside `App.tsx` + the `/api/admin/templates*` endpoints: upload one
  HTML file, detect sections, map Static/Page-variable fields, approve, preview.
- **Bulk create** (`BulkListingWorkspace.tsx`): three sub-modes, Excel workbook / Simple CSV / Update
  inventory — detailed in §7.
- **Legal** (`LegalWorkspace.tsx`): edit the fixed set of legal pages against Emlen's reference text.
- **Student portal** (`StudentDashboard.tsx`): overview, profile, "my tenancies"/"my internships"
  self-reporting, saved properties, cashback ledger (dash for unknown/untracked amounts by design).

## 7. Existing bulk import feature — current state

Source: `apps/api/bulk_workbook.py`, `apps/api/inventory_workbook.py`,
`apps/api/bulk_import_store.py`, `apps/web/src/BulkListingWorkspace.tsx`,
`apps/api/tests/test_bulk_workbook.py`, `apps/api/tests/test_inventory_workbook.py`.

There are **three** distinct import paths behind one "Bulk create listings" UI
(`BulkListingWorkspace.tsx` mode switch: `xlsx` / `csv` / `inventory`):

1. **Excel workbook onboarding** (`POST /api/admin/listing-imports/workbook`) — the primary, richer path.
2. **Simple CSV** (`POST /api/admin/properties/bulk-draft`) — a minimal legacy fallback, properties only.
3. **Update existing inventory** (`POST /api/admin/inventory-updates/workbook`) — patches rooms/tenancies
   on properties already imported by path 1, keyed by a stable provider identity.

### File format
- **XLSX only** for the two workbook paths, parsed with **openpyxl** (`load_workbook(..., read_only=True, data_only=False, keep_links=False)`), never pandas. Generated with `openpyxl.Workbook()`.
- **CSV only** for the simple path, parsed with the stdlib `csv.DictReader`.

### Column mapping vs. fixed headers
**Fixed headers, no user-driven column mapping.** `bulk_workbook.SCHEMAS` defines an exact tuple of
column names per sheet (`Provider`, `Properties`, `Rooms`, `Tenancies`, `Booking options`,
`Amenities`, `Gallery`, `Landmarks`, `Policies`); `read()` rejects a workbook unless
`tuple(c.value for c in header) != columns` fails, i.e. **the header row must match the template byte-for-byte, in order**. The CSV path is slightly more flexible: it accepts a subset/different order of a
fixed allowed column set (`{'name','city','country','address','postcode','university','description',
'slug','seo_title','meta_description'}`) but still only maps by exact lower-cased header name — there
is no UI step to map an arbitrary uploaded column to a target field.

### Per-row validation and preview
**Yes, for both workbook paths.** `bulk_workbook.prepare()` and `inventory_workbook.parse()` walk every
row, catch `ValueError`/`TypeError`/`KeyError`/`pydantic.ValidationError` per row, and collect up to
**200** `{sheet, row, message}` error objects rather than raising on the first bad row. The frontend
(`WorkbookImport`/`InventoryUpdate` in `BulkListingWorkspace.tsx`) calls the same endpoint with
`preview=true` first, renders an error table (`sheet`/`row`/`issue`) if there are errors, and only
enables "Create drafts" / "Apply updates" once a clean preview exists. The simple CSV path validates
synchronously too, but **stops at the first invalid row** (`invalid()` raises `HTTPException`
immediately) — there is no per-row error table for CSV, just a single error message.

### Partial import vs. all-or-nothing
**All-or-nothing for every path.** In `listing_import_workbook()`: `if preview or errors: return
response` — if *any* row has an error, nothing is written, even on a non-preview call. This is
asserted directly in `test_invalid_workbook_never_creates_partial_batch`. Same pattern in
`inventory_update_workbook()` (`if preview or errors or not prepared: return result`) and in the CSV
path (`invalid()` raises before any `Property` row is constructed). **There is no way to import only
the valid subset of rows while skipping invalid ones** — the whole batch must be clean first.

### Template download
**Yes**, for the two workbook paths, generated on demand (not a static file):
- `GET /api/admin/listing-imports/template` → `bulk_workbook.template()` → a 9-sheet XLSX
  (`Instructions` + the eight data sheets) with bold frozen header row and an `Instructions` sheet of
  plain-English rules. No example data row is included in this template — it ships headers only.
- `GET /api/admin/inventory-updates/template?provider_id=...` → `inventory_workbook.template()` → a
  workbook **pre-filled with the provider's actual current rows** (not placeholder example data) in
  `Rooms` and the read-only `Current inventory` reference sheet, plus an `Instructions` sheet.
- The simple CSV path's "template" is just a client-side in-memory header string
  (`apps/web/src/BulkListingWorkspace.tsx` constant `header`), downloaded as a blob — not served by the API.

### Target data model (the real one — see §4 for full field list)
The XLSX workbook's `SCHEMAS` dict is the authoritative column-to-field mapping today:
`Provider` → provider defaults (country/currency/price_period); `Properties` → `Property` columns
(name, city, country, address, postcode, university, description, slug) plus `PropertyFacts` extras
(locality, bills, pets, guests); `Rooms` → `Room` columns (name, room_type, price, currency,
price_period, availability, rate_checked_at, available_from, size_sqm, source_url, bathroom, kitchen)
plus `RoomFacts` extras (cluster_size, max_occupancy, dual_occupancy, accessibility_features);
`Tenancies` → tenancy-plan JSON shape; `Booking options` → booking-option JSON shape; `Amenities` →
`Property.amenities`; `Gallery` → `Property.gallery` image objects; `Landmarks` →
`Property.landmarks`; `Policies` → `Property.policies`/`payment_policies` (split by a `kind` column:
`rules`/`payments`). Imported properties are always created as **unpublished drafts**
(`published=False, is_demo=False, noindex=True`) — publication is a separate, later, manual step.

### Limits, idempotency, rollback (already implemented, worth preserving)
- Workbook size ≤ 8 MB on disk, ≤ 64 MB expanded, ≤ 1,000 properties, ≤ 30,000 data rows per workbook
  (`bulk_workbook.LIMIT`/`MAX_ROWS`/`MAX_BYTES`); macros, encrypted zip entries, external links and
  formula/error cells are rejected outright (`test_formula_rejected_before_creation`).
  IDs must match `^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$`.
  Per-property caps: ≤100 rooms, ≤12 tenancies/room, ≤20 booking options/tenancy, ≤100 entries per
  repeater section.
- **Idempotent by content hash**: the whole upload is hashed (`sha256`, plus the chosen `copy_layout_id`
  for the listing import) and stored as `digest` on the batch row; re-uploading the identical file
  returns the existing receipt (`duplicate: true`) instead of creating a second batch.
  Applying requires passing back the exact `validation_digest` from the preview call (HTTP 409 otherwise)
  — this stops a stale preview being blindly committed.
- **Duplicate-import protection**: new properties are rejected if their `(provider_id, external_id)`
  was already imported, or their `(name, city, country)` triple already exists, or their computed slug
  collides with an existing one.
- **Rollback** (`POST /api/admin/listing-imports/{batch_id}/rollback`, manager-only): deletes every
  property from an import batch, but refuses (HTTP 409) if any of them has since been published,
  archived, or edited (`edit_version` changed) — "untouched drafts only."
- **Inventory-update path** additionally enforces optimistic concurrency (property/room
  `edit_version` must match what was in the exported workbook) and immediate-effect withdrawal
  semantics (marking a room `unavailable`/`enquire` takes effect on `search` immediately even though
  new rates/tenancy replacements still require the normal publish step).

### Tests that currently exercise this (see §12 for the full checklist)
`test_bulk_workbook.py`: atomic+idempotent+duplicate-rejected import happy path including publishing
and searching the imported room; invalid workbook never creates a partial batch; 1,000-property scale
parse; untouched-batch rollback; formula cells rejected pre-creation.
`test_inventory_workbook.py`: preview→apply→publish flow with price-change diffing and duplicate
re-apply; immediate withdrawal + atomic version-conflict handling; wrong-provider room-reference
rejection; 1,000-property scale parse.

### Gap vs. a full upload→map→validate→preview→partial-import→template-with-example→tests spec
| Spec requirement | Status |
|---|---|
| Upload `.xlsx` | ✅ via openpyxl, two separate workbook flows |
| Upload `.csv` | ✅ but only the minimal "Simple CSV" properties-only fallback, no rooms/tenancies/amenities |
| User-driven column mapping | ❌ **missing** — headers must match the template exactly; no mapping UI/step exists for either format |
| Validate every row | ✅ for both workbook paths (up to 200 collected errors); ❌ CSV path stops at first error |
| Preview with per-row errors | ✅ for both workbook paths (sheet/row/message table in the UI); ❌ CSV path shows one error at a time |
| Import only the valid rows (partial import) | ❌ **missing** — explicitly all-or-nothing on every path, by design (and tested as such) |
| Downloadable template with an example row | ⚠️ partial — the onboarding template ships headers + instructions only, **no filled example row**; the inventory-update template is pre-filled with the *real* current data (not a synthetic example), which only makes sense once a provider already has data |
| Tests for parsing and validation | ✅ solid coverage for both workbook paths (happy path, invalid-row rejection, scale, idempotency, rollback, concurrency); no dedicated parser/validation unit tests for the Simple CSV path beyond the one admin-route test implied by `test_bulk_workbook.py`'s sibling file (CSV itself has no dedicated test file found) |

**Summary**: the existing importer is a mature, well-tested, deliberately **fixed-schema,
all-or-nothing** system, not a flexible mapper. The two biggest gaps against a "spreadsheet-tool"
style spec are (1) no column-mapping step — the admin must conform to the exact template headers, and
(2) no partial-import mode — a single bad row blocks the entire batch (this is called out as
intentional in both the code's error paths and the test names, so changing it is a product decision,
not a bug fix).

## 7.1 Importer extension — column mapping, opt-in partial import, CSV parity, template example

Added additively on top of §7; every behavior documented in §7 as the pre-existing default still
holds unless called out below. Source: the same files as §7, plus the new
`apps/api/tests/test_bulk_import_extensions.py`.

- **Column mapping (XLSX onboarding path only).** `bulk_workbook.detect_mapping(data)` reads an
  uploaded workbook's headers and proposes a header→field mapping per sheet without ever raising on
  a mismatch (`WorkbookError` is now reserved for a genuinely unsafe/unreadable file or an unknown
  sheet name). Matching is **exact or explicit-alias only** — the same deterministic,
  no-fuzzy-string-distance philosophy `catalogue_vocabulary.py` already uses for room types and
  amenities — never a Levenshtein/similarity guess. `POST
  /api/admin/listing-imports/detect-mapping` (staff, read-only, writes nothing) exposes this. The
  caller (or the UI) can edit the proposal and resubmit it as a `mapping` JSON form field on `POST
  /api/admin/listing-imports/workbook`; `bulk_workbook.read()`/`prepare()` now take an optional
  `mapping` argument — one sheet's mapping is a `{uploaded_header: canonical_field_or_null}` dict, and
  a header mapped to `null` is simply not imported. When no `mapping` is supplied, or a sheet's own
  header already matches the template exactly, behavior is byte-for-byte identical to the original
  exact-header path (this is deliberately the "identity mapping," not a special case). The upload's
  idempotency digest now also hashes the confirmed mapping, so the same file mapped two different ways
  is never treated as a duplicate of itself.
- **Partial import (opt-in, both XLSX onboarding and the Simple CSV path).** A new `allow_partial`
  flag (form field on the workbook route, JSON field `BulkListingInput.allow_partial` on the CSV
  route) defaults to `false`. The **default behavior is unchanged**: any row-level error still blocks
  the entire batch, exactly as `test_invalid_workbook_never_creates_partial_batch` asserts. When a
  caller explicitly sets `allow_partial=true` on a non-preview call, only properties with **no**
  associated error are committed; properties that collide on provider ID, name/city/country or slug
  are still reported in `errors` and skipped (each returned row carries a `skipped: true`/absent flag
  so a receipt or UI can show exactly what was left out and why). Row-level failures that happen
  *inside* `bulk_workbook.prepare()` (a bad Room/Tenancy/Booking-option/Amenity/etc. row) were already
  excluded from the parsed result before this change — partial import's new behavior is specifically
  about the property-level identity/duplicate checks that only run in the API route against live DB
  state. Rollback (`POST /api/admin/listing-imports/{batch_id}/rollback`) now only ever acts on receipt
  rows that actually have an `id` (were actually created), so rolling back a partial batch only removes
  what was created.
- **CSV path now collects every row's error**, matching the XLSX paths' "validate every row, collect
  up to 200 errors" behavior instead of raising `HTTPException` on the first bad row. This is a
  **status-code-visible change**: a commit attempt with invalid rows and no `allow_partial` now returns
  HTTP 200 with `created: false` and a populated `errors` list (`{sheet: 'Properties', row, message}`),
  the same shape as the XLSX paths, instead of a bare HTTP 422. One existing test
  (`test_bulk_listing_creation_is_atomic_and_isolated` in `test_listing_scaling.py`) asserted the old
  422-on-first-error behavior and was updated accordingly — see DECISIONS.md.
- **Onboarding template now ships one worked example row** (`bulk_workbook._example_rows()`) —
  property_id `example-1` / provider_id `example-provider` — cross-linked through every sheet
  (Properties → Rooms → Tenancies → Booking options, plus one Amenities/Gallery/Landmarks/Policies
  row), using `example.com` URLs and copy that says "fictional" in both the cell text and the
  Instructions sheet. It round-trips cleanly through `prepare()` with zero errors, so it is a genuine
  working example, not just illustrative text. The inventory-update template (prefilled with real
  current data) is untouched. Any code that builds its own onboarding-workbook fixture from
  `template()` must strip this row first (see the `workbook()` helper in `test_bulk_workbook.py`).

## 8. Coupling with the sister `Clone` repository

The Clone repo (`dev-ahmed01/Clone`, local path `/home/user/clone`) contains
`accom-design-prototype/`, a static HTML/CSS/JS site that is the actual deployed public marketing
site (built/deployed separately, e.g. to Netlify and to `skillsalazar.com`). This dashboard embeds
**several different, independently-sourced copies/derivatives** of that site's markup, at different
points in time and with different fidelity. This is a real, multi-path coupling that must be tracked
if Clone's file layout changes.

### 8.1 `apps/web/public/accom-template/` — the "trusted built-in template" (byte-identical CSS, forked JS)
Used by `property_runtime.py` to render `/property/<slug>`, per `docs/PROPERTY_TEMPLATE_INTEGRATION.md`.
Compared directly against `clone/accom-design-prototype/public/`:

| Dashboard file | Clone file | Relationship (verified by diff) |
|---|---|---|
| `site.css` | `public/site.css` | **Byte-identical.** `diff` produces zero output. |
| `rail-refinement.css` | `public/rail-refinement.css` | **Byte-identical.** `diff` produces zero output. |
| `app.js` | `public/app.js` | **Near-literal fork** — same function names/structure, same DOM selectors/CSS classes/ids; a 34-line diff adds null-safety for an empty gallery and swaps a few demo-wording strings ("demo" → "estimated"/"verify rates"). |
| `data.js` | `public/data.js` | **Rewritten adapter, same public contract.** Clone's version exports hardcoded demo constants (`property`, `media`, `rooms`, `policies`, `faqs`, …); the dashboard's version exports the *same named bindings* but computes them from a live JSON snapshot (`document.getElementById('accom-property-data')`) fed by the FastAPI route. This is intentional — `app.js` is reused unmodified against either data source because the module's exported shape (names, types) is kept identical. |
| `bridge.js`, `original-master.js`, `original-nav.js`, `original-integration.js`, `integration.css` | *(no same-named Clone file)* | Dashboard-only glue: `bridge.js` hydrates the template's DOM with live property fields and wires the real `/api/enquiries` submission; it explicitly comments "Safe bridge from the approved property design to Accom API. Uploaded third-party HTML remains isolated and cannot execute this script." |

Conclusion: **the CSS is a literal, currently in-sync copy of two specific Clone files; the JS is a
deliberate fork that depends on Clone's `app.js` keeping the same DOM structure (class names, element
ids) and the same `data.js` export names.** If Clone renames/restructures `site.css`,
`rail-refinement.css`, `app.js` or `data.js`'s exports, this template silently goes out of sync — there
is no automated check tying them together (see `apps/web/qa/capture-live-source.mjs`, which only
captures a full-page HTML snapshot for comparison, not these specific asset files).

### 8.2 `apps/web/public/accom-live/` — a raw frozen capture of the live deployed page
`index.html` (1,234 lines) + `source-manifest.json` record a **same-origin static capture** of
`https://admirable-kitsune-933239.netlify.app` (the live Netlify build of the Clone prototype),
captured 2026-11-07, with a recorded sha256 of the captured HTML. The capture script is
`apps/web/qa/capture-live-source.mjs` ("Capture only public same-origin static files from the owner's
approved Netlify deployment. Keep the source graph and binary assets intact so the dashboard can
render the same page."). This is **not** a copy of a Clone repo source file — it is a snapshot of
Clone's *built/deployed output*, which can differ from the current repo HEAD of
`accom-design-prototype`. It exists for QA/visual-parity comparison, not for runtime serving.

### 8.3 `apps/api/cms_references/` — captured/derived HTML+JS used at runtime, not literal repo copies
`archive-latest.html`, `property-latest.html`, `property-reference-20261129.html` (the date in the
filename implies a point-in-time manual re-capture), `archive.js`, `property-v2.js`. These are read
directly off disk at request time by `archive_runtime.py` (`render_archive`/`render_cards`) and
`latest_property_runtime.py` (`render_latest`), which parse them with BeautifulSoup and splice live
database content into specific elements/strings — i.e. **the dashboard treats this captured markup as
a live template, not a one-time reference.**

Verified by diffing against the closest-named Clone candidates (`listing-archive.html`,
`property-listing.html`, `listing-page-2.html`): **none of the `cms_references/*.html` files are
byte-identical to any current Clone repo file.** However, a class-name overlap check shows
**161 of 207 (≈78%) CSS classnames** in `property-latest.html` also appear in Clone's
`property-listing.html` — strong structural/design-language overlap, but not a literal copy of that
specific repo file. This is consistent with these being **captures of the live rendered site** (same
provenance as `accom-live/`), at a different point in time and/or from a different URL/build than
whatever is currently checked into `accom-design-prototype/public/`, rather than direct copies of
Clone's repository HTML files. `GET /archive-assets/archive.js` and `GET /archive-assets/property-v2.js`
(in `app.py`) serve `cms_references/archive.js` and `cms_references/property-v2.js` directly as
static responses.

### 8.4 `apps/api/property_master.html` and `property_template.html` — two unrelated template families
- `property_master.html` (1,092 lines, inline `<style>`, used by `original_runtime.py`): **100% of its
  CSS classnames (146/146) also appear in `apps/web/public/accom-live/index.html`** — i.e. it belongs
  to the *same capture family* as §8.2 (the raw Netlify capture), not the same family as
  `property_template.html`. `original_runtime.py`'s own docstring confirms this: "The master is a copy
  of the deployed Accom page, with its original CSS and [markup]."
- `property_template.html` (383 lines, external `site.css`/`rail-refinement.css`/`app.js`, used by
  `property_runtime.py`): belongs to the §8.1 family — only 4 of its 63 element `id`s overlap with
  `property_master.html`'s 38 ids, confirming these are **two independently-sourced template
  families**, not variants of the same capture. `docs/PROPERTY_TEMPLATE_INTEGRATION.md` states this one
  specifically was "imported from `dev-ahmed01/Clone/accom-design-prototype` as a trusted, built-in
  template" (its assets are the §8.1 ones).

### 8.5 The reverse direction: Clone embeds a link back to this dashboard
Clone's `accom-design-prototype/public/dashboard-link.js` + `dashboard-config.js` open a login/signup
dialog that points at `window.AE_DASHBOARD_ORIGIN = 'https://dashboard.skillsalazar.com'`. This
dashboard's own `apps/web/nginx.conf` has a route specifically for this: `location = /account-dialog`
sets `Content-Security-Policy: frame-ancestors https://skillsalazar.com` — i.e. **this dashboard
explicitly allows only `skillsalazar.com` (Clone's production host) to iframe its login dialog.**
`apps/web/qa/login-e2e.mjs` is commented "Exercise the exact Skill Salazar login bridge copied from
the public repository" and is the test that exercises this path. This is the one coupling point that
is a genuine **runtime cross-origin integration** (not a build-time copy) — if Clone's production
hostname ever changes, this CSP header must change with it, and if `dashboard-link.js`'s expected
dialog markup/CSS (`account-dialog.css`) changes shape, the dashboard side must follow.

### Net assessment
There are at least **four independently-maintained copies/derivatives** of Clone's property-detail
markup living in this repo (`accom-template/*`, `accom-live/index.html`, `cms_references/property-*`,
`property_master.html`), each captured or forked at a different time, with no single source of truth
and no automated sync or version-pinning between them and the Clone repo. The tightest, most fragile
coupling is **§8.1** (CSS files that are currently byte-identical and JS whose exported contract
`app.js` depends on) and **§8.5** (the live CSP/iframe handshake with Clone's production hostname) —
both would silently break on a Clone restructure with no CI signal in *this* repo, since nothing here
pins a Clone commit SHA or re-diffs against it in CI.

## 9. Environment variables (`.env.example`)

**Core secrets (required everywhere)**: `POSTGRES_PASSWORD`, `JWT_SECRET` (≥32 chars),
`ADMIN_EMAIL`, `ADMIN_USERNAME` (optional), `ADMIN_PASSWORD` (≥12 chars).
**Network/CORS**: `WEB_PORT` (default 8081), `CORS_ORIGIN`.
**Student email verification (SMTP)**: `PUBLIC_SITE_URL`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`,
`SMTP_PASSWORD`, `SMTP_FROM`, `SUPPORT_EMAIL` — registration is disabled without these.
**Object storage**: `MINIO_ROOT_USER`, `MINIO_ROOT_PASSWORD` (mapped to `S3_ACCESS_KEY`/`S3_SECRET_KEY`
in Compose).
**Local-demo-only (never valid outside development)**: `APP_ENVIRONMENT`, `LOCAL_DEMO_MODE`,
`DEMO_ADMIN_USERNAME`, `DEMO_ADMIN_PASSWORD` — `_validate_hosted_settings()` in `app.py` hard-fails
startup in `staging`/`production` if demo mode, placeholder secrets, non-HTTPS origins, or a missing
S3/DB config are detected.
**Local seed data**: `SEED_ACCOM_DEMO` (0/1) — only acts in `development`.

## 10. Build / test / dev commands

**Backend** (`apps/api`): `pip install -r requirements.lock.txt`; `python -m pytest -q` (all tests,
SQLite in-memory via fixtures in `tests/test_flow.py`); `DATABASE_URL=sqlite:///./x.db python -m
alembic upgrade head` to check migrations apply cleanly; `python -m pytest -q tests/test_catalogue_index.py`
against a real Postgres 16 service for the indexed-search scale test.
**Frontend** (`apps/web`): `npm install`/`npm ci`; `npm run dev` (Vite dev server); `npm run build`
(`tsc -b && vite build` — typecheck is part of the build, there is no separate `tsc --noEmit` script);
`npm run preview`.
**Browser QA** (`apps/web/qa/*.mjs`, run with plain `node`, Playwright installed ad hoc in CI):
`login-e2e.mjs` (public login bridge + real staff login/session/logout),
`editor-browser.mjs` (Category editor desktop+mobile), `archive-search-browser.mjs` (indexed archive
search desktop+mobile), `capture-live-source.mjs` (one-off capture tool for §8.2, not part of the
normal CI run).
**Docker**: `docker compose up -d db minio`, `docker compose run --rm api alembic upgrade head`
(migrations are an explicit release step, never run on API container startup), then `docker compose
up -d --build`.

## 11. CI/CD pipeline

**`ci.yml`** (push to `main`/`feature/**`, and PRs) — four parallel jobs: (1) **api** — installs
pinned deps, runs `pip-audit`, runs the full pytest suite, verifies a fresh SQLite gets migrated
cleanly by Alembic; (2) **web** — `npm ci`, `npm audit --omit=dev`, `tsc -b && vite build`, then a
script-driven check that `compose.shared-ingress.yaml` resolves to exactly the four expected services
with no published ports and demo mode forced off, plus a Node test of the live property-template data
adapter; (3) **docker-api** — builds the real API Docker image, smoke-imports its Python modules, boots
it and polls `/api/health` before tearing it down; (4) **catalogue-postgres** — spins up a real
Postgres 16 service container, runs Alembic against it, then runs the Postgres-specific
`test_catalogue_index.py` scale test.

**`browser-qa.yml`** (PRs touching `apps/web/**`/`apps/api/**`, or manual dispatch) — boots a real
disposable stack (SQLite + local MinIO + uvicorn + Vite dev server, all with throwaway secrets) and
runs the three Playwright `.mjs` scripts from `apps/web/qa/` against it end-to-end, uploading
screenshots/logs as artifacts on any outcome.

**`contabo-release.yml`** ("Contabo production recovery rehearsal" — PRs touching deploy-relevant
paths, pushes to `main`, or manual dispatch) — the most elaborate workflow: generates disposable
production secrets via `ops/contabo/prepare-production.sh`, builds the real production Compose images,
brings up Postgres/MinIO/API/Web with `compose.production.yaml`, deliberately creates a colliding
`api`-aliased container on the shared ingress network to prove the dashboard still resolves its own
private `ae-prod-api` alias correctly, verifies the Nginx container runs as non-root with all Linux
capabilities dropped, writes a synthetic object to the bucket, then runs the real `ops/contabo/backup.sh`
(age-encrypted paired SQL+S3 backup) and `ops/contabo/restore-drill.sh` into a **brand-new, isolated**
Compose project to prove the backup is actually restorable. This is explicitly documented (README.md,
workflow name) as a rehearsal against synthetic/disposable infrastructure, **not** an off-host
disaster-recovery acceptance test or a real-VPS validation.

**Production deploy process** (`ops/contabo/DEPLOY.md`, manual — no workflow currently automates the
real VPS deploy): clone/checkout a CI-green `main` commit on the VPS → generate production secrets
once with `prepare-production.sh` (refuses to overwrite an existing `.env.production`) →
`preflight.sh` (non-destructive topology/config gate) → add the app to the existing shared
`emlen-vps-ingress` Caddy gateway (reverse-proxying to the private `ae-prod-web:8080` alias only,
never the generic `api` alias since other apps share that ingress network) → run Alembic as an
explicit one-off release step → bring up the stack with zero host-published ports. Backups
(`backup.sh`) take an encrypted SQL dump **and** the S3 bucket together (they must be restored as a
pair); `restore-drill.sh` only ever restores into a new, isolated project, never overwrites the live
one. `smoke.sh` runs a live-HTTPS health check post-deploy.

## 12. Feature checklist (regression list)

Mined from the test suite and frontend components — treat every line as "must still work."

**Auth / sessions**
- [x] Email/username + password login; identifier can be either (`test_username_login.py`).
- [x] JWT bearer sessions with an `auth_version` counter that invalidates all sessions on password change/deactivation.
- [x] Registration with required consent, rate-limited via DB-backed `rate_events` records.
- [x] Email verification token flow; `DEV_AUTO_VERIFY_EMAIL` dev/test-only bypass, never allowed in production.
- [x] Local demo admin account, auto-created only when `APP_ENVIRONMENT=development` AND `LOCAL_DEMO_MODE=1` AND a localhost CORS origin; auto-disabled otherwise.
- [x] Production admin username bootstrap and uniqueness checks (`test_production_admin_username_setup.py`).
- [x] Staff-only (`editor`/`admin`) vs. manager-only (`admin`) route gating throughout `/api/admin/*`.

**Property / room editor**
- [x] Create a property as a native layout draft, or bulk-draft via CSV/XLSX.
- [x] `edit_version` optimistic-lock checks on property and room PATCH (HTTP 409 on stale save) — verified across two concurrent admin sessions.
- [x] Publish requires a complete description/address/gallery and at least one active room.
- [x] Publishing is blocked while `is_demo=True` or any room has an `illustrative` tenancy plan.
- [x] Published content is served from an immutable `published_snapshot`, independent of later unpublished draft edits.
- [x] Operational room withdrawal (`availability` flips to `enquire`/`unavailable`) takes effect on the public site immediately, even with unpublished draft changes pending.
- [x] Archive / restore a property; archived properties excluded from search and public listing.
- [x] Delete a property, guarded against existing enquiries/saved-property links (`_delete_unlinked_property`).
- [x] Repeatable groups (highlights, amenities, photos, floor plans, FAQs, policies, offers, reviews, landmarks) support add/remove/reorder, even starting from one item, and survive reload (`test_listing_scaling.py`, `LISTING_EDITOR_RULES.md` checkpoints).
- [x] Gallery image object model `{url, alt, category, layout}`; `layout` restricted to `regular`/`large`; legacy images without a layout default sensibly (first = large hero, rest regular).
- [x] Media upload to MinIO/S3 with real file-type verification, max-size enforcement, EXIF-stripped JPEG re-encode, alt text and per-item layout control (`test_listing_popup_icons.py` and media routes).
- [x] Rooms are separate records with a dedicated "Add room" action (not folded into page JSON).
- [x] Tenancy plans and nested booking options editable per room (`TenancyEditor.tsx`), capped at 12 tenancies/room and 20 booking options/tenancy.
- [x] Custom canvas layers (text/image/button/shape) are validated and cannot embed arbitrary HTML/CSS/script (`test_custom_canvas.py`).
- [x] Per-field visual-style overrides with undo/redo (`test_visual_styles.py`).
- [x] SEO fields (title, meta description, noindex/nofollow/noarchive/noimageindex/nosnippet, canonical override) editable and rendered server-side at `/property/{slug}` with Open Graph, JSON-LD, canonical, robots (`test_seo_management.py`, `test_inline_seo_editor.py`).
- [x] Sitemap (`/sitemap.xml`) and `robots.txt` reflect published/noindex state.
- [x] SEO redirects CRUD (`/api/admin/seo/redirects`) with status codes and active/inactive toggling.
- [x] Shared/default CMS content (`cms_defaults`, `shared_bindings`) lets properties opt into shared copy per key.
- [x] Staff-only filter-readiness diagnostic per property (`/api/admin/properties/{id}/filter-readiness`) — never changes data.

**Template import / editorial pages**
- [x] Upload one UTF-8 HTML file; detect `<section>` blocks and fields; map Static vs. Page-variable; unsafe scripts/forms/embeds stripped (`test_template_sections.py`, `project_inspector.py`).
- [x] Approve a template, fork it, preview it in isolation.
- [x] Import a whole "project" zip of pages safely (no code execution) (`test_project_inspector.py`).
- [x] Create/publish/archive/restore/delete editorial pages from an approved template, served at `/site/{slug}` (`test_editorial_publication.py`, `test_editorial_modules.py`).
- [x] Illustrative first-run sample pages generated from the master/reference templates, clearly marked unverified (`test_template_sample_prefill.py`, `test_listing2_reference_reset.py`).

**Search / catalogue**
- [x] Combined room-type + tenancy + amenity + bills + pets + occupancy + accessibility + size + duration + move-in filters, matched on a single consistent room/tenancy candidate (not mixed across rooms) (`test_catalogue_search.py`).
- [x] Booking-option filters: instalments, guarantor, student type, sharing, group booking, all evaluated on the same tenancy/option (`test_booking_filters.py`).
- [x] Locality and commute (mode/minutes/evidence-URL/checked-date, ≤180 days old) filters.
- [x] House-rules guests tri-state filter.
- [x] Currency/period never inferred — a budget filter never matches a mismatched currency; a stale (>30 day) rate is excluded.
- [x] Distinct-property counting even with multiple matching candidates per property; correct pagination and facet counts.
- [x] SQL-projection search (Postgres, `catalogue_index.search_sql`) produces results identical to the pure-Python reference engine (`catalogue_search.search`) on every test case.
- [x] Unknown/unsupported filter keys rejected (HTTP 422), not silently ignored.
- [x] Database-backed public archive (`/listings`, `/listings/{city}`) and paginated card API preserve the approved HTML shell/classes.

**Bulk import (see §7 and §7.1 for full detail)**
- [x] XLSX onboarding workbook: exact-header validation, per-row error collection, atomic+idempotent create, rollback of untouched drafts, formula/macro rejection, 1,000-property scale.
- [x] XLSX inventory-update workbook: provider-scoped export, blank-means-unchanged patch semantics, `CLEAR` sentinel, `tenancy_action` keep/replace/clear, immediate-withdrawal + atomic optimistic-concurrency guards, 1,000-property scale.
- [x] Simple CSV bulk-draft: up to 100 rows, duplicate name/city/country and slug-collision detection, auto-slug-suffixing, now with full per-row error collection (§7.1).
- [x] Import history and JSON receipt download for both workbook paths.
- [x] (§7.1) Column-mapping detection/confirmation for the onboarding XLSX path (exact/alias matching, no fuzzy guessing).
- [x] (§7.1) Opt-in `allow_partial` import of only the valid rows, on both the onboarding XLSX and Simple CSV paths, with the strict all-or-nothing default unchanged.
- [x] (§7.1) Onboarding template ships a cross-linked, fictional worked example row per sheet.

**Enquiries / staff / cashback**
- [x] Guest enquiries can later be linked to a student account after email verification; duplicates suppressed.
- [x] Enquiry assignment/unassignment to staff, booking reference, notes, status transitions.
- [x] Cashback record creation/status update, tied 1:1 to an enquiry.
- [x] Staff account creation/update/deactivation (manager-only); audit log entries recorded for key mutations.

**Legal pages**
- [x] Fixed set of legal pages (house rules, payment policy, privacy policy, terms of use, equal-opportunity statement, internet-access ToS, meeting policy) editable against Emlen's own static reference HTML, with publish step (`test_legal_module.py`).

**Student portal**
- [x] Profile view/edit; self-reported tenancies and internship applications (with a unique constraint per student+programme).
- [x] Saved-properties add/remove.
- [x] Overview combining enquiries + cashback status.
- [x] Nine original student sections preserved with unchanged routes/endpoints per `docs/STUDENT_DESIGN_SYSTEM.md`; earnings show `0` for a known-empty cashback category and a dash for untracked/unknown amounts (never a fabricated figure).

**Cross-cutting / ops**
- [x] Alembic baseline migration upgrades an existing schema without dropping data; a clean install also works from empty.
- [x] Backup/restore rehearsal (paired encrypted SQL + S3 object archive) restorable into a fresh, isolated Compose project.
- [x] Production config fails closed: placeholder secrets, demo mode, non-HTTPS origins, or missing S3/DB config all abort startup in `staging`/`production`.
- [x] Non-root Nginx container with all Linux capabilities dropped; shared-ingress network alias collisions handled correctly (`ae-prod-api`/`ae-prod-web`, never the generic `api` alias).

## 13. Known debt / open questions

- **No single source of truth for the Clone-derived markup** (§8): four separately-captured/forked
  copies of the property page exist in this repo with no automated sync, no pinned Clone commit SHA,
  and no CI check that re-diffs against the live Clone/Netlify source. A Clone restructure (renamed
  CSS classes, renamed `data.js` exports, moved `site.css`) would silently break `property_runtime.py`
  and/or `archive_runtime.py`/`latest_property_runtime.py` with no signal in this repo's CI.
- **Bulk import's column mapping and partial-import are opt-in additions, not the default** — see
  §7.1. The exact-header, all-or-nothing path from §7 is still what happens unless a caller explicitly
  confirms a mapping and/or sets `allow_partial=true`. Column mapping only covers the XLSX onboarding
  path, not the inventory-update workbook (deliberately out of scope — see DECISIONS.md).
- ~~Simple CSV bulk-draft path lacks per-row preview-with-errors~~ — fixed in §7.1: it now collects
  every row's errors (up to 200) like the XLSX paths, and has its own test file
  (`test_bulk_import_extensions.py`), though it's still properties-only (no rooms/tenancies/amenities,
  unchanged from §7).
- **Duplicate migration number**: `0005_cms_defaults.py` and `0005_editor_seo.py` both exist — Alembic
  resolves this via its revision-graph dependency chain, not the filename number, but it's a readability
  trap for anyone assuming filenames are strictly ordered.
- **`app.py` is a single ~2,900-line file** holding every model, schema and route — there is no
  `APIRouter` decomposition, which makes "enumerate the API surface" (§5) a `grep` exercise rather than
  a package-structure one.
- **No automated production deploy workflow** — `contabo-release.yml` rehearses backup/restore against
  disposable infra, but the actual VPS cutover in `ops/contabo/DEPLOY.md` is a manual, documented
  procedure, not something CI/CD executes.
- **SMTP, HTTPS, MFA/SSO for admin, and a licensing/content review are explicitly still required**
  before any real student/customer data per README.md and `docs/QA_REMEDIATION_2026-11-06.md` — this
  repo is pre-launch by its own documentation's admission.
- **Cashback/analytics intentionally incomplete**: only booking-linked cashback has a real backend
  value; other categories (signup, group discount, rebooking, internship stipend) are documented as
  showing an "unknown" dash rather than a computed figure — this is a product decision, not a bug, but
  easy to mistake for one.

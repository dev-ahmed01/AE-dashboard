"""Additive importer capabilities layered on the existing bulk-import pipeline:
column mapping, opt-in partial import, CSV full-row-error-collection, and the
onboarding template's worked example row. See ARCHITECTURE.md §7 and
DECISIONS.md for the design notes behind these tests.
"""
import io, json
from datetime import date
from openpyxl import load_workbook
from test_flow import client, sign_in
from test_bulk_workbook import workbook as base_workbook, upload
import bulk_workbook as bw
from app import PropertyInput, RoomInput, TenancyInput, BookingOption, slugify

XLSX_TYPE = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'


def duplicate_pair_workbook():
    """Two properties sharing the same name/city/country — the second collides
    with the first during the admin route's identity checks, which is exactly
    the case partial-import is meant to let through (the first) while
    reporting (the second)."""
    w = load_workbook(io.BytesIO(bw.template()))
    for name in w.sheetnames:
        if name == 'Instructions':
            continue
        ws = w[name]
        while ws.max_row > 1:
            ws.delete_rows(2)
    w['Provider'].append(['provider-dup', 'United Kingdom', 'GBP', 'week'])
    for pid in ('p-0', 'p-1'):
        w['Properties'].append([pid, 'Duplicate Residence', 'Leeds', None, '1 Example Street', 'LS1',
                                 'Leeds University', 'A furnished student residence with dedicated study space.',
                                 'Town Centre', 'All included', 'No', 'Yes'])
        w['Rooms'].append([pid, 'r-1', 'Classic studio', 'Studio', 250, None, None, 'available',
                            date.today().isoformat(), None, 20, 'https://example.com/rates', 'Private', 'Private',
                            4, 1, 'No', 'Wheelchair accessible'])
    out = io.BytesIO()
    w.save(out)
    return out.getvalue()


def rename_properties_headers(raw):
    """Same data as the exact-header fixture, but with a few Properties columns
    renamed to plausible alternate spellings a real provider might use."""
    w = load_workbook(io.BytesIO(raw))
    renames = {'property_id': 'ID', 'name': 'Property Name', 'city': 'City', 'postcode': 'Postal Code'}
    ws = w['Properties']
    for cell in ws[1]:
        if cell.value in renames:
            cell.value = renames[cell.value]
    out = io.BytesIO()
    w.save(out)
    return out.getvalue()


# --- Column mapping ---------------------------------------------------------

def test_detect_mapping_reports_exact_for_unmodified_template():
    assert bw.detect_mapping(base_workbook())['exact'] is True


def test_detect_mapping_proposes_exact_and_alias_matches_for_renamed_headers():
    raw = rename_properties_headers(base_workbook())
    result = bw.detect_mapping(raw)
    assert result['exact'] is False
    props = result['mapping']['Properties']
    assert props['ID'] == 'property_id'
    assert props['Property Name'] == 'name'
    assert props['City'] == 'city'
    assert props['Postal Code'] == 'postcode'
    assert props['description'] == 'description'  # untouched headers still map to themselves
    # A sheet whose header matches the template exactly still reports an identity mapping.
    assert result['mapping']['Provider'] == {
        'provider_id': 'provider_id', 'default_country': 'default_country',
        'default_currency': 'default_currency', 'default_price_period': 'default_price_period'}


def test_detect_mapping_endpoint_is_read_only_and_never_fails_on_header_mismatch(client):
    a = sign_in(client)
    raw = rename_properties_headers(base_workbook())
    resp = client.post('/api/admin/listing-imports/detect-mapping', headers=a,
                        files={'file': ('import.xlsx', raw, XLSX_TYPE)})
    assert resp.status_code == 200, resp.text
    assert resp.json()['exact'] is False
    assert client.get('/api/admin/properties', headers=a).json() == []  # read-only


def test_confirmed_mapping_imports_a_workbook_with_renamed_headers(client):
    a = sign_in(client)
    raw = rename_properties_headers(base_workbook())
    proposal = client.post('/api/admin/listing-imports/detect-mapping', headers=a,
                            files={'file': ('import.xlsx', raw, XLSX_TYPE)}).json()
    mapping_json = json.dumps(proposal['mapping'])
    preview = client.post('/api/admin/listing-imports/workbook', headers=a,
                           files={'file': ('import.xlsx', raw, XLSX_TYPE)},
                           data={'preview': 'true', 'mapping': mapping_json})
    assert preview.status_code == 200, preview.text
    data = preview.json()
    assert data['count'] == 1 and not data['errors'], data
    commit = client.post('/api/admin/listing-imports/workbook', headers=a,
                          files={'file': ('import.xlsx', raw, XLSX_TYPE)},
                          data={'preview': 'false', 'mapping': mapping_json, 'validation_digest': data['validation_digest']})
    assert commit.status_code == 200 and commit.json()['created'], commit.text
    assert len(client.get('/api/admin/properties', headers=a).json()) == 1


def test_mapping_cannot_assign_two_source_columns_to_the_same_field():
    raw = rename_properties_headers(base_workbook())
    w = load_workbook(io.BytesIO(raw))
    w['Properties']['N1'] = 'Also city'  # a second column that also maps to 'city'
    out = io.BytesIO()
    w.save(out)
    mapping = bw.detect_mapping(out.getvalue())['mapping']
    mapping['Properties']['Also city'] = 'city'
    try:
        bw.prepare(out.getvalue(), PropertyInput, RoomInput, TenancyInput, BookingOption, slugify, mapping=mapping)
        assert False, 'expected a WorkbookError'
    except bw.WorkbookError as e:
        assert 'more than one' in str(e)


# --- Partial import opt-in (XLSX) -------------------------------------------

def test_default_workbook_import_stays_all_or_nothing_with_a_valid_row_present(client):
    a = sign_in(client)
    raw = duplicate_pair_workbook()
    preview = upload(client, a, raw).json()
    assert preview['count'] == 1 and preview['errors'], preview  # duplicate name+city, and the resulting duplicate slug
    skipped = [r for r in preview['rows'] if r['skipped']]
    assert len(skipped) == 1 and skipped[0]['external_id'] == 'p-1'
    commit = upload(client, a, raw, False, preview['validation_digest']).json()
    assert not commit['created']
    assert client.get('/api/admin/properties', headers=a).json() == []


def test_allow_partial_commits_only_the_valid_property(client):
    a = sign_in(client)
    raw = duplicate_pair_workbook()
    preview = upload(client, a, raw).json()
    partial = client.post('/api/admin/listing-imports/workbook', headers=a,
                           files={'file': ('import.xlsx', raw, XLSX_TYPE)},
                           data={'preview': 'false', 'validation_digest': preview['validation_digest'], 'allow_partial': 'true'})
    assert partial.status_code == 200, partial.text
    result = partial.json()
    assert result['created'] and result['count'] == 1
    created = [r for r in result['rows'] if not r['skipped']]
    skipped = [r for r in result['rows'] if r['skipped']]
    assert len(created) == 1 and created[0].get('id')
    assert len(skipped) == 1 and 'id' not in skipped[0]
    props = client.get('/api/admin/properties', headers=a).json()
    assert len(props) == 1 and props[0]['name'] == 'Duplicate Residence'
    rollback = client.post('/api/admin/listing-imports/' + result['batch_id'] + '/rollback', headers=a)
    assert rollback.status_code == 200, rollback.text
    assert client.get('/api/admin/properties', headers=a).json() == []


def property_with_bad_room_workbook():
    """Two properties with distinct identities; p-1's only room has an
    unrecognised room_type. prepare() rejects that one room row but (before
    the invalid_pids fix) left p-1 itself looking "fully valid" for
    partial-import purposes, so it would be committed anyway, silently
    missing its room."""
    w = load_workbook(io.BytesIO(bw.template()))
    for name in w.sheetnames:
        if name == 'Instructions':
            continue
        ws = w[name]
        while ws.max_row > 1:
            ws.delete_rows(2)
    w['Provider'].append(['provider-room', 'United Kingdom', 'GBP', 'week'])
    for pid, city, room_type in (('p-0', 'Leeds', 'Studio'), ('p-1', 'Bristol', 'Not A Real Room Type')):
        w['Properties'].append([pid, f'Residence {pid}', city, None, '1 Example Street', 'LS1',
                                 'Leeds University', 'A furnished student residence with dedicated study space.',
                                 'Town Centre', 'All included', 'No', 'Yes'])
        w['Rooms'].append([pid, 'r-1', 'Classic studio', room_type, 250, None, None, 'available',
                            date.today().isoformat(), None, 20, 'https://example.com/rates', 'Private', 'Private',
                            4, 1, 'No', 'Wheelchair accessible'])
    out = io.BytesIO()
    w.save(out)
    return out.getvalue()


def test_allow_partial_excludes_a_property_whose_child_row_failed_validation(client):
    a = sign_in(client)
    raw = property_with_bad_room_workbook()
    preview = upload(client, a, raw).json()
    assert any(e['sheet'] == 'Rooms' for e in preview['errors']), preview
    skipped = [r for r in preview['rows'] if r['skipped']]
    assert len(skipped) == 1 and skipped[0]['external_id'] == 'p-1'
    assert preview['count'] == 1  # only p-0 counts as valid, never p-1 missing its room
    partial = client.post('/api/admin/listing-imports/workbook', headers=a,
                           files={'file': ('import.xlsx', raw, XLSX_TYPE)},
                           data={'preview': 'false', 'validation_digest': preview['validation_digest'], 'allow_partial': 'true'})
    assert partial.status_code == 200, partial.text
    result = partial.json()
    assert result['created'] and result['count'] == 1
    created = [r for r in result['rows'] if not r['skipped']]
    assert len(created) == 1 and created[0]['external_id'] == 'p-0'
    props = client.get('/api/admin/properties', headers=a).json()
    assert len(props) == 1 and props[0]['name'] == 'Residence p-0' and len(props[0]['rooms']) == 1
    rollback = client.post('/api/admin/listing-imports/' + result['batch_id'] + '/rollback', headers=a)
    assert rollback.status_code == 200, rollback.text
    assert client.get('/api/admin/properties', headers=a).json() == []


# --- CSV: collect every row's errors, plus the same partial-import opt-in ---

def test_csv_bulk_draft_collects_every_row_error_not_just_the_first(client):
    a = sign_in(client)
    csv_text = 'name,city\nGood One,Leeds\nBad Row,\nAlso Bad,X\nGood Two,Bristol'
    resp = client.post('/api/admin/properties/bulk-draft', headers=a, json={'csv_text': csv_text})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data['count'] == 2
    assert [e['row'] for e in data['errors']] == [3, 4]


def test_csv_bulk_draft_default_stays_all_or_nothing(client):
    a = sign_in(client)
    csv_text = 'name,city\nGood One,Leeds\nBad Row,\nGood Two,Bristol'
    commit = client.post('/api/admin/properties/bulk-draft', headers=a, json={'csv_text': csv_text, 'preview': False})
    assert commit.status_code == 200, commit.text
    assert not commit.json()['created']
    assert client.get('/api/admin/properties', headers=a).json() == []


def test_csv_bulk_draft_allow_partial_commits_only_valid_rows(client):
    a = sign_in(client)
    csv_text = 'name,city\nGood One,Leeds\nBad Row,\nGood Two,Bristol'
    commit = client.post('/api/admin/properties/bulk-draft', headers=a,
                          json={'csv_text': csv_text, 'preview': False, 'allow_partial': True})
    assert commit.status_code == 200, commit.text
    result = commit.json()
    assert result['created'] and result['count'] == 2
    assert {r['name'] for r in result['rows']} == {'Good One', 'Good Two'}
    assert len(result['errors']) == 1


def test_csv_bulk_draft_a_rejected_rows_identity_does_not_block_a_later_corrected_row(client):
    """A row that fails slug validation after the duplicate check must not
    reserve its name+city — otherwise a later, corrected row for the same
    property is wrongly rejected as a duplicate of a row that was never
    imported."""
    a = sign_in(client)
    csv_text = 'name,city,slug\nValid Residence,Leeds,---\nValid Residence,Leeds,valid-residence'
    commit = client.post('/api/admin/properties/bulk-draft', headers=a,
                          json={'csv_text': csv_text, 'preview': False, 'allow_partial': True})
    assert commit.status_code == 200, commit.text
    result = commit.json()
    assert result['created'] and result['count'] == 1, result
    assert result['rows'][0]['slug'] == 'valid-residence'
    assert len(result['errors']) == 1 and result['errors'][0]['message'] == 'Invalid URL slug'


# --- Template worked example row --------------------------------------------

def test_onboarding_template_ships_a_worked_example_row(client):
    a = sign_in(client)
    resp = client.get('/api/admin/listing-imports/template', headers=a)
    assert resp.status_code == 200
    w = load_workbook(io.BytesIO(resp.content))
    assert w['Properties'].max_row == 2  # header row + one example row
    assert w['Properties']['A2'].value == 'example-1'
    assert any('example' in str(c[0].value).lower() for c in w['Instructions'].iter_rows(max_col=1))
    provider, properties, errors, invalid_pids = bw.prepare(resp.content, PropertyInput, RoomInput, TenancyInput, BookingOption, slugify)
    assert not errors, errors
    assert not invalid_pids
    assert provider == 'example-provider' and 'example-1' in properties

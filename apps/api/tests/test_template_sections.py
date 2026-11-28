from types import SimpleNamespace
from bs4 import BeautifulSoup
from fastapi import HTTPException
import pytest
from app import _extract_template, _edit_template_structure, _template_revision

def template():
    source,sections,fields=_extract_template('<main><section><h2>First</h2><p>One</p></section><section><h2>Second</h2><p>Two</p></section></main>')
    return SimpleNamespace(source_html=source,sections=sections,fields=fields,approved=False)

def test_reorder_keeps_field_keys_and_html_order():
    t=template()
    ids=[s['id'] for s in t.sections]
    html,sections,fields=_edit_template_structure(t,'reorder',ordered_ids=ids[::-1])
    assert [s['id'] for s in sections]==ids[::-1]
    assert [n.get_text(strip=True) for n in BeautifulSoup(html,'html.parser').select('section h2')]==['Second','First']
    assert {f['key'] for f in fields}=={f['key'] for f in t.fields}

def test_duplicate_import_and_delete_keep_unique_markers():
    t=template()
    html,sections,fields=_edit_template_structure(t,'duplicate',t.sections[0]['id'])
    assert len(sections)==3
    assert len({f['key'] for f in fields})==len(fields)
    assert all(f['mode']=='static' for f in fields if f['section_id']==sections[1]['id'])
    v=SimpleNamespace(source_html=html,sections=sections,fields=fields,approved=False)
    assert _template_revision(t)!=_template_revision(v)
    html2,sections2,fields2=_edit_template_structure(v,'import',t.sections[1]['id'],source=t)
    assert len(sections2)==4
    assert len({f['key'] for f in fields2})==len(fields2)
    v2=SimpleNamespace(source_html=html2,sections=sections2,fields=fields2,approved=False)
    html3,sections3,fields3=_edit_template_structure(v2,'delete',sections2[-1]['id'])
    assert len(sections3)==3
    assert all(f['section_id']!=sections2[-1]['id'] for f in fields3)

def test_invalid_order_and_nested_sections_are_rejected():
    t=template()
    with pytest.raises(HTTPException):_edit_template_structure(t,'reorder',ordered_ids=[t.sections[0]['id']])
    html,sections,fields=_extract_template('<main><section><h2>Outer</h2><section><h2>Inner</h2></section></section></main>')
    nested=SimpleNamespace(source_html=html,sections=sections,fields=fields,approved=False)
    with pytest.raises(HTTPException):_edit_template_structure(nested,'delete',sections[1]['id'])

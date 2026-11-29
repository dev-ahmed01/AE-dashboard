from bs4 import BeautifulSoup
from test_flow import client,sign_in,draft
import app as api

def test_authorized_southall_reference_draft_is_private_and_idempotent(client,monkeypatch):
    auth=sign_in(client)
    keep=draft(client,auth,name='Existing listing untouched',slug='keep-me')
    monkeypatch.setattr(api,'APP_ENVIRONMENT','production')
    monkeypatch.setattr(api,'PUBLIC_SITE_URL','https://dashboard.skillsalazar.com')
    api._create_southall_reference_draft()
    api._create_southall_reference_draft()
    rows=client.get('/api/admin/properties',headers=auth).json()
    matches=[p for p in rows if p['slug']=='southall-and-soul-reference-draft']
    assert len(matches)==1
    p=matches[0]
    assert p['name']=='Southall And Soul, London'
    assert p['noindex'] and p['nofollow'] and p['is_demo'] and not p['published']
    assert len(p['rooms'])==5 and len(p['gallery'])==5
    assert all(len(r['tenancies'])==2 for r in p['rooms'])
    assert len(p['amenities'])==24
    assert any(row['id']==keep['id'] for row in rows)
    response=client.get(f"/api/admin/properties/{p['id']}/latest-preview",headers=auth)
    assert response.status_code==200,response.text[:300]
    soup=BeautifulSoup(response.text,'html.parser')
    assert soup.select_one('h1').get_text(strip=True)==p['name']
    assert len(soup.select('#weGalGrid img'))==5
    assert len(soup.select('#roomList [data-room-id]'))==5
    assert 'Uxbridge' in soup.select_one('.property-address').get_text()
    assert '£243' in soup.get_text()
    assert 'iQ Kingston' not in soup.get_text()
    assert client.get('/property-v2/'+p['slug']).status_code==404
    assert client.post(f"/api/admin/properties/{p['id']}/publish",headers=auth).status_code==422
    with api.SessionLocal() as db:
        assert db.scalar(api.select(api.Audit.reference).where(api.Audit.event==api._SOUTHALL_REFERENCE_EVENT)).startswith('created unpublished reference draft id=')

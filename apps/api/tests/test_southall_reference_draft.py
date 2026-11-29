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

def test_southall_existing_draft_brand_cleanup_and_standalone_export(client,monkeypatch):
    import json
    auth=sign_in(client)
    monkeypatch.setattr(api,'APP_ENVIRONMENT','production')
    monkeypatch.setattr(api,'PUBLIC_SITE_URL','https://dashboard.skillsalazar.com')
    api._create_southall_reference_draft()
    with api.SessionLocal() as db:
        p=db.scalar(api.select(api.Property).where(api.Property.slug=='southall-and-soul-reference-draft'))
        ident=p.id
        p.offers=[{'title':'Reference voucher offer – unverified','description':'The Amber screenshot advertises a £500 voucher for a six-month stay. This is not an Accom offer and must not be published without approval.','icon':'tag','more':False}]
        p.review_score=4.3
        p.review_count=3
        p.review_source_url='https://amberstudent.com/example'
        p.rooms[0].details='Private room (Amber classification).'
        p.rooms[0].source_url='https://amberstudent.com/example'
        db.commit()
    api._clean_southall_reference_copy()
    api._clean_southall_reference_copy()
    rows=client.get('/api/admin/properties',headers=auth).json()
    p=next(x for x in rows if x['id']==ident)
    assert 'amber' not in json.dumps(p).lower()
    assert p['review_score'] is None and not p['review_source_url']
    assert p['offers'][0]['title']=='Check current offers'
    assert '£500' not in p['offers'][0]['description']
    assert len(p['rooms'])==5
    response=client.post(f'/api/admin/properties/{ident}/latest-preview?standalone=true',json={},headers=auth)
    assert response.status_code==200,response.text[:300]
    soup=BeautifulSoup(response.text,'html.parser')
    assert not soup.select('script[src="/archive-assets/property-v2.js"]')
    assert any('function openDialog' in (x.string or '') for x in soup.select('script'))
    assert 'amberstudent.com' not in response.text.lower()
    assert 'The Amber screenshot' not in response.text
    assert soup.select_one('#aeV2Enquiry button[type=submit]').has_attr('disabled')
    assert soup.select_one('meta[name=robots]')['content']=='noindex,nofollow'

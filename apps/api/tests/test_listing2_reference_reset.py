from test_flow import client, sign_in
from bs4 import BeautifulSoup
import app as api
from sqlalchemy.orm import Session

def test_current_source_reference_and_retired_templates(client,monkeypatch):
    auth=sign_in(client)
    metadata=client.get('/api/admin/cms/reference-layouts',headers=auth).json()
    reference=next(x for x in metadata if x['id']=='property')
    assert reference['source_sha']=='7f0e9f5e6841806325487f4a814de5d13e36dae6'
    page=client.get('/api/admin/cms/reference-layouts/property',headers=auth)
    assert page.status_code==200
    soup=BeautifulSoup(page.text,'html.parser')
    assert len(soup.select('#weGalGrid .we-tile img'))==5
    assert len(soup.select('#roomList .room-card'))==5
    assert soup.select_one('#offers .ae-ticket-list')
    assert soup.select_one('#rules .policy-list')
    assert soup.select_one('.rail-save-toggle')
    assert 'Book here and meet us there!' in soup.get_text()
    assert not soup.select('script,iframe')
    t=client.post('/api/admin/templates',headers=auth,data={'name':'Legacy'},files={'file':('old.html',b'<html><body><section><h1>Old</h1><p>Test content.</p></section></body></html>','text/html')}).json()
    assert client.patch('/api/admin/templates/'+str(t['id']),headers=auth,json={'fields':t['fields'],'approved':True}).status_code==200
    with Session(api.engine) as db:
        row=db.get(api.ContentTemplate,t['id'])
        from datetime import datetime,timezone
        row.updated_at=datetime(2026,11,28,tzinfo=timezone.utc)
        db.commit()
    monkeypatch.setattr(api,'TEMPLATE_RESET_AT',datetime(2026,11,29,13,19,24,tzinfo=timezone.utc))
    assert next(x for x in client.get('/api/admin/templates',headers=auth).json() if x['id']==t['id'])['retired']
    result=client.post('/api/admin/pages',headers=auth,json={'template_id':t['id'],'title':'New page','page_module':'category'})
    assert result.status_code==422

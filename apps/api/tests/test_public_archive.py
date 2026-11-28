from test_flow import client, sign_in, draft, published
from bs4 import BeautifulSoup

def test_archive_uses_published_database_records_and_city_routes(client):
    auth=sign_in(client)
    p,_=published(client,auth)
    draft(client,auth,name='Secret draft',city='London')
    page=client.get('/listings')
    assert page.status_code==200,page.text[:300]
    soup=BeautifulSoup(page.text,'html.parser')
    cards=soup.select('#cards .property')
    assert len(cards)==1 and cards[0]['data-name']==p['name']
    assert cards[0].select_one('.property-top h3 a')['href']=='/property/'+p['slug']
    assert 'Quebec House' not in page.text and 'Secret draft' not in page.text
    assert not soup.select('.ae-ticket-slot')
    assert soup.select_one('script[src="/archive-assets/archive.js"]')
    assert 'iQ Kingston' in client.get('/listings/kingston-upon-thames').text
    assert client.get('/listings/london').status_code==404
    groups=client.get('/api/admin/cms/cities',headers=auth).json()
    assert any(c['city']=='London' and c['drafts']==1 for c in groups)
    assert client.get('/api/admin/cms/cities').status_code==401
    assert client.get('/archive-assets/archive.js').status_code==200
    assert '/listings/kingston-upon-thames' in client.get('/sitemap.xml').text
    assert client.post(f"/api/admin/properties/{p['id']}/archive",headers=auth).status_code==200
    assert not BeautifulSoup(client.get('/listings').text,'html.parser').select('#cards .property')

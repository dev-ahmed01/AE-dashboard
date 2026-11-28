from test_flow import client,sign_in,draft,published
from bs4 import BeautifulSoup

def test_latest_property_is_real_data_and_staged(client):
    auth=sign_in(client)
    p,r=published(client,auth)
    page=client.get('/property-v2/'+p['slug'])
    assert page.status_code==200,page.text[:250]
    soup=BeautifulSoup(page.text,'html.parser')
    assert soup.select_one('h1').get_text()==p['name']
    assert len(soup.select('#roomList [data-room-id]'))==1
    assert soup.select_one('#roomList [data-room-id]')['data-room-id']==str(r['id'])
    assert soup.select_one('#weGalGrid img')['src']==p['gallery'][0]['url']
    assert soup.select_one('meta[name=robots]')['content']=='noindex,follow'
    assert len(soup.select('iframe'))==1
    assert soup.select_one('iframe')['src'].startswith('https://maps.google.com/maps?q=')
    assert not soup.select('#ambassadors')
    assert 'Quebec House' not in soup.get_text()
    assert '£100 cashback' not in soup.get_text()
    assert soup.select_one('#aeV2Form')
    draft_page=draft(client,auth,name='Unpublished residence')
    assert client.get('/property-v2/'+draft_page['slug']).status_code==404
    assert client.get(f"/api/admin/properties/{draft_page['id']}/latest-preview").status_code==401
    preview=client.get(f"/api/admin/properties/{draft_page['id']}/latest-preview",headers=auth)
    assert preview.status_code==200
    assert 'Staff preview' in preview.text
    draft_html=BeautifulSoup(preview.text,'html.parser')
    assert draft_html.select_one('meta[name=robots]')['content']=='noindex,nofollow'
    assert draft_html.select_one('#aeV2Form button[type=submit]').has_attr('disabled')
    assert not draft_html.select('iframe')
    unsaved=client.post(f"/api/admin/properties/{draft_page['id']}/latest-preview",headers=auth,json={'name':'Unsaved preview title','description':'Preview content only, not saved to the database.'})
    assert unsaved.status_code==200,unsaved.text[:300]
    assert BeautifulSoup(unsaved.text,'html.parser').select_one('h1').get_text()=='Unsaved preview title'
    stored=client.get('/api/admin/properties',headers=auth).json()
    assert next(x for x in stored if x['id']==draft_page['id'])['name']=='Unpublished residence'
    assert client.get('/archive-assets/property-v2.js').status_code==200


def test_shared_location_updates_all_listing_surfaces(client):
    from urllib.parse import urlparse,parse_qs
    auth=sign_in(client)
    p,r=published(client,auth)
    current=client.patch('/api/admin/properties/'+str(p['id']),headers=auth,json={**p,'address':'10 Example Road, Birmingham','city':'Birmingham','postcode':'B11 1AA','country':'United Kingdom','landmarks':[{'name':'Example Station','detail':'5 minute walk'},{'name':'Example Campus','detail':'10 minute walk'}]})
    assert current.status_code==200,current.text
    assert client.post('/api/admin/properties/'+str(p['id'])+'/publish',headers=auth).status_code==200
    page=client.get('/property-v2/'+p['slug'])
    assert page.status_code==200,page.text[:300]
    soup=BeautifulSoup(page.text,'html.parser')
    address='10 Example Road, Birmingham, B11 1AA, United Kingdom'
    assert soup.select_one('.property-address').get_text(strip=True)==address
    assert soup.select_one('.ae-location-address div > span').get_text(strip=True)==address
    assert parse_qs(urlparse(soup.select_one('.ae-location-open')['href']).query)['query']==[address]
    assert parse_qs(urlparse(soup.select_one('.ae-location-frame iframe')['src']).query)['q']==[address]
    for landmark in ['Example Station','Example Campus']:
        assert landmark in soup.select_one('.ae-location-landmark-list').get_text()
        assert landmark in soup.select_one('.rail-nearby-list').get_text()
        assert landmark in soup.select_one('#aeV2Landmarks').get_text()
    assert parse_qs(urlparse(soup.select_one('.ae-location-landmark-list a')['href']).query)['origin']==[address]
    archive=BeautifulSoup(client.get('/listings').text,'html.parser')
    assert address in archive.select_one('.property .address').get_text()
    preview=client.post('/api/admin/properties/'+str(p['id'])+'/latest-preview',headers=auth,json={'address':'20 Unsaved Road','city':'London','postcode':'SW1 1AA'})
    assert preview.status_code==200,preview.text[:300]
    draft_soup=BeautifulSoup(preview.text,'html.parser')
    assert '20 Unsaved Road' in draft_soup.select_one('.property-address').get_text()
    assert '20 Unsaved Road' in draft_soup.select_one('.ae-location-address').get_text()
    assert not draft_soup.select('iframe')
    assert '10 Example Road' in client.get('/property-v2/'+p['slug']).text

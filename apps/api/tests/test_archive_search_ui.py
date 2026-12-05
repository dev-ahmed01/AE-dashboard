from test_flow import client, sign_in, draft, room, getprop
from bs4 import BeautifulSoup
from datetime import date
import json

def test_indexed_archive_controls_cards_and_readiness(client):
    a=sign_in(client)
    p=draft(client,a,amenities=['Gym','Custom amenity'],university='Kingston University',
        content_overrides={'property.facts':json.dumps({'bills':'All included'})})
    r=room(client,a,p,price=250,room_type='Studio')
    path=f"/api/admin/properties/{p['id']}"
    assert client.get(path+'/filter-readiness').status_code==401
    readiness=client.get(path+'/filter-readiness',headers=a).json()
    assert readiness['publication']=='draft'
    assert readiness['unmapped_amenities']==['Custom amenity']
    assert next(f for f in readiness['filters'] if f['key']=='payment')['status']=='needs_structured_field'
    assert client.post('/api/listing-search/cards',json={}).json()['total']==0
    assert client.post(path+'/publish',headers=a).status_code==200
    page=client.get('/listings')
    assert page.status_code==200,page.text[:300]
    assert "connect-src 'self'" in page.headers['Content-Security-Policy']
    soup=BeautifulSoup(page.text,'html.parser')
    for id in ['searchUniversity','searchBudget','searchMonth','searchFilters','searchAmenities','searchPagination']:
        assert soup.select_one('#'+id),id
    assert soup.select_one('#cards')['data-total']=='1'
    assert soup.select_one('#searchAmenities option[value="gym"]')
    assert soup.select_one('#searchUniversity option[value="Kingston University"]')
    result=client.post('/api/listing-search/cards',json={'room_type':'Studio','budget':300,'amenities':['Gym']}).json()
    assert result['total']==1
    cards=BeautifulSoup(result['cards_html'],'html.parser')
    assert len(cards.select('.property'))==1
    assert cards.select_one('.rate strong').get_text()=='£250'
    assert cards.select_one('.property-top h3 a')['href']=='/property/'+p['slug']
    assert client.post('/api/listing-search/cards',json={'budget':200}).json()['cards_html']==''
    assert client.post('/api/listing-search/cards',json={'property_ids':[]}).json()['total']==0
    assert client.post('/api/listing-search/cards',json={'property_ids':[p['id']]}).json()['total']==1
    assert client.get(path+'/filter-readiness',headers=a).json()['publication']=='published'

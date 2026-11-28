from test_flow import client,sign_in,published,getprop
from native_layout import ORDER
from bs4 import BeautifulSoup

def test_native_template_order_draft_and_publication(client):
    auth=sign_in(client)
    p,_=published(client,auth)
    path='/api/admin/properties/'+str(p['id'])
    order=['rooms','overview','rules','payments']
    saved=client.patch(path,headers=auth,json={**p,'section_order':order})
    assert saved.status_code==200,saved.text
    assert client.get('/api/properties/'+p['slug']).json()['section_order']==list(ORDER)
    draft=client.post(path+'/latest-preview',headers=auth,json={'section_order':order})
    assert draft.status_code==200,draft.text
    soup=BeautifulSoup(draft.text,'html.parser')
    ids=[el.get('id') for el in soup.find_all(id=True) if el.get('id') in ORDER]
    assert ids==order
    assert client.post(path+'/publish',headers=auth).status_code==200
    live=BeautifulSoup(client.get('/property-v2/'+p['slug']).text,'html.parser')
    assert [el.get('id') for el in live.find_all(id=True) if el.get('id') in ORDER]==order
    current=getprop(client,auth,p['id'])
    assert client.patch(path,headers=auth,json={**current,'section_order':['overview']}).status_code==422

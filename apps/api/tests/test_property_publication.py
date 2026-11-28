from test_flow import client,sign_in,published,room,getprop
from bs4 import BeautifulSoup

def test_property_draft_isolated_until_explicit_publish(client):
    auth=sign_in(client)
    p,r=published(client,auth)
    path=f"/api/admin/properties/{p['id']}"
    assert p['published_version']==p['edit_version']
    assert not p['has_unpublished_changes']
    changed=client.patch(path,headers=auth,json={**p,'name':'Updated live residence','city':'London','description':'New draft details not approved for public release.','noindex':True})
    assert changed.status_code==200,changed.text
    draft=changed.json()
    assert draft['has_unpublished_changes']
    assert draft['published_version']==p['published_version']
    assert client.get('/api/properties/'+p['slug']).json()['name']==p['name']
    assert client.get('/api/properties?city=London').json()==[]
    cities=client.get('/api/admin/cms/cities',headers=auth).json()
    assert any(c['city']=='London' and c['drafts']==1 and c['published']==0 for c in cities)
    assert any(c['city']=='Kingston upon Thames' and c['published']==1 for c in cities)
    assert 'Updated live residence' not in client.get('/listings').text
    assert BeautifulSoup(client.get('/property-v2/'+p['slug']).text,'html.parser').h1.get_text()==p['name']
    assert p['slug'] in client.get('/sitemap.xml').text
    assert client.patch(path,headers=auth,json={**draft,'slug':'different-slug'}).status_code==409
    changed_room=client.patch('/api/admin/rooms/'+str(r['id']),headers=auth,json={**r,'price':999,'parent_edit_version':draft['edit_version']})
    assert changed_room.status_code==200,changed_room.text
    assert client.get('/api/properties/'+p['slug']).json()['rooms'][0]['price']==r['price']
    current=getprop(client,auth,p['id'])
    extra=room(client,auth,current,name='Not yet approved room',price=100)
    assert len(client.get('/api/properties/'+p['slug']).json()['rooms'])==1
    invalid=client.post('/api/enquiries',json={'property_id':p['id'],'room_id':extra['id'],'name':'Test Student','email':'test@example.com','consent':True})
    assert invalid.status_code==422
    live=client.post(path+'/publish',headers=auth)
    assert live.status_code==200,live.text
    assert not live.json()['has_unpublished_changes']
    result=client.get('/api/properties/'+p['slug']).json()
    assert result['name']=='Updated live residence'
    assert len(result['rooms'])==2
    assert result['noindex']
    assert p['slug'] not in client.get('/sitemap.xml').text
    assert client.get('/listings/london').status_code==200
    assert client.get('/listings/kingston-upon-thames').status_code==404
    assert client.post(path+'/archive',headers=auth).status_code==200
    assert client.post(path+'/restore',headers=auth).status_code==200
    assert client.get('/api/properties/'+p['slug']).status_code==404

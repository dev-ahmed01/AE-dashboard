from test_flow import client,sign_in
from bs4 import BeautifulSoup

def test_clean_listing_and_layout_duplication_are_isolated(client):
    auth=sign_in(client)
    source=client.post('/api/admin/properties/draft',headers=auth,json={'name':'Sample source','use_listing2_template':True}).json()
    assert source['gallery'] and source['rooms'] and source['is_demo']
    fresh=client.post('/api/admin/properties/draft',headers=auth,json={'name':'New Birmingham residence','clean_start':True})
    assert fresh.status_code==201,fresh.text
    p=fresh.json()
    assert p['name']=='New Birmingham residence' and not p['is_demo']
    assert not p['city'] and not p['address'] and not p['gallery'] and not p['rooms'] and not p['offers']
    path='/api/admin/properties/'+str(p['id'])
    assert client.get(path+'/content-map?layout=listing2',headers=auth).json()['auto_prefill_listing2'] is False
    preview=client.get(path+'/latest-preview',headers=auth)
    assert preview.status_code==200,preview.text[:400]
    dom=BeautifulSoup(preview.text,'html.parser')
    assert dom.h1.get_text(strip=True)==p['name']
    assert 'Kingston University' not in dom.get_text()
    assert client.post(path+'/publish',headers=auth).status_code==422
    copied=client.post('/api/admin/properties/draft',headers=auth,json={'name':'Layout copy','copy_layout_id':source['id']})
    assert copied.status_code==201,copied.text
    copy=copied.json()
    assert copy['id']!=source['id'] and copy['slug']!=source['slug']
    assert copy['section_order']==source['section_order']
    assert not copy['rooms'] and not copy['gallery'] and not copy['offers'] and not copy['published']
    assert client.get('/api/admin/properties/'+str(copy['id'])+'/content-map?layout=listing2',headers=auth).json()['auto_prefill_listing2'] is False
    changes={**p,'city':'Birmingham','address':'10 Example Street','description':'This is the newly entered property description.','content_overrides':{**p['content_overrides'],'overview.popup_sections':'[{"heading":"Student life","body":"An independently edited section."},{"heading":"Travel","body":"New transport information."}]'}}
    saved=client.patch(path,headers=auth,json=changes)
    assert saved.status_code==200,saved.text[:400]
    html=BeautifulSoup(client.get(path+'/latest-preview',headers=auth).text,'html.parser')
    assert [x.get_text(strip=True) for x in html.select('#aeV2About .about-detail-reading h3')]==['Student life','Travel']
    assert 'New transport information.' in html.select_one('#aeV2About').get_text()

def test_clean_listing_can_save_in_steps_and_publish_same_renderer(client):
    from test_flow import PHOTO, DESC, room, getprop
    auth=sign_in(client)
    p=client.post('/api/admin/properties/draft',headers=auth,json={'name':'Stepwise residence','clean_start':True}).json()
    path='/api/admin/properties/'+str(p['id'])
    early=client.patch(path,headers=auth,json={**p,'description':'Work in progress'})
    assert early.status_code==200,early.text
    assert early.json()['city']==''
    assert client.post(path+'/publish',headers=auth).status_code==422
    p=client.patch(path,headers=auth,json={**early.json(),'city':'Birmingham','address':'10 Example Street','description':DESC,'gallery':[PHOTO],'noindex':False,'seo_title':'Stepwise residence SEO','meta_description':'Independent listing metadata.'}).json()
    r=room(client,auth,p)
    p=getprop(client,auth,p['id'])
    locked=client.patch(path,headers=auth,json={**p,'static_sections':['rooms']}).json()
    assert client.post(path+'/rooms',headers=auth,json={'name':'Blocked room','parent_edit_version':locked['edit_version']}).status_code==409
    assert client.patch('/api/admin/rooms/'+str(r['id']),headers=auth,json={**r,'parent_edit_version':locked['edit_version']}).status_code==409
    unlocked=client.patch(path,headers=auth,json={**locked,'static_sections':[]})
    assert unlocked.status_code==200,unlocked.text
    assert client.get('/property/'+p['slug']).status_code==404
    live=client.post(path+'/publish',headers=auth)
    assert live.status_code==200,live.text
    page=client.get('/property/'+p['slug'])
    assert page.status_code==200
    soup=BeautifulSoup(page.text,'html.parser')
    assert soup.h1.get_text(strip=True)==p['name']
    assert soup.select_one('#roomList [data-room-id]')['data-room-id']==str(r['id'])
    assert soup.select_one('meta[name=robots]')['content']=='index,follow'
    assert page.headers['X-Robots-Tag']=='index,follow'
    assert soup.title.get_text()=='Stepwise residence SEO'
    assert soup.select_one('meta[name=description]')['content']=='Independent listing metadata.'
    assert soup.select_one('link[rel=canonical]')['href'].endswith('/property/'+p['slug'])
    assert client.get('/listings/birmingham').status_code==200
    current=client.patch(path,headers=auth,json={**live.json(),'name':'Unpublished edits'})
    assert current.status_code==200,current.text
    assert BeautifulSoup(client.get('/property/'+p['slug']).text,'html.parser').h1.get_text(strip=True)==p['name']
    assert client.post(path+'/archive',headers=auth).status_code==200
    assert client.get('/property/'+p['slug']).status_code==404

def test_bulk_listing_creation_is_atomic_and_isolated(client):
    from test_flow import getprop,PHOTO,DESC,room
    auth=sign_in(client)
    url='/api/admin/properties/bulk-draft'
    csv_text='name,city,country,address,postcode\nNorth Residence,Birmingham,United Kingdom,10 North Road,B11 1AA\nNorth Residence,London,United Kingdom,"20 South Road, London",SW1 1AA'
    preview=client.post(url,headers=auth,json={'csv_text':csv_text})
    assert preview.status_code==200,preview.text
    assert preview.json()['count']==2 and not preview.json()['created']
    assert client.get('/api/admin/properties',headers=auth).json()==[]
    # CSV now collects every row's errors (like the XLSX paths) instead of stopping at
    # the first bad row, and the default is still all-or-nothing: nothing is created.
    bad=client.post(url,headers=auth,json={'csv_text':csv_text+'\nBad,,United Kingdom,,','preview':False})
    assert bad.status_code==200,bad.text
    bad_data=bad.json()
    assert not bad_data['created'] and bad_data['errors'] and bad_data['errors'][0]['row']==4
    assert client.get('/api/admin/properties',headers=auth).json()==[]
    result=client.post(url,headers=auth,json={'csv_text':csv_text,'preview':False})
    assert result.status_code==200,result.text
    a,b=result.json()['rows']
    assert a['slug']!=b['slug']
    dup=client.post(url,headers=auth,json={'csv_text':csv_text,'preview':False})
    assert dup.status_code==200 and not dup.json()['created'] and dup.json()['errors']
    for record in (a,b):
        p=getprop(client,auth,record['id'])
        assert not p['published'] and not p['is_demo'] and not p['rooms'] and not p['gallery']
        assert p['content_overrides']['listing.clean_start']=='1'
        path='/api/admin/properties/'+str(p['id'])
        assert client.get('/property/'+p['slug']).status_code==404
        changed=client.patch(path,headers=auth,json={**p,'description':DESC,'gallery':[PHOTO]})
        assert changed.status_code==200,changed.text
        room(client,auth,changed.json(),name='Room in '+p['city'])
        assert client.post(path+'/publish',headers=auth).status_code==200
        html=BeautifulSoup(client.get('/property/'+p['slug']).text,'html.parser')
        assert 'Room in '+p['city'] in html.select_one('#roomList').get_text()
    assert 'Room in London' not in client.get('/property/'+a['slug']).text
    assert a['slug'] in client.get('/listings/birmingham').text
    assert b['slug'] in client.get('/listings/london').text
    assert b['slug'] not in client.get('/listings/birmingham').text

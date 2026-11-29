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

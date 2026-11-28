from test_flow import client, sign_in, draft
from bs4 import BeautifulSoup

def test_visual_styles_are_persisted_and_preview_is_safe(client):
    auth=sign_in(client)
    page=draft(client,auth,name='Visual styles residence')
    path=f"/api/admin/properties/{page['id']}"
    styles={'about.title':{'color':'#ED2024','font_size':36,'font_weight':'600','text_align':'center'}}
    response=client.post(path+'/preview-draft',headers=auth,json={'visual_styles':styles})
    assert response.status_code==200
    soup=BeautifulSoup(response.text,'html.parser')
    node=soup.select_one('#about h2')
    assert 'color:#ED2024' in node['style']
    assert 'font-size:36px' in node['style']
    assert 'about.title' in node['data-ac-layer']
    bad={'about.title':{'color':'red;position:fixed'}}
    assert client.patch(path,headers=auth,json={**page,'city':'Kingston','visual_styles':bad}).status_code==422
    saved=client.patch(path,headers=auth,json={**page,'city':'Kingston','visual_styles':styles})
    assert saved.status_code==200,saved.text
    assert saved.json()['visual_styles']==styles
    preview=client.post(path+'/preview-draft',headers=auth,json={})
    assert 'font-size:36px' in BeautifulSoup(preview.text,'html.parser').select_one('#about h2')['style']

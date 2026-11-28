from test_flow import client, sign_in, draft
from bs4 import BeautifulSoup
from uuid import uuid4
from custom_canvas import valid_blocks,render_blocks

def layer(**changes):
    return dict(id=str(uuid4()),section='about',kind='text',text='Custom headline',url='',alt='',x=5,y=5,width=40,height=20,font_size=24,color='#161616',background='#ffffff',radius=0,hidden=False,locked=False)|changes

def test_canvas_persistence_preview_visibility_and_validation(client):
    auth=sign_in(client)
    page=draft(client,auth,name='Canvas test property')
    path=f"/api/admin/properties/{page['id']}"
    first=layer(text='<script>alert(1)</script>')
    second=layer(kind='button',text='View rooms',url='#rooms')
    hidden=layer(hidden=True,text='Hidden message')
    blocks=[first,second,hidden]
    response=client.post(path+'/preview-draft',headers=auth,json={'custom_layers':blocks})
    assert response.status_code==200
    soup=BeautifulSoup(response.text,'html.parser')
    canvas=soup.select_one('[data-custom-section="about"]')
    assert canvas and len(canvas.select('.ae-custom-layer'))==2
    assert canvas.select_one('.ae-custom-text').get_text()=='<script>alert(1)</script>'
    assert not canvas.select('script,a')
    assert 'Hidden message' not in canvas.get_text()
    assert client.patch(path,headers=auth,json={**page,'custom_layers':[layer(kind='button',url='javascript:alert(1)')]}).status_code==422
    assert client.patch(path,headers=auth,json={**page,'custom_layers':[layer(x=90,width=40)]}).status_code==422
    saved=client.patch(path,headers=auth,json={**page,'custom_layers':blocks,'static_sections':['about']})
    assert saved.status_code==200,saved.text
    assert saved.json()['custom_layers']==blocks
    assert client.patch(path,headers=auth,json={**saved.json(),'custom_layers':[]}).status_code==409
    public=BeautifulSoup('<html><head></head><body><section id="about"></section></body></html>','html.parser')
    render_blocks(public,blocks)
    assert public.select_one('.ae-custom-button')['href']=='#rooms'
    assert not public.select('[data-ac-layer]')

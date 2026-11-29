import json
from bs4 import BeautifulSoup
from test_flow import client,sign_in

def test_icon_and_popup_fields_are_live_and_persist(client):
    auth=sign_in(client)
    p=client.post('/api/admin/properties/draft',headers=auth,json={'name':'Popup test','use_listing2_template':True}).json()
    path='/api/admin/properties/'+str(p['id'])
    meta=[{'name':'Test study','category':'special','group':'Study','icon':'book','popup_only':True},{'name':'Wi-Fi','category':'bills','group':'Internet','icon':'wifi','popup_only':False},{'name':'Reception','category':'common','group':'Services','icon':'package','popup_only':False}]
    changes={**p,'amenities':[x['name'] for x in meta],'offers':[{'title':'Special offer','description':'Save money','icon':'gift','more':False},{'title':'Hidden offer','description':'Another offer','icon':'tag','more':True}], 'content_overrides':{**p['content_overrides'],'amenities.meta':json.dumps(meta),'overview.popup_body':'Editable extended description','overview.popup_title':'My custom popup'},'policies':[{'question':'Visitor policy','answer':'Short policy','popup':'Longer editable visitor policy'}]}
    saved=client.patch(path,headers=auth,json=changes)
    assert saved.status_code==200,saved.text[:500]
    page=client.get(path+'/latest-preview',headers=auth)
    assert page.status_code==200,page.text[:500]
    s=BeautifulSoup(page.text,'html.parser')
    assert len(s.select('.amx-group'))==3
    assert s.select_one('#aeV2Amenities.ae-amx-category-drawer')
    assert 'Test study' in s.select_one('#aeV2Amenities').get_text()
    assert 'Test study' not in s.select_one('.amx-group-special').get_text()
    assert s.select_one('#aeV2Amenities-bills')
    assert s.select_one('#aeV2Amenities-common')
    assert s.select_one('#offers .ae-ticket-icon svg path')
    assert s.select_one('#offers [data-extra-offer]').has_attr('hidden')
    assert s.select_one('#aeOffersMore[data-offers-more]')
    assert 'Editable extended description' in s.select_one('#aeV2About').get_text()
    assert 'Longer editable visitor policy' in s.select_one('[data-policy-drawer]').get_text()
    assert s.select_one('#aeV2Form button[type=submit]').has_attr('disabled')

from test_flow import client,sign_in,published,getprop
from bs4 import BeautifulSoup

def test_payment_and_ambassador_drafts_publish_independently(client):
    auth=sign_in(client)
    p,_=published(client,auth)
    path='/api/admin/properties/'+str(p['id'])
    changes={'policies':[{'question':'Visitor rules','answer':'Visitors require prior approval.'}],
             'payment_policies':[{'question':'Deposit policy','answer':'Confirm the deposit amount with the operator.'}],
             'ambassadors':[{'title':'University ambassadors','description':'Ask our team about programme availability.','image_url':'https://example.com/approved.jpg','image_alt':'Student ambassador programme'}]}
    saved=client.patch(path,headers=auth,json={**p,**changes})
    assert saved.status_code==200,saved.text
    assert saved.json()['payment_policies']==changes['payment_policies']
    live=client.get('/api/properties/'+p['slug']).json()
    assert live['payment_policies']==[] and live['ambassadors']==[]
    preview=client.post(path+'/latest-preview',headers=auth,json=changes)
    assert preview.status_code==200,preview.text
    soup=BeautifulSoup(preview.text,'html.parser')
    assert 'Deposit policy' in soup.select_one('#payments').get_text()
    assert 'Visitor rules' in soup.select_one('#rules').get_text()
    assert 'University ambassadors' in soup.select_one('#ambassadors').get_text()
    assert client.post(path+'/publish',headers=auth).status_code==200
    live=client.get('/api/properties/'+p['slug']).json()
    assert live['ambassadors']==changes['ambassadors']
    assert live['payment_policies']==changes['payment_policies']
    for route in ('/property/','/property-v2/'):
        html=client.get(route+p['slug'])
        assert html.status_code==200
        assert 'University ambassadors' in html.text
        assert 'Deposit policy' in html.text
    current=getprop(client,auth,p['id'])
    bad={**current,'ambassadors':[{'title':'Unsafe image','description':'Invalid image','image_url':'javascript:alert(1)'}]}
    assert client.patch(path,headers=auth,json=bad).status_code==422

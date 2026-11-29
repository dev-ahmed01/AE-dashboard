from test_flow import client, sign_in
from bs4 import BeautifulSoup

def test_reference_layouts_are_staff_only_and_inactive(client):
    auth=sign_in(client)
    path='/api/admin/cms/reference-layouts'
    assert client.get(path).status_code==401
    assert {x['id'] for x in client.get(path,headers=auth).json()}=={'property','archive'}
    for kind,selector in [('property','#weGalGrid .we-tile'),('archive','#cards .property')]:
        response=client.get(path+'/'+kind,headers=auth)
        assert response.status_code==200,response.text[:300]
        assert response.headers['x-robots-tag']=='noindex, nofollow'
        assert 'sandbox' in response.headers['content-security-policy']
        soup=BeautifulSoup(response.text,'html.parser')
        assert not soup.select('script, iframe, [onclick], [onerror], [action], [formaction]')
        assert soup.select(selector)
        assert 'STAFF DESIGN REFERENCE' not in soup.body.get_text(' ',strip=True)

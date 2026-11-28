from test_flow import client,sign_in

def test_category_and_solution_are_distinct_editorial_modules(client):
    auth=sign_in(client)
    t=client.post('/api/admin/templates',headers=auth,data={'name':'Room types'},files={'file':('room.html',b'<html><body><section><h1>Room types</h1><p>Explore accommodation options.</p></section></body></html>','text/html')}).json()
    approved=client.patch('/api/admin/templates/'+str(t['id']),headers=auth,json={'fields':t['fields'],'approved':True})
    assert approved.status_code==200,approved.text
    for module in ('category','solution'):
        p=client.post('/api/admin/pages',headers=auth,json={'template_id':t['id'],'title':module+' page','page_module':module})
        assert p.status_code==201,p.text
        assert p.json()['page_module']==module
    rows=client.get('/api/admin/pages',headers=auth).json()
    assert {p['page_module'] for p in rows}=={'category','solution'}
    p=next(p for p in rows if p['page_module']=='solution')
    assert client.patch('/api/admin/pages/'+str(p['id']),headers=auth,json={**p,'page_module':'category'}).status_code==422

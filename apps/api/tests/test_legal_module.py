from test_flow import client, sign_in
from legal_reference import LEGAL_SOURCE_HTML, source_policy

def test_legal_reference_module_is_private_and_persistent(client):
    assert client.get('/api/admin/legal').status_code in (401,403)
    auth=sign_in(client)
    response=client.get('/api/admin/legal',headers=auth)
    assert response.status_code==200,response.text
    policies=response.json()
    assert len(policies)==7
    assert {p['slug'] for p in policies}==set(LEGAL_SOURCE_HTML)
    assert all(p['sections'] and p['reference_only'] and p['edit_version']==0 for p in policies)
    p=next(p for p in policies if p['slug']=='terms-of-use')
    assert len(p['sections'])==7
    assert 'Acceptance of the Terms of Use'==p['sections'][0]['heading']
    p['sections'][0]['body']+='\n\nTest draft amendment.'
    payload={k:p[k] for k in ('title','sections','edit_version')}
    result=client.put('/api/admin/legal/terms-of-use',headers=auth,json=payload)
    assert result.status_code==200,result.text
    saved=result.json()
    assert saved['saved'] and saved['edit_version']==1
    assert saved['sections']==p['sections']
    assert client.put('/api/admin/legal/terms-of-use',headers=auth,json=payload).status_code==409
    reread=client.get('/api/admin/legal',headers=auth).json()
    assert next(p for p in reread if p['slug']=='terms-of-use')['sections']==saved['sections']
    assert not any(p['slug']=='accom-legal-terms-of-use' for p in client.get('/api/admin/pages',headers=auth).json())
    assert not any(t['name'].startswith('Accom Legal Reference: ') for t in client.get('/api/admin/templates',headers=auth).json())
    assert client.get('/site/accom-legal-terms-of-use').status_code==404
    assert client.put('/api/admin/legal/unknown',headers=auth,json=payload).status_code==404

def test_reference_source_keeps_policy_link_and_full_terms():
    equal=source_policy('equal-opportunity-statement')
    assert equal['source_incomplete']
    assert 'https://workspacebyemlen.com/legal/equal-opportunity-statement/' in equal['sections'][0]['body']
    assert 'Disclaimer of Warranties' in [s['heading'] for s in source_policy('terms-of-use')['sections']]

def test_legal_faqs_are_saved_and_only_published_after_review(client):
    auth=sign_in(client)
    policy=next(p for p in client.get('/api/admin/legal',headers=auth).json() if p['slug']=='terms-of-use')
    payload={k:policy[k] for k in ('title','sections','edit_version')}
    payload['faqs']=[{'question':'Where is the policy?','answer':'Read the current published policy.'}]
    assert client.put('/api/admin/legal/terms-of-use',headers=auth,json={**payload,'faqs':[{'question':'','answer':'Incomplete'}]}).status_code==422
    saved=client.put('/api/admin/legal/terms-of-use',headers=auth,json=payload)
    assert saved.status_code==200,saved.text
    assert saved.json()['faqs']==payload['faqs']
    assert client.get('/api/legal').json()==[]
    result=client.post('/api/admin/legal/terms-of-use/publish',headers=auth,json={'edit_version':saved.json()['edit_version'],'reviewed':True})
    assert result.status_code==200,result.text
    assert client.get('/api/legal').json()[0]['faqs']==payload['faqs']
    payload.update(edit_version=saved.json()['edit_version'],faqs=[{'question':'Updated question','answer':'Updated answer'}])
    assert client.put('/api/admin/legal/terms-of-use',headers=auth,json=payload).status_code==200
    assert client.get('/api/legal').json()[0]['faqs'][0]['question']=='Where is the policy?'

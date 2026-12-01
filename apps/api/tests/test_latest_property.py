from test_flow import client,sign_in,draft,published
from bs4 import BeautifulSoup

def test_latest_property_is_real_data_and_staged(client):
    auth=sign_in(client)
    p,r=published(client,auth)
    page=client.get('/property-v2/'+p['slug'])
    assert page.status_code==200,page.text[:250]
    soup=BeautifulSoup(page.text,'html.parser')
    assert soup.select_one('h1').get_text()==p['name']
    assert len(soup.select('#roomList [data-room-id]'))==1
    assert soup.select_one('#roomList [data-room-id]')['data-room-id']==str(r['id'])
    assert soup.select_one('#weGalGrid img')['src']==p['gallery'][0]['url']
    assert soup.select_one('meta[name=robots]')['content']=='noindex,follow'
    assert len(soup.select('iframe'))==1
    assert soup.select_one('iframe')['src'].startswith('https://maps.google.com/maps?q=')
    assert not soup.select('#ambassadors')
    assert 'Quebec House' not in soup.get_text()
    assert '£100 cashback' not in soup.get_text()
    assert soup.select_one('#aeV2Form')
    draft_page=draft(client,auth,name='Unpublished residence')
    assert client.get('/property-v2/'+draft_page['slug']).status_code==404
    assert client.get(f"/api/admin/properties/{draft_page['id']}/latest-preview").status_code==401
    preview=client.get(f"/api/admin/properties/{draft_page['id']}/latest-preview",headers=auth)
    assert preview.status_code==200
    assert 'Staff preview' not in preview.text
    draft_html=BeautifulSoup(preview.text,'html.parser')
    assert draft_html.select_one('meta[name=robots]')['content']=='noindex,nofollow'
    assert draft_html.select_one('#aeV2Form button[type=submit]').has_attr('disabled')
    assert not draft_html.select('iframe')
    unsaved=client.post(f"/api/admin/properties/{draft_page['id']}/latest-preview",headers=auth,json={'name':'Unsaved preview title','description':'Preview content only, not saved to the database.'})
    assert unsaved.status_code==200,unsaved.text[:300]
    assert BeautifulSoup(unsaved.text,'html.parser').select_one('h1').get_text()=='Unsaved preview title'
    stored=client.get('/api/admin/properties',headers=auth).json()
    assert next(x for x in stored if x['id']==draft_page['id'])['name']=='Unpublished residence'
    assert client.get('/archive-assets/property-v2.js').status_code==200


def test_shared_location_updates_all_listing_surfaces(client):
    from urllib.parse import urlparse,parse_qs
    auth=sign_in(client)
    p,r=published(client,auth)
    current=client.patch('/api/admin/properties/'+str(p['id']),headers=auth,json={**p,'address':'10 Example Road, Birmingham','city':'Birmingham','postcode':'B11 1AA','country':'United Kingdom','landmarks':[{'name':'Example Station','detail':'5 minute walk'},{'name':'Example Campus','detail':'10 minute walk'}]})
    assert current.status_code==200,current.text
    assert client.post('/api/admin/properties/'+str(p['id'])+'/publish',headers=auth).status_code==200
    page=client.get('/property-v2/'+p['slug'])
    assert page.status_code==200,page.text[:300]
    soup=BeautifulSoup(page.text,'html.parser')
    address='10 Example Road, Birmingham, B11 1AA, United Kingdom'
    assert soup.select_one('.property-address').get_text(strip=True)==address
    assert soup.select_one('.ae-location-map-head h3').get_text(strip=True)==p['name']
    assert not soup.select('.ae-location-open,.ae-location-address')
    assert parse_qs(urlparse(soup.select_one('.ae-location-frame iframe')['src']).query)['q']==[address]
    for landmark in ['Example Station','Example Campus']:
        assert landmark in soup.select_one('.ae-location-landmark-list').get_text()
        assert landmark in soup.select_one('.rail-nearby-list').get_text()
        assert landmark in soup.select_one('#aeV2Landmarks').get_text()
    assert parse_qs(urlparse(soup.select_one('.ae-location-landmark-list a')['href']).query)['origin']==[address]
    archive=BeautifulSoup(client.get('/listings').text,'html.parser')
    assert address in archive.select_one('.property .address').get_text()
    preview=client.post('/api/admin/properties/'+str(p['id'])+'/latest-preview',headers=auth,json={'address':'20 Unsaved Road','city':'London','postcode':'SW1 1AA'})
    assert preview.status_code==200,preview.text[:300]
    draft_soup=BeautifulSoup(preview.text,'html.parser')
    assert '20 Unsaved Road' in draft_soup.select_one('.property-address').get_text()
    assert '20 Unsaved Road' in draft_soup.select_one('.ae-location-frame').get_text()
    assert not draft_soup.select('iframe')
    assert '10 Example Road' in client.get('/property-v2/'+p['slug']).text


def test_prefill_untouched_listing_from_exact_reference(client):
    auth=sign_in(client)
    p=client.post('/api/admin/properties/draft',headers=auth,json={'name':'page 3'}).json()
    path=f"/api/admin/properties/{p['id']}"
    response=client.get(path+'/content-map?layout=listing2',headers=auth)
    assert response.status_code==200,response.text[:300]
    mapping=response.json()
    assert mapping['auto_prefill_listing2'] is True
    sample=mapping['listing2_sample']
    assert sample['address']=='15 Wood Street'
    assert sample['city']=='Kingston upon Thames'
    assert sample['postcode']=='KT1 1TY'
    assert 'Explore iQ Kingston' in sample['description']
    assert len(sample['gallery'])==5
    assert len(sample['amenities'])>=10 and len(sample['landmarks'])>=3
    assert len(sample['offers'])==4 and len(sample['payment_policies'])==4
    assert len(sample['faq'])>=5
    for photo in sample['gallery']:
        asset=client.get(photo['url'])
        assert asset.status_code==200 and asset.headers['content-type']=='image/webp'
        assert asset.content[:4]==b'RIFF'
    assert client.get('/api/template-assets/listing2/6').status_code==404
    preview=client.post(path+'/latest-preview',headers=auth,json={**sample,'is_demo':True})
    assert preview.status_code==200,preview.text[:300]
    soup=BeautifulSoup(preview.text,'html.parser')
    assert len(soup.select('#weGalGrid img'))==5
    assert 'Kingston upon Thames' in soup.select_one('.property-address').get_text()
    assert not soup.select('#tours,#floorplan,#neighbourhood')
    assert soup.select_one('#aeV2Form button[type=submit]').has_attr('disabled')
    # Loading and previewing original values must not write to the DB.
    stored=next(x for x in client.get('/api/admin/properties',headers=auth).json() if x['id']==p['id'])
    assert stored['city']==''
    saved=client.patch(path,headers=auth,json={**p,**sample,'is_demo':True})
    assert saved.status_code==200,saved.text[:300]
    assert client.get(path+'/content-map?layout=listing2',headers=auth).json()['auto_prefill_listing2'] is False
    publish=client.post(path+'/publish',headers=auth)
    assert publish.status_code==422 and 'template photos' in publish.text

def test_existing_partial_draft_is_not_automatically_prefilled(client):
    auth=sign_in(client)
    p=draft(client,auth,name='Real listing',city='Birmingham')
    response=client.get(f"/api/admin/properties/{p['id']}/content-map?layout=listing2",headers=auth)
    assert response.status_code==200
    assert response.json()['auto_prefill_listing2'] is False


def test_add_page_clones_original_room_records_as_draft(client):
    auth=sign_in(client)
    response=client.post('/api/admin/properties/draft',headers=auth,json={'name':'New template page','use_listing2_template':True})
    assert response.status_code==201,response.text[:500]
    p=response.json()
    assert p['is_demo'] and not p['published'] and p['noindex']
    assert p['address']=='15 Wood Street' and len(p['gallery'])==5
    assert [r['name'] for r in p['rooms']]==['Saver En Suite','Silver En Suite','Gold En Suite','Platinum En Suite','Silver Studio']
    assert [r['price'] for r in p['rooms']]==[315,325,345,365,395]
    assert all(r['tenancies'][0]['illustrative'] for r in p['rooms'])
    html=client.get(f"/api/admin/properties/{p['id']}/latest-preview",headers=auth)
    assert html.status_code==200,html.text[:300]
    soup=BeautifulSoup(html.text,'html.parser')
    assert '£315' in soup.select_one('#railPrice').get_text()
    assert len(soup.select('#roomList [data-room-id]'))==5
    assert client.post(f"/api/admin/properties/{p['id']}/publish",headers=auth).status_code==422


def test_linked_price_and_popup_payload(client):
    import json
    from datetime import date,timedelta
    from pricing_binding import starting_rate
    auth=sign_in(client)
    p=client.post('/api/admin/properties/draft',headers=auth,json={'name':'Linked data test','use_listing2_template':True}).json()
    room=p['rooms'][0]
    result=client.patch('/api/admin/rooms/'+str(room['id']),headers=auth,json={**room,'price':299,'parent_edit_version':p['edit_version']})
    assert result.status_code==200,result.text
    preview=client.get('/api/admin/properties/'+str(p['id'])+'/latest-preview',headers=auth)
    assert preview.status_code==200,preview.text[:300]
    soup=BeautifulSoup(preview.text,'html.parser')
    assert '£299' in soup.select_one('#railPrice').get_text()
    assert '£299' in soup.select_one('#mobilePrice').get_text()
    assert '£299' in soup.select_one('#aeV2EnquiryPrice').get_text()
    cfg=json.loads(soup.select_one('#aeV2Data').string)
    assert '£299' in cfg['rooms'][0]['price']
    assert '£299' in cfg['rooms'][0]['tenancies'][0]
    assert '£13156' in cfg['rooms'][0]['tenancies'][0]
    for ident in ['aeV2RoomDetails','aeV2Compare','aeV2Gallery','aeV2About','aeV2Amenities','aeV2Faqs','aeV2Landmarks','aeV2Enquiry']:
        assert soup.select_one('#'+ident),ident
    assert len(soup.select('[data-room-details]'))==5
    assert soup.select_one('#aeV2Form button[type=submit]').has_attr('disabled')
    available={'active':True,'availability':'available','price':299,'currency':'GBP','price_period':'week'}
    assert starting_rate([available])[0]==299
    assert starting_rate([{**available,'availability':'unavailable'}])[0] is None
    assert starting_rate([{**available,'rate_checked_at':str(date.today()-timedelta(days=31))}])[0] is None
    assert starting_rate([available,{**available,'currency':'USD'}])[0] is None


def test_inline_linked_room_prices_saved_atomically(client):
    auth=sign_in(client)
    p=client.post('/api/admin/properties/draft',headers=auth,json={'name':'page 2','use_listing2_template':True}).json()
    assert p['name']=='iQ Kingston'
    assert p['slug']=='page-2'
    path=f"/api/admin/properties/{p['id']}"
    r=p['rooms'][0]
    change={'id':r['id'],'edit_version':r['edit_version'],'price':299}
    preview=client.post(path+'/latest-preview',headers=auth,json={'room_price_updates':[change]})
    assert preview.status_code==200,preview.text[:300]
    soup=BeautifulSoup(preview.text,'html.parser')
    assert '£299' in soup.select_one('#railPrice').get_text()
    assert '£299' in soup.select_one('#mobilePrice').get_text()
    assert '£299' in soup.select_one('#aeV2EnquiryPrice').get_text()
    before=client.get(path+'/latest-preview',headers=auth)
    assert '£315' in BeautifulSoup(before.text,'html.parser').select_one('#railPrice').get_text()
    saved=client.patch(path,headers=auth,json={**p,'room_price_updates':[change],'address':'10 Example Road'})
    assert saved.status_code==200,saved.text
    result=saved.json()
    assert result['address']=='10 Example Road'
    assert result['rooms'][0]['price']==299
    stale=client.patch(path,headers=auth,json={**result,'room_price_updates':[change],'address':'Must not save'})
    assert stale.status_code==409,stale.text
    after=client.get(path+'/latest-preview',headers=auth)
    assert '10 Example Road' in after.text and 'Must not save' not in after.text


def test_gallery_highlight_and_category_navigation(client):
    auth=sign_in(client)
    p=draft(client,auth,name='Gallery highlight residence')
    gallery=[
        {'url':'/accom-template/assets/ensuite.webp','category':'En suites','layout':'regular'},
        {'url':'/accom-template/assets/studio.webp','category':'Studios','layout':'large'},
        {'url':'/accom-template/assets/lounge.webp','category':'Shared spaces','layout':'large'},
    ]
    response=client.patch('/api/admin/properties/'+str(p['id']),headers=auth,json={**p,'gallery':gallery})
    assert response.status_code==200,response.text
    assert [photo['layout'] for photo in response.json()['gallery']]==['regular','large','regular']
    preview=client.get('/api/admin/properties/'+str(p['id'])+'/latest-preview',headers=auth)
    assert preview.status_code==200,preview.text[:200]
    soup=BeautifulSoup(preview.text,'html.parser')
    assert soup.select_one('#weGalGrid img')['src']==gallery[1]['url']
    assert soup.select_one('#weGalGrid')['data-highlight']=='true'
    assert {button.get_text(strip=True) for button in soup.select('#gDock button')}=={'All photos','En suites','Studios','Shared spaces'}
    assert {button.get_text(strip=True) for button in soup.select('[data-gallery-category]')}=={'All photos','En suites','Studios','Shared spaces'}


def test_offer_highlight_and_custom_directions(client):
    auth=sign_in(client)
    p=draft(client,auth,name='Offer and directions residence')
    offers=[{'title':'Cashback','description':'Get £100 cashback when you book','highlight':'£100 cashback','more':False}]
    landmarks=[{'name':'Example Station','detail':'5 minute walk','directions_url':'https://maps.google.com/?q=Example+Station'}]
    response=client.patch('/api/admin/properties/'+str(p['id']),headers=auth,json={**p,'offers':offers,'landmarks':landmarks})
    assert response.status_code==200,response.text
    preview=client.get('/api/admin/properties/'+str(p['id'])+'/latest-preview',headers=auth)
    assert preview.status_code==200
    soup=BeautifulSoup(preview.text,'html.parser')
    assert soup.select_one('#offers .ae-ticket-copy strong').get_text()=='£100 cashback'
    assert soup.select_one('.ae-location-landmark-list a')['href']==landmarks[0]['directions_url']
    assert soup.select_one('#aeV2Landmarks a')['href']==landmarks[0]['directions_url']


def test_room_highlight_is_unique_and_first_in_preview(client):
    auth=sign_in(client)
    p=draft(client,auth,name='Room highlight residence')
    base={'name':'First room','room_type':'Studio','image_layout':'large','availability':'available','price':150}
    first=client.post(f"/api/admin/properties/{p['id']}/rooms",headers=auth,json={**base,'parent_edit_version':p['edit_version']})
    assert first.status_code==201,first.text
    second=client.post(f"/api/admin/properties/{p['id']}/rooms",headers=auth,json={**base,'name':'Second room','parent_edit_version':p['edit_version']+1})
    assert second.status_code==201,second.text
    stored=next(x for x in client.get('/api/admin/properties',headers=auth).json() if x['id']==p['id'])
    assert [x['id'] for x in stored['rooms'] if x['image_layout']=='large']==[second.json()['id']]
    preview=client.get(f"/api/admin/properties/{p['id']}/latest-preview",headers=auth)
    assert preview.status_code==200
    assert BeautifulSoup(preview.text,'html.parser').select_one('#roomList [data-room-id]')['data-room-id']==str(second.json()['id'])
    former=next(x for x in stored['rooms'] if x['id']==first.json()['id'])
    changed=client.patch(f"/api/admin/rooms/{former['id']}",headers=auth,json={**former,'image_layout':'large','parent_edit_version':stored['edit_version']})
    assert changed.status_code==200,changed.text
    stored=next(x for x in client.get('/api/admin/properties',headers=auth).json() if x['id']==p['id'])
    assert [x['id'] for x in stored['rooms'] if x['image_layout']=='large']==[former['id']]


def test_public_listing_catalogue_only_exposes_published_snapshot(client):
    auth=sign_in(client)
    p,r=published(client,auth)
    hidden=draft(client,auth,name='Unpublished catalogue residence')
    response=client.get('/api/listing-catalogue',headers={'Origin':'https://skillsalazar.com'})
    assert response.status_code==200
    assert response.headers['access-control-allow-origin']=='*'
    entries=response.json()
    assert p['id'] in [v['id'] for v in entries]
    assert hidden['id'] not in [v['id'] for v in entries]
    entry=next(v for v in entries if v['id']==p['id'])
    assert entry['name']==p['name']
    assert 'edit_version' not in entry and 'rooms' not in entry


def test_structured_property_facts_validation_and_render(client):
    import json
    auth=sign_in(client)
    p=draft(client,auth,name='Structured facts residence',content_overrides={'property.facts':json.dumps({'year':2010,'total_rooms':120,'accom_cashback':100,'property_cashback':50,'group_discount':25,'deposit':'£200','check_in':'14:00','check_out':'10:30'})})
    result=client.get(f"/api/admin/properties/{p['id']}/latest-preview",headers=auth)
    assert result.status_code==200,result.text[:300]
    soup=BeautifulSoup(result.text,'html.parser')
    assert 'Established 2010' in soup.get_text(' ',strip=True)
    assert '120 rooms' in soup.get_text(' ',strip=True)
    assert 'Accom by Emlen cashback' in soup.get_text(' ',strip=True)
    assert 'Security deposit' in soup.get_text(' ',strip=True)
    for expected in ('Check-out time','10:30'):
        assert expected in soup.get_text(' ',strip=True)
    assert 'Check-in time' not in soup.get_text(' ',strip=True)
    assert json.loads(p['content_overrides']['property.facts'])['check_in']=='14:00'
    bad=client.patch(f"/api/admin/properties/{p['id']}",headers=auth,json={**p,'content_overrides':{'property.facts':'{"total_rooms":-1}'}})
    assert bad.status_code==422


def test_property_times_reject_non_numeric_and_out_of_range_values(client):
    import json
    auth=sign_in(client)
    p=draft(client,auth,name='Time validation residence')
    for key in ('check_in','check_out'):
        for value in ('afternoon','25:00','12:60','2 PM'):
            response=client.patch(f"/api/admin/properties/{p['id']}",headers=auth,json={**p,'content_overrides':{'property.facts':json.dumps({key:value})}})
            assert response.status_code==422,response.text[:300]


def test_workbook_fields_round_trip_and_listing(client):
    import json
    auth=sign_in(client)
    fields={'currency':'EUR','distance_unit':'km','car_parking':'Included',
        'outdoor_games':json.dumps(['Basketball','Outdoor chess']),
        'indoor_games':json.dumps(['Table tennis','Pool']),
        'laundry_details':'Paid washing machines','other_special':json.dumps(['Music studio','Roof garden']),'additional_bills':json.dumps([{'name':'TV licence','amount':12.5},{'name':'Empty bill','amount':None}]),
        'other_common':json.dumps(['Parcel lockers','Reading lounge']),'bill_wifi':100,'bill_electricity':0,
        'bill_heating':50,'bill_water':25,'bill_insurance':10,
        'year':2014,'highest_floor':8,'total_rooms':250,'pets':'No',
        'cctv':'24-hour monitoring','check_in':'14:00','check_out':'10:00',
        'deposit':'200 EUR','instalments':'Three instalments','payment_methods':'Bank transfer',
        'additional_fees':'Replacement key charge','accom_cashback':100}
    p=draft(client,auth,name='Workbook residence',content_overrides={'property.facts':json.dumps(fields)},
        amenities=['Wi-Fi','Electricity','Heating','Water','Contents insurance','Kitchen cleaning'],
        landmarks=[{'name':'Example University','category':'Universities & colleges','distance':1.5,'detail':'10 min walk'}],
        policies=[{'question':'No Visa No Pay','answer':'Contact our team for the policy.'},{'question':'Room allocation','answer':'Allocated before arrival.'}],
        faq=[{'question':'Guarantor requirement','answer':'Ask the property team.'}])
    preview=client.get(f"/api/admin/properties/{p['id']}/latest-preview",headers=auth)
    assert preview.status_code==200,preview.text[:300]
    soup=BeautifulSoup(preview.text,'html.parser')
    body=soup.get_text(' ',strip=True)
    for expected in ('Car parking · Included','Basketball','Outdoor chess','Table tennis','Pool',
        'Laundry · Paid washing machines','Music studio','Roof garden','Parcel lockers','Reading lounge','Wi-Fi €100 / month','Electricity €0 / month',
        'Heating €50 / month','Water €25 / month','Contents insurance €10 / month','TV licence €12.5 / month','Kitchen cleaning','1.5 km · 10 min walk',
        '€100','No Visa No Pay','Room allocation','Guarantor requirement','Replacement key charge','24-hour monitoring'):
        assert expected in body,expected
    updated=client.patch(f"/api/admin/properties/{p['id']}",headers=auth,json={**p,'amenities':['Kitchen cleaning'],'content_overrides':{'property.facts':json.dumps({**fields,'car_parking':'Not Available'})}})
    assert updated.status_code==200,updated.text[:300]
    preview=client.get(f"/api/admin/properties/{p['id']}/latest-preview",headers=auth)
    body=BeautifulSoup(preview.text,'html.parser').get_text(' ',strip=True)
    assert 'Wi-Fi €100 / month' not in body and 'Car parking · Included' not in body


def test_highlight_digit_limits_and_bill_repeater_validation(client):
    import json
    auth=sign_in(client)
    p=draft(client,auth,name='Numeric field validation residence')
    for invalid in ({'year':123},{'year':20200},{'highest_floor':1000},{'total_rooms':1000},
                    {'highest_floor':1.5},{'total_rooms':-1},
                    {'additional_bills':json.dumps([{'name':'TV','amount':-2}])},
                    {'additional_bills':'not json'}):
        response=client.patch(f"/api/admin/properties/{p['id']}",headers=auth,json={**p,'content_overrides':{'property.facts':json.dumps(invalid)}})
        assert response.status_code==422,response.text[:300]
    response=client.patch(f"/api/admin/properties/{p['id']}",headers=auth,json={**p,'content_overrides':{'property.facts':json.dumps({'year':2024,'highest_floor':999,'total_rooms':999,'additional_bills':json.dumps([{'name':'TV','amount':0}])})}})
    assert response.status_code==200,response.text[:300]


def test_monthly_bill_limits_and_all_amenity_preview_groups(client):
    import json
    auth=sign_in(client)
    p=draft(client,auth,name='Monthly amenity preview residence')
    endpoint=f"/api/admin/properties/{p['id']}"
    for values in ({'bill_heating':1000},{'bill_wifi':1000000000},{'laundry_monthly':1000},
                   {'additional_bills':json.dumps([{'name':'TV','amount':1000}])}):
        payload={**p,'content_overrides':{'property.facts':json.dumps(values)}}
        assert client.patch(endpoint,headers=auth,json=payload).status_code==422
        result=client.post(endpoint+'/latest-preview',headers=auth,json=payload)
        assert result.status_code==422,result.text[:300]
    values={'currency':'GBP','highest_floor':1,'total_rooms':9,'bill_heating':5,
            'laundry_monthly':12,'other_special':json.dumps(['Music room']),
            'other_common':json.dumps(['Reading lounge'])}
    payload={**p,'amenities':['Heating'],'content_overrides':{'property.facts':json.dumps(values)}}
    preview=client.post(endpoint+'/latest-preview',headers=auth,json=payload)
    assert preview.status_code==200,preview.text[:300]
    soup=BeautifulSoup(preview.text,'html.parser')
    for category,expected in [('special','Music room'),('common','Reading lounge'),('bills','Heating £5 / month'),('common','Laundry · £12 / month')]:
        assert expected in soup.select_one('.amx-group-'+category).get_text(' ',strip=True)
    bill=soup.select_one('.amx-group-bills .amx-item')
    assert bill.select_one('.ae-amenity-name').get_text(strip=True)=='Heating'
    assert bill.select_one('del').get_text(strip=True)=='£5 / month'
    assert bill.select_one('small').get_text(strip=True)=='Included in rent'
    assert soup.select_one('.ae-amx-category-details[data-amx-category="bills"] del').get_text(strip=True)=='£5 / month'
    assert not soup.select_one('.amx-group-common del'),'Chargeable laundry must not be crossed out'
    response=client.patch(endpoint,headers=auth,json=payload)
    assert response.status_code==200,response.text[:300]
    assert json.loads(response.json()['content_overrides']['property.facts'])['highest_floor']==1


def test_room_facility_groups_and_custom_policy_preview(client):
    import json
    auth=sign_in(client)
    p=draft(client,auth,name='Facility group residence',policies=[{'question':'Custom cancellation terms','answer':'Contact the property directly.','popup':'Additional terms apply.'}])
    endpoint=f"/api/admin/properties/{p['id']}"
    profile={'occupancy':'Entire place','bedroom_count':'2','bed':'Double bed',
             'room_layout':'Multi-bedroom flat','room_grade':'Premium','bathroom_arrangement':'Private separate bathroom','living_access':'Private','cluster_size':'2',
             'bedroom_features':json.dumps(['Wardrobe','Desk']),
             'bathroom_features':json.dumps(['Shower']),
             'kitchen_facilities':json.dumps(['Microwave','Custom cooker']),
             'living_features':json.dumps(['Sofa'])}
    response=client.post(endpoint+'/rooms',headers=auth,json={'name':'Two bedroom apartment','room_type':'Apartment','bathroom':'Private','kitchen':'Private','profile':profile,'parent_edit_version':p['edit_version']})
    assert response.status_code in (200,201),response.text[:300]
    preview=client.get(endpoint+'/latest-preview',headers=auth)
    assert preview.status_code==200,preview.text[:300]
    soup=BeautifulSoup(preview.text,'html.parser')
    data=json.loads(soup.select_one('#aeV2Data').string)
    room=next(x for x in data['rooms'] if x['id']==response.json()['id'])
    for feature in ('Bedrooms: 2','Layout: Multi-bedroom flat','Grade: Premium','Bathroom arrangement: Private separate bathroom','Living area: Private','Residents sharing flat: 2'):
        assert feature in room['features']
    assert {g['title']:g['items'] for g in room['facility_groups']}=={'Bedroom':['Wardrobe','Desk'],'Bathroom facilities':['Shower'],'Kitchen facilities':['Microwave','Custom cooker'],'Living & other facilities':['Sofa']}
    assert 'Custom cancellation terms' in soup.get_text(' ',strip=True)
    assert 'Additional terms apply.' in soup.get_text(' ',strip=True)
    bad=client.post(endpoint+'/rooms',headers=auth,json={'name':'Invalid facility','profile':{'bedroom_features':'not json'}})
    assert bad.status_code==422

def test_researched_room_categories_persist_and_render(client):
    import json
    auth=sign_in(client)
    common={'study_features':json.dumps(['Study desk','Desk lamp']),
            'comfort_features':json.dumps(['Heating']),
            'accessibility_features':json.dumps(['Step-free access']),
            'max_occupancy':'2','wifi_speed':'100','max_size':'22.5',
            'price_basis':'Per person','virtual_tour':'https://example.com/tour',
            'room_photos':json.dumps([{'url':'https://example.com/room.jpg','alt':'Room'}]),
            'floor_plan':'https://example.com/plan.png'}
    examples=[
        ('En suite','Private','Shared',{'kitchen_residents':'6','bed':'Double bed'},'Residents sharing kitchen: 6'),
        ('Shared','Shared','Shared',{'bathroom_residents':'4','toilet_count':'2','in_room_washbasin':'Yes'},'Residents sharing bathroom: 4'),
        ('Studio','Private','Private',{'kitchen_type':'Kitchenette','hob_type':'Induction'},'Kitchen type: Kitchenette'),
        ('Apartment','Private','Private',{'booking_type':'Entire flat','apartment_size':'60.5','bedroom_count':'2','bedrooms':json.dumps([{'name':'Bedroom A','size':'12.5','bed':'Double bed','bathroom':'Private ensuite','facilities':['Wardrobe']},{'name':'Bedroom B','size':'10','bed':'Single bed','bathroom':'Shared','facilities':['Study desk']}])},'Apartment size: 60.5 m²')
    ]
    for category,bath,kitchen,fields,expected in examples:
        p=draft(client,auth,name='Research '+category+' residence')
        endpoint=f"/api/admin/properties/{p['id']}"
        profile={**common,**fields}
        response=client.post(endpoint+'/rooms',headers=auth,json={'name':'Research '+category,'room_type':category,'bathroom':bath,'kitchen':kitchen,'profile':profile,'parent_edit_version':p['edit_version'],'availability':'available','price':500,'price_period':'month','tenancies':[{'weeks':44,'monthly':500,'academic_year':'2026/2027'}]})
        assert response.status_code==201,response.text[:400]
        room_id=response.json()['id']
        preview=client.get(endpoint+'/latest-preview',headers=auth)
        assert preview.status_code==200,preview.text[:400]
        soup=BeautifulSoup(preview.text,'html.parser')
        room=next(x for x in json.loads(soup.select_one('#aeV2Data').string)['rooms'] if x['id']==room_id)
        assert expected in room['features']
        assert 'Wi-Fi speed: 100 Mbps' in room['features']
        assert 'Per person' in room['price']
        assert room['photos'][0]['url']==common['room_photos'].split('"')[3]
        assert room['floor_plan']==common['floor_plan']
        assert room['virtual_tour']==common['virtual_tour']
        groups={g['title']:g['items'] for g in room['facility_groups']}
        assert groups['Study & productivity']==['Study desk','Desk lamp']
        assert groups['Accessibility']==['Step-free access']
        if category=='Apartment':
            assert 'Double bed' in groups['Bedroom A'] and 'Study desk' in groups['Bedroom B']
        assert any('2026/2027' in t and '500' in t for t in room['tenancies'])
        assert 'Wi-Fi speed: 100 Mbps' not in soup.select_one('#roomList .room-facts').get_text(' ',strip=True)
        bad=client.post(endpoint+'/rooms',headers=auth,json={'name':'Invalid','profile':{'bathroom_residents':'123'}})
        assert bad.status_code==422

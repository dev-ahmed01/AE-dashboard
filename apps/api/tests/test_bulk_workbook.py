from datetime import date,timedelta
import io
from openpyxl import load_workbook
from test_flow import client,sign_in
from bulk_workbook import template,prepare
from app import PropertyInput,RoomInput,TenancyInput,BookingOption,slugify
import app as api

def workbook(count=1,broken=False):
    w=load_workbook(io.BytesIO(template()))
    # The template ships a fictional worked example in row 2 of every sheet (see
    # bulk_workbook.template); strip it so these fixtures start from a clean sheet.
    for name in w.sheetnames:
        if name=='Instructions':continue
        ws=w[name]
        while ws.max_row>1:ws.delete_rows(2)
    w['Provider'].append(['provider-a','United Kingdom','GBP','week'])
    start=date(date.today().year+1,9,1)
    for i in range(count):
        pid=f'p-{i}'
        w['Properties'].append([pid,f'Workbook residence {i}','Kingston',None,'15 Test Street','KT1','Kingston University','A furnished student residence with dedicated study space.','Town Centre','All included','No','Yes'])
        w['Rooms'].append([pid,'r-1','Classic studio','Studio',250,None,None,'available',date.today().isoformat(),None,20,'https://example.com/rates','Private','Private',4,1,'No','Wheelchair accessible'])
        w['Tenancies'].append([pid,'r-1','t-1',51,start.isoformat(),(start+timedelta(weeks=51)).isoformat(),250,None,None,'Available'])
        w['Booking options'].append([pid,'r-1','t-1',4,'uk_required','postgraduate','mixed',True])
        w['Amenities'].append([pid,'Gym'])
        w['Gallery'].append([pid,'https://example.com/room.jpg','Room','Rooms','large'])
    if broken:w['Amenities'].append(['missing','Gym'])
    out=io.BytesIO();w.save(out);return out.getvalue()

def upload(client,auth,raw,preview=True,digest=''):
    return client.post('/api/admin/listing-imports/workbook',headers=auth,
        files={'file':('import.xlsx',raw,'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
        data={'preview':str(preview).lower(),'validation_digest':digest})

def test_workbook_import_is_atomic_idempotent_and_uses_published_filters(client):
    a=sign_in(client);raw=workbook()
    assert client.get('/api/admin/listing-imports/template').status_code==401
    assert client.get('/api/admin/listing-imports/template',headers=a).status_code==200
    preview=upload(client,a,raw).json()
    assert preview['count']==1 and not preview['errors'] and not preview['created'],preview
    assert client.get('/api/admin/properties',headers=a).json()==[]
    assert upload(client,a,raw,False,'incorrect').status_code==409
    result=upload(client,a,raw,False,preview['validation_digest'])
    assert result.status_code==200,result.text
    data=result.json();assert data['created'] and len(data['rows'])==1,data
    pid=data['rows'][0]['id']
    again=upload(client,a,raw,False,preview['validation_digest']).json()
    assert again['duplicate'] and again['batch_id']==data['batch_id']
    assert client.post('/api/listing-search',json={'instalments':4}).json()['total']==0
    p=client.get('/api/admin/properties',headers=a).json()[0]
    assert p['rooms'][0]['tenancies'][0]['booking_options'][0]['instalments']==4
    assert client.post(f'/api/admin/properties/{pid}/publish',headers=a).status_code==200
    assert client.post('/api/listing-search',json={'instalments':4,'guarantor':'uk_required','amenities':['Gym'],'accessibility':['Wheelchair accessible']}).json()['total']==1
    assert client.post('/api/admin/listing-imports/'+data['batch_id']+'/rollback',headers=a).status_code==409
    assert client.get('/api/admin/listing-imports',headers=a).json()[0]['count']==1
    assert client.get('/api/admin/listing-imports/'+data['batch_id'],headers=a).json()['rows'][0]['id']==pid

def test_invalid_workbook_never_creates_partial_batch(client):
    a=sign_in(client);raw=workbook(broken=True)
    preview=upload(client,a,raw).json()
    assert preview['errors'][0]['sheet']=='Amenities'
    commit=upload(client,a,raw,False,preview['validation_digest']).json()
    assert not commit['created'] and commit['errors']
    assert client.get('/api/admin/properties',headers=a).json()==[]
    assert client.get('/api/admin/listing-imports',headers=a).json()==[]

def test_1000_property_workbook_validates_all_links():
    provider,records,errors,invalid_pids=prepare(workbook(1000),PropertyInput,RoomInput,TenancyInput,BookingOption,slugify)
    assert provider=='provider-a' and len(records)==1000 and not errors,errors[:5]
    assert sum(len(p['rooms']) for p in records.values())==1000
    assert records['p-999']['rooms'][0]['tenancies'][0]['booking_options'][0]['instalments']==4


def test_untouched_batch_rollback_removes_drafts_and_preserves_receipt(client):
    a=sign_in(client);raw=workbook(2)
    preview=upload(client,a,raw).json()
    result=upload(client,a,raw,False,preview['validation_digest']).json()
    assert result['created'],result
    path='/api/admin/listing-imports/'+result['batch_id']
    rollback=client.post(path+'/rollback',headers=a)
    assert rollback.status_code==200,rollback.text
    assert client.get('/api/admin/properties',headers=a).json()==[]
    assert client.get(path,headers=a).json()['status']=='rolled_back'
    assert upload(client,a,raw).json()['status']=='rolled_back'

def test_formula_rejected_before_creation(client):
    a=sign_in(client)
    w=load_workbook(io.BytesIO(workbook()))
    w['Properties']['B2']='=1+1'
    out=io.BytesIO();w.save(out)
    result=upload(client,a,out.getvalue())
    assert result.status_code==422 and 'formulas' in result.json()['detail']
    assert client.get('/api/admin/properties',headers=a).json()==[]

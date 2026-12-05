from datetime import date,timedelta
import io
from openpyxl import load_workbook
from test_flow import client,sign_in
from test_bulk_workbook import workbook,upload

def setup_inventory(client,a):
    raw=workbook(2)
    preview=upload(client,a,raw).json()
    result=upload(client,a,raw,False,preview['validation_digest']).json()
    assert result['created'],result
    for row in result['rows']:
        assert client.post(f"/api/admin/properties/{row['id']}/publish",headers=a).status_code==200
    res=client.get('/api/admin/inventory-updates/template?provider_id=provider-a',headers=a)
    assert res.status_code==200,res.text
    return result,load_workbook(io.BytesIO(res.content))

def send(client,a,w,preview=True,digest=''):
    out=io.BytesIO();w.save(out)
    return send_bytes(client,a,out.getvalue(),preview,digest)

def send_bytes(client,a,raw,preview=True,digest=''):
    return client.post('/api/admin/inventory-updates/workbook',headers=a,
        files={'file':('update.xlsx',raw,'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')},
        data={'preview':str(preview).lower(),'validation_digest':digest})

def raw_bytes(w):
    out=io.BytesIO();w.save(out);return out.getvalue()

def test_update_preview_apply_publication_and_duplicate(client):
    a=sign_in(client);batch,w=setup_inventory(client,a)
    assert client.get('/api/admin/inventory-updates/providers',headers=a).json()==[{'provider_id':'provider-a','properties':2}]
    assert send(client,a,w).json()['room_count']==0
    # Existing explicit tenancy prices would otherwise remain unchanged.
    ws=w['Rooms'];ws['E2']=300;ws['I2']=date.today().isoformat();ws['L2']='replace'
    start=date(date.today().year+1,9,1)
    w['Tenancies'].append([ws['A2'].value,ws['B2'].value,'replacement',51,start.isoformat(),(start+timedelta(weeks=51)).isoformat(),300,None,None,'Available'])
    w['Booking options'].append([ws['A2'].value,ws['B2'].value,'replacement',4,'uk_required','postgraduate','mixed',True])
    raw=raw_bytes(w)
    check=send_bytes(client,a,raw).json()
    assert not check['errors'] and check['room_count']==1,check
    assert client.post('/api/listing-search',json={'budget':250}).json()['total']==2
    applied=send_bytes(client,a,raw,False,check['validation_digest']).json()
    assert applied['applied'],applied
    assert client.post('/api/listing-search',json={'budget':250}).json()['total']==2
    assert send_bytes(client,a,raw,False,check['validation_digest']).json()['duplicate']
    pid=batch['rows'][0]['id']
    assert client.post(f'/api/admin/properties/{pid}/publish',headers=a).status_code==200
    assert client.post('/api/listing-search',json={'budget':250}).json()['total']==1
    receipt=client.get('/api/admin/inventory-updates/'+applied['batch_id'],headers=a).json()
    assert receipt['rows'][0]['changes']['price']['before']==250
    assert float(receipt['rows'][0]['changes']['price']['after'])==300

def test_withdrawal_is_immediate_and_conflicts_atomic(client):
    a=sign_in(client);batch,w=setup_inventory(client,a)
    ws=w['Rooms'];ws['H2']='unavailable';ws['H3']='enquire';ws['C3']=999
    invalid_raw=raw_bytes(w)
    invalid=send_bytes(client,a,invalid_raw).json()
    assert invalid['errors']
    assert not send_bytes(client,a,invalid_raw,False,invalid['validation_digest']).json()['applied']
    assert client.post('/api/listing-search',json={'budget':250}).json()['total']==2
    ws['C3']=ws['C2'].value;ws['H3']=None
    raw=raw_bytes(w)
    preview=send_bytes(client,a,raw).json()
    assert not preview['errors'],preview
    assert preview['rows'][0]['immediate_withdrawal']
    assert send_bytes(client,a,raw,False,preview['validation_digest']).json()['applied']
    assert client.post('/api/listing-search',json={'budget':250}).json()['total']==1
    # A stale version cannot apply another update.
    ws['H2']='available'
    stale=send(client,a,w).json()
    assert stale['errors'] and 'changed' in stale['errors'][0]['message'].lower()

def test_wrong_provider_room_reference_rejected(client):
    a=sign_in(client);batch,w=setup_inventory(client,a)
    ws=w['Rooms'];ws['B2']=ws['B3'].value;ws['H2']='unavailable'
    data=send(client,a,w).json()
    assert data['errors'] and not data['applied']
    assert client.post('/api/listing-search',json={'budget':250}).json()['total']==2


def test_inventory_workbook_scale_1000_properties():
    from inventory_workbook import template,parse
    from app import RoomInput,TenancyInput,BookingOption
    records=[dict(property_id=f'p-{i}',accom_room_id=i+1,property_version=1,room_version=1,price=275,rate_checked_at=date.today().isoformat()) for i in range(1000)]
    provider,updates,errors=parse(template('provider-a',records),RoomInput,TenancyInput,BookingOption)
    assert provider=='provider-a' and len(updates)==1000 and not errors,errors[:5]

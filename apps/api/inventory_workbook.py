"""Offline inventory maintenance. Explicit patch rows; omission never deletes stock."""
import io
import json
from datetime import date
from openpyxl import Workbook
from pydantic import ValidationError
import bulk_workbook

SCHEMAS={
 'Provider':('provider_id',),
 'Current inventory':('property_id','accom_room_id','property_name','room_name','current_price','current_currency','current_period','current_availability','current_checked'),
 'Rooms':('property_id','accom_room_id','property_version','room_version','price','currency','price_period','availability','rate_checked_at','available_from','source_url','tenancy_action'),
 'Tenancies':('property_id','accom_room_id','tenancy_id','weeks','start','end','weekly','monthly','academic_year','availability'),
 'Booking options':('property_id','accom_room_id','tenancy_id','instalments','guarantor','student_types','sharing','group_booking'),
}

def template(provider='',records=()):
    w=Workbook();w.remove(w.active)
    guide=w.create_sheet('Instructions')
    for line in (
        'Accom offline inventory updates — version 1',
        'Export the current provider inventory from the dashboard. Keep Accom room IDs and both edit versions unchanged.',
        'Rooms: blank cells mean no change. To clear price, available_from or rate_checked_at explicitly enter CLEAR.',
        'Availability: available / enquire / unavailable. Withdrawals take effect immediately after applying; new rates and reactivation require normal property publication.',
        'tenancy_action: keep (default), replace (complete list including booking options), or clear (explicitly remove all plans).',
        'Omitted rooms and properties remain unchanged. No new rooms or properties are created by this workbook.',
        'Dates YYYY-MM-DD. Use confirmed values and evidence URLs. No formulas, macros or external links.',
        'Admin applies updates after preview. Existing draft changes and stale edit versions block the entire batch.',
        'Current inventory is read-only reference data. Edit only the Rooms, Tenancies and Booking options sheets. Maximum 1,000 properties and 30,000 data rows.'
    ):guide.append([line])
    guide.column_dimensions['A'].width=115
    for name,columns in SCHEMAS.items():
        ws=w.create_sheet(name);ws.append(columns);ws.freeze_panes='A2'
        for cell in ws[1]:cell.font=__import__('openpyxl').styles.Font(bold=True)
        for cell in ws[1]:ws.column_dimensions[cell.column_letter].width=23
    if provider:w['Provider'].append([provider])
    for record in records:
        w['Rooms'].append([record.get(k) for k in SCHEMAS['Rooms']])
        w['Current inventory'].append([record.get(k) for k in SCHEMAS['Current inventory']])
    # Text is literal, including values beginning with spreadsheet formula markers.
    for ws in w:
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value,str):cell.data_type='s'
    out=io.BytesIO();w.save(out);return out.getvalue()

def parse(raw,RoomInput,TenancyInput,BookingOption):
    rows=bulk_workbook.read(raw,schemas=SCHEMAS,required={'Provider','Rooms'})
    if len(rows['Provider'])!=1:raise ValueError('Provider requires exactly one row.')
    provider=rows['Provider'][0][1].get('provider_id')
    if not isinstance(provider,str) or not bulk_workbook.ID.fullmatch(provider):raise ValueError('Invalid provider ID.')
    updates={};plans={};errors=[]
    def bad(sheet,n,e):
        if len(errors)<200:errors.append(dict(sheet=sheet,row=n,message=str(e)[:500]))
    def parent(v):
        pid=v.pop('property_id',None);rid=v.pop('accom_room_id',None)
        if not isinstance(pid,str) or not bulk_workbook.ID.fullmatch(pid):raise ValueError('Invalid property_id.')
        if isinstance(rid,bool) or not isinstance(rid,int) or rid<1:raise ValueError('Accom room ID must be a positive integer.')
        return (pid,rid)
    for n,row in rows['Rooms']:
        try:
            v=dict(row);ids=parent(v)
            if ids in updates:raise ValueError('Duplicate room update.')
            pv=v.pop('property_version',None);rv=v.pop('room_version',None)
            if any(isinstance(x,bool) or not isinstance(x,int) or x<1 for x in (pv,rv)):raise ValueError('Both edit versions are required.')
            action=v.pop('tenancy_action','keep')
            if action not in ('keep','replace','clear'):raise ValueError('Invalid tenancy_action.')
            for k in ('price','available_from','rate_checked_at'):
                if v.get(k)=='CLEAR':v[k]=None
            if 'price' in v and v['price'] is not None:
                if isinstance(v['price'],bool) or float(v['price'])>1000000:raise ValueError('Invalid price.')
            if 'source_url' in v and not str(v['source_url']).startswith('https://'):raise ValueError('Use HTTPS source evidence.')
            if 'rate_checked_at' in v and v['rate_checked_at'] is not None and date.fromisoformat(str(v['rate_checked_at']))>date.today():raise ValueError('Rate check cannot be in the future.')
            if 'price' in v and v['price'] is not None and not v.get('rate_checked_at'):raise ValueError('A new rate requires a checked date.')
            model=RoomInput(name='Inventory update',**v)
            patch=model.model_dump(mode='json',include=set(v))
            updates[ids]=dict(row=n,property_version=pv,room_version=rv,patch=patch,action=action,tenancies=[])
        except (ValueError,TypeError,ValidationError) as e:bad('Rooms',n,e)
    if not updates:raise ValueError('Add at least one valid room update.')
    if len({pid for pid,rid in updates})>1000:raise ValueError('Maximum 1,000 properties.')
    for n,row in rows['Tenancies']:
        try:
            v=dict(row);ids=parent(v);tid=v.pop('tenancy_id',None)
            if not isinstance(tid,str) or not bulk_workbook.ID.fullmatch(tid):raise ValueError('Invalid tenancy ID.')
            if ids not in updates or updates[ids]['action']!='replace':raise ValueError('Tenancy requires a room update with replace action.')
            if (*ids,tid) in plans:raise ValueError('Duplicate tenancy ID.')
            model=TenancyInput(**v,illustrative=False)
            if model.start:date.fromisoformat(model.start)
            if model.end:date.fromisoformat(model.end)
            if model.start and model.end:
                days=(date.fromisoformat(model.end)-date.fromisoformat(model.start)).days
                if days<=0 or (model.weeks and days!=model.weeks*7):raise ValueError('Invalid tenancy dates or duration.')
            if any(x is not None and x>1000000 for x in (model.weekly,model.monthly)):raise ValueError('Rate exceeds allowed range.')
            values=updates[ids]['tenancies']
            if len(values)>=12:raise ValueError('Maximum 12 tenancies per room.')
            plans[(*ids,tid)]=model.model_dump(mode='json');values.append(plans[(*ids,tid)])
        except (ValueError,TypeError,ValidationError) as e:bad('Tenancies',n,e)
    for n,row in rows['Booking options']:
        try:
            v=dict(row);ids=parent(v);tid=v.pop('tenancy_id',None)
            if (*ids,tid) not in plans:raise ValueError('Unknown replacement tenancy.')
            if 'student_types' in v:v['student_types']=[x.strip() for x in v['student_types'].split(';') if x.strip()]
            options=plans[(*ids,tid)]['booking_options']
            if len(options)>=20:raise ValueError('Maximum 20 booking options.')
            options.append(BookingOption(**v).model_dump(mode='json'))
        except (ValueError,TypeError,AttributeError,ValidationError) as e:bad('Booking options',n,e)
    for r in updates.values():
        if r['action']=='replace' and not r['tenancies']:bad('Rooms',r['row'],'Replace requires at least one tenancy; use clear to remove plans.')
        if r['action']!='keep' and r['tenancies'] and not r['patch'].get('rate_checked_at'):bad('Rooms',r['row'],'Replacement tenancies require a checked rate date.')
    return provider.casefold(),updates,errors

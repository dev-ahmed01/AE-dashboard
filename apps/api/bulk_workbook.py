"""Deterministic, bounded workbook ingestion. No network, AI or external keys."""
import io, zipfile, re
from datetime import datetime,date,timedelta
from collections import defaultdict
from openpyxl import Workbook, load_workbook
from pydantic import ValidationError
from catalogue_vocabulary import key, room_type
from property_facts import PropertyFacts, RoomFacts
import json

SCHEMAS={
 'Provider':('provider_id','default_country','default_currency','default_price_period'),
 'Properties':('property_id','name','city','country','address','postcode','university','description','locality','bills','pets','guests','slug'),
 'Rooms':('property_id','room_id','name','room_type','price','currency','price_period','availability','rate_checked_at','available_from','size_sqm','source_url','bathroom','kitchen','cluster_size','max_occupancy','dual_occupancy','accessibility_features'),
 'Tenancies':('property_id','room_id','tenancy_id','weeks','start','end','weekly','monthly','academic_year','availability'),
 'Booking options':('property_id','room_id','tenancy_id','instalments','guarantor','student_types','sharing','group_booking'),
 'Amenities':('property_id','name'),
 'Gallery':('property_id','url','alt','category','layout'),
 'Landmarks':('property_id','name','category','distance','detail','directions_url','commute_mode','commute_minutes','commute_checked_at','commute_source_url'),
 'Policies':('property_id','kind','question','answer'),
}
LIMIT=1000
MAX_ROWS=30000
MAX_BYTES=8*1024*1024
ID=re.compile(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$')
class WorkbookError(ValueError):pass

def _normalize_header(value):
    """Case/punctuation-insensitive form used only to line up a column name with a schema field."""
    return re.sub(r'[^a-z0-9]+','_',str(value or '').strip().lower()).strip('_')

# Explicit, reviewed synonyms only — the same no-fuzzy-matching philosophy as
# catalogue_vocabulary.py. A column that isn't an exact or listed-alias match
# is left unmapped for the caller to assign by hand.
FIELD_ALIASES={
 'property_id':{'id','provider_property_id','property_ref','provider_id'},
 'room_id':{'id','room_ref'},
 'tenancy_id':{'id','tenancy_ref'},
 'name':{'property_name','title','listing_name','room_name'},
 'postcode':{'postal_code','zip','zip_code'},
 'university':{'institution','uni'},
 'available_from':{'move_in','move_in_date'},
 'rate_checked_at':{'checked_at','rate_checked','price_checked_at'},
 'commute_checked_at':{'checked_at','commute_checked'},
 'commute_source_url':{'evidence_url','source_url'},
 'source_url':{'rate_url','listing_url','evidence_url'},
 'size_sqm':{'size','sqm','room_size'},
 'weekly':{'weekly_rate','weekly_price'},
 'monthly':{'monthly_rate','monthly_price'},
 'student_types':{'student_type'},
 'accessibility_features':{'accessibility','access_features'},
 'cluster_size':{'cluster'},
 'max_occupancy':{'occupancy','max_guests'},
 'directions_url':{'route_url'},
 'distance':{'detail_distance'},
}

def _safe_load(data):
    if not data or len(data)>MAX_BYTES:raise WorkbookError('Workbook must be 8 MB or smaller.')
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            entries=z.infolist()
            if len(entries)>1000 or sum(e.file_size for e in entries)>64*1024*1024:raise WorkbookError('Workbook expands beyond the allowed size.')
            if any(e.flag_bits&1 or e.filename.lower().endswith('vbaproject.bin') or 'externallinks/' in e.filename.lower() for e in entries):raise WorkbookError('Macros, encrypted entries and external links are not supported.')
        return load_workbook(io.BytesIO(data),read_only=True,data_only=False,keep_links=False)
    except WorkbookError:raise
    except Exception as e:raise WorkbookError('Invalid XLSX workbook.') from e

def detect_mapping(data,schemas=None):
    """Propose a header→field mapping for an uploaded workbook that doesn't match the
    template exactly. Never raises on a header mismatch — that's the point of this step;
    it only raises for a genuinely unreadable/unsafe file or an unknown sheet name."""
    schemas=SCHEMAS if schemas is None else schemas
    w=_safe_load(data)
    try:
        if set(w.sheetnames)-set(schemas)-{'Instructions'}:raise WorkbookError('Use the supplied workbook sheets.')
        proposal={};fields={};exact=True
        for name,columns in schemas.items():
            if name not in w.sheetnames:continue
            fields[name]=list(columns)
            ws=w[name]
            header=next(ws.iter_rows(max_row=1),())
            headers=[c.value for c in header if c.value not in (None,'')]
            if tuple(c.value for c in header)==columns:
                proposal[name]={h:h for h in headers};continue
            exact=False
            used=set();sheet_map={}
            for h in headers:
                norm=_normalize_header(h)
                field=None
                if h in columns:
                    field=h
                else:
                    for col in columns:
                        if col in used:continue
                        if _normalize_header(col)==norm or norm in FIELD_ALIASES.get(col,()):field=col;break
                if field:used.add(field)
                sheet_map[h]=field
            proposal[name]=sheet_map
        return {'exact':exact,'mapping':proposal,'fields':fields}
    finally:w.close()

def _example_rows():
    """One realistic, clearly-fictional, cross-linked example row per data sheet."""
    start=date(date.today().year+1,9,1);end=start+timedelta(weeks=51);checked=date.today().isoformat()
    return {
     'Provider':[('example-provider','United Kingdom','GBP','week')],
     'Properties':[('example-1','Sunrise Court (fictional example)','Manchester','United Kingdom','1 Example Street','M1 1AA','University of Manchester','A fictional, furnished student residence shown only to illustrate the expected columns — delete this row before importing real data.','Town Centre','All included','No','Yes','sunrise-court-example')],
     'Rooms':[('example-1','studio-1','Example studio','Studio',245,'GBP','week','available',checked,start.isoformat(),22,'https://example.com/example-rates','Private','Private',4,1,'No','Wheelchair accessible')],
     'Tenancies':[('example-1','studio-1','tenancy-1',51,start.isoformat(),end.isoformat(),245,None,None,'Available')],
     'Booking options':[('example-1','studio-1','tenancy-1',4,'uk_required','undergraduate','mixed',False)],
     'Amenities':[('example-1','On-site gym')],
     'Gallery':[('example-1','https://example.com/example-room.jpg','Example studio bedroom','Rooms','large')],
     'Landmarks':[('example-1','Example Rail Station','Transport',0.6,'5 minute walk to the city centre.','https://example.com/example-directions','walk',6,checked,'https://example.com/example-commute-evidence')],
     'Policies':[('example-1','rules','Are pets allowed?','No pets are permitted, in line with this fictional example policy.')],
    }

def template():
    w=Workbook();w.remove(w.active)
    guide=w.create_sheet('Instructions')
    for line in [
        'Accom bulk onboarding — version 1',
        'Copy this workbook for each provider. Use stable provider and property IDs as text; do not change them between batches.',
        'Row 2 of every sheet below is a fictional worked example (property_id "example-1", provider_id "example-provider") showing one correctly linked property end to end. Delete these example rows before importing real data.',
        'Provider: exactly one data row; defaults apply only to country, currency and price period.',
        'Properties: one row per accommodation; property_id, name and city required.',
        'Rooms, Tenancies, Booking options: link by exact parent IDs. IDs are case-sensitive.',
        'Room type: En suite / Non en suite / Studio / Flat. Room availability: available / enquire / unavailable.',
        'Room facts: cluster_size and max_occupancy are integer counts; dual_occupancy is Yes/No; accessibility_features are exact semicolon-separated labels.',
        'Tenancy availability: Available only when confirmed. Dates: YYYY-MM-DD. Never enter fabricated rates or dates.',
        'Booking options: one row per confirmed combination. Student types: undergraduate;postgraduate;mature;exchange.',
        'Guarantor: no_uk_required / international_accepted / uk_required. Sharing: female_only / male_only / mixed.',
        'Boolean values: true / false or blank. Bills: All included / Some included / Not included. Pets and guests: Yes / No.',
        'Gallery: approved HTTPS image URLs only; layout large or regular. No images are downloaded during import.',
        'Landmarks: mode walk / cycle / transit; measured minutes, checked date and HTTPS route evidence required for commute filtering.',
        'Policies: kind rules or payments. Existing property IDs, names and slugs cannot be imported again as new drafts.',
        'Maximum 1,000 properties and 30,000 data rows per workbook. Validate before import. All rows create drafts only.',
        'No formulas, macros, external links, or merged data cells. Leave unconfirmed fields empty.',
        'If your own spreadsheet uses different column headers, upload it anyway — the import screen will propose a mapping from your headers to these columns for you to confirm before anything is validated.'
    ]:guide.append([line])
    guide.column_dimensions['A'].width=110
    examples=_example_rows()
    for name,columns in SCHEMAS.items():
        ws=w.create_sheet(name);ws.append(columns)
        for row in examples.get(name,()):ws.append(row)
        ws.freeze_panes='A2'
        for cell in ws[1]:cell.font=__import__('openpyxl').styles.Font(bold=True)
        for col in ws.columns:ws.column_dimensions[col[0].column_letter].width=23
    out=io.BytesIO();w.save(out);return out.getvalue()

def read(data,schemas=None,required=None,mapping=None):
    schemas=SCHEMAS if schemas is None else schemas
    required={'Provider','Properties'} if required is None else required
    w=_safe_load(data)
    try:
        if set(w.sheetnames)-set(schemas)-{'Instructions'} or not required<=set(w.sheetnames):raise WorkbookError('Use the supplied workbook sheets.')
        out={name:[] for name in schemas};total=0
        for name,columns in schemas.items():
            if name not in w.sheetnames:continue
            ws=w[name]
            if ws.max_row and ws.max_row>MAX_ROWS+1:raise WorkbookError(name+': too many rows.')
            sheet_mapping=mapping.get(name) if mapping else None
            if sheet_mapping is None:
                if ws.max_column and ws.max_column>len(columns):raise WorkbookError(name+': unexpected columns.')
                rows=ws.iter_rows(max_col=len(columns))
                header=next(rows,())
                if tuple(c.value for c in header)!=columns:raise WorkbookError(name+': header must match template exactly.')
                fields=columns
            else:
                width=max(len(columns)*2,len(columns)+10)
                if ws.max_column and ws.max_column>width:raise WorkbookError(name+': unexpected columns.')
                rows=ws.iter_rows(max_col=ws.max_column or len(columns))
                header=next(rows,())
                header_values=[c.value for c in header]
                fields=[sheet_mapping.get(h) for h in header_values]
                mapped=[f for f in fields if f]
                if any(f not in columns for f in mapped):raise WorkbookError(name+': mapping references an unknown column.')
                if len(mapped)!=len(set(mapped)):raise WorkbookError(name+': mapping assigns the same column to more than one source header.')
            for number,cells in enumerate(rows,2):
                if number>MAX_ROWS+1:raise WorkbookError(name+': too many rows.')
                row={}
                for field,cell in zip(fields,cells):
                    if field is None:continue
                    value=cell.value
                    if cell.data_type in ('f','e'):raise WorkbookError(f'{name} row {number}: formulas and error cells are not allowed.')
                    if value is None:continue
                    if isinstance(value,datetime):value=value.date().isoformat()
                    if isinstance(value,str):value=value.strip()
                    if value=='':continue
                    if isinstance(value,str) and len(value)>10000:raise WorkbookError(f'{name} row {number}: cell too long.')
                    row[field]=value
                if row:
                    total+=1
                    if total>MAX_ROWS:raise WorkbookError('Maximum 30,000 data rows.')
                    out[name].append((number,row))
        return out
    finally:w.close()

def prepare(data,PropertyInput,RoomInput,TenancyInput,BookingOption,slugify,mapping=None):
    rows=read(data,mapping=mapping);errors=[];properties={};rooms={};tenancies={};invalid_pids=set()
    def bad(sheet,n,msg):
        if len(errors)<200:errors.append({'sheet':sheet,'row':n,'message':str(msg)[:500]})
    def require_id(v):
        if not isinstance(v,str) or not ID.fullmatch(v):raise ValueError('IDs must be text, 1–80 letters, digits, dots, underscores or hyphens.')
        return v
    def string(v):
        if not isinstance(v,str):raise ValueError('Expected text; format identifiers and postcodes as text.')
        return v
    def checked(sheet,n,fn,pid=None):
        before=len(errors)
        try:fn()
        except (ValueError,TypeError,KeyError,ValidationError) as e:bad(sheet,n,e)
        # A child row (room/tenancy/booking option/amenity/gallery/landmark/policy) that
        # fails validation must not leave its already-added parent property looking
        # "fully valid" — otherwise an opt-in partial import would silently commit that
        # property without the rejected row. Properties-sheet errors need no such
        # tracking: a property that fails its own row is never added to `properties`.
        if len(errors)>before and pid in properties:invalid_pids.add(pid)
    if len(rows['Provider'])!=1:raise WorkbookError('Provider requires exactly one row.')
    provider=rows['Provider'][0][1];provider_id=require_id(provider.get('provider_id'))
    country=provider.get('default_country','United Kingdom');currency=provider.get('default_currency','GBP');period=provider.get('default_price_period','week')
    if not isinstance(country,str) or len(country)>90 or not isinstance(currency,str) or not re.fullmatch('[A-Z]{3}',currency) or period not in ('week','month'):raise WorkbookError('Invalid provider defaults.')
    if not 1<=len(rows['Properties'])<=LIMIT:raise WorkbookError('Import 1–1,000 properties per workbook.')
    for n,row in rows['Properties']:
        def add():
            v=dict(row);pid=require_id(v.pop('property_id',None))
            if pid in properties:raise ValueError('Duplicate property_id.')
            f={k:v.pop(k) for k in ('locality','bills','pets','guests') if k in v}
            v.setdefault('country',country)
            for k in ('name','city','country','address','postcode','university','description','slug'):
                if k in v:string(v[k])
            if len(v.get('city',''))<2:raise ValueError('City is required.')
            for field,limit in (('country',90),('postcode',30),('university',180),('address',500),('slug',220)):
                if len(v.get(field,''))>limit:raise ValueError(field+' exceeds allowed length.')
            v['slug']=slugify(v.get('slug') or v.get('name','')+' '+v['city'])[:220]
            if not v['slug']:raise ValueError('Invalid slug.')
            v['content_overrides']={'property.facts':PropertyFacts(**f).model_dump_json(exclude_defaults=True),'listing.clean_start':'1'}
            v.update(published=False,is_demo=False,noindex=True)
            properties[pid]={'row':n,'values':PropertyInput(**v).model_dump(mode='json'),'rooms':[]}
        checked('Properties',n,add)
    for n,row in rows['Rooms']:
        def add():
            v=dict(row);pid=require_id(v.pop('property_id',None));rid=require_id(v.pop('room_id',None))
            if pid not in properties:raise ValueError('Unknown property_id.')
            if (pid,rid) in rooms:raise ValueError('Duplicate room_id within property.')
            typ=room_type(v.get('room_type'))
            if not typ:raise ValueError('Unknown room type.')
            v['room_type']={'en_suite':'En suite','non_en_suite':'Shared','studio':'Studio','flat':'Apartment'}[typ]
            v.setdefault('currency',currency);v.setdefault('price_period',period)
            profile={k:v.pop(k) for k in ('cluster_size','max_occupancy','dual_occupancy','accessibility_features') if k in v}
            for k in ('cluster_size','max_occupancy'):
                if k in profile:profile[k]=str(profile[k])
            if 'accessibility_features' in profile:profile['accessibility_features']=json.dumps([x.strip() for x in string(profile['accessibility_features']).split(';') if x.strip()])
            if profile:v['profile']=RoomFacts(**profile)
            if len(v.get('bathroom',''))>70 or len(v.get('kitchen',''))>70:raise ValueError('Bathroom or kitchen label too long.')
            model=RoomInput(**v)
            if model.price is not None and model.price>1000000:raise ValueError('Rate exceeds allowed range.')
            if model.size_sqm is not None and model.size_sqm>10000:raise ValueError('Room size exceeds allowed range.')
            rooms[(pid,rid)]={'row':n,'values':model.model_dump(mode='json'),'tenancies':[]}
            properties[pid]['rooms'].append(rooms[(pid,rid)])
        checked('Rooms',n,add,pid=row.get('property_id'))
    for n,row in rows['Tenancies']:
        def add():
            v=dict(row);pid=require_id(v.pop('property_id',None));rid=require_id(v.pop('room_id',None));tid=require_id(v.pop('tenancy_id',None))
            if (pid,rid) not in rooms:raise ValueError('Unknown room reference.')
            if (pid,rid,tid) in tenancies:raise ValueError('Duplicate tenancy_id.')
            v['illustrative']=False
            model=TenancyInput(**v)
            for field in ('start','end'):
                value=getattr(model,field)
                if value:date.fromisoformat(value)
            if model.start and model.end:
                days=(date.fromisoformat(model.end)-date.fromisoformat(model.start)).days
                if days<=0:raise ValueError('Move-out must follow move-in.')
                if model.weeks and days!=model.weeks*7:raise ValueError('Tenancy weeks do not match move-in and move-out dates.')
            if any(rate is not None and rate>1000000 for rate in (model.weekly,model.monthly)):raise ValueError('Rate exceeds allowed range.')
            if len(rooms[(pid,rid)]['tenancies'])>=12:raise ValueError('Maximum 12 tenancies per room.')
            tenancies[(pid,rid,tid)]=model.model_dump(mode='json')
            rooms[(pid,rid)]['tenancies'].append(tenancies[(pid,rid,tid)])
        checked('Tenancies',n,add,pid=row.get('property_id'))
    for n,row in rows['Booking options']:
        def add():
            v=dict(row);ids=tuple(require_id(v.pop(k,None)) for k in ('property_id','room_id','tenancy_id'))
            if ids not in tenancies:raise ValueError('Unknown tenancy reference.')
            if 'student_types' in v:v['student_types']=[x.strip() for x in string(v['student_types']).split(';') if x.strip()]
            opts=tenancies[ids]['booking_options']
            if len(opts)>=20:raise ValueError('Maximum 20 booking options per tenancy.')
            opts.append(BookingOption(**v).model_dump(mode='json'))
        checked('Booking options',n,add,pid=row.get('property_id'))
    for sheet,target in [('Amenities','amenities'),('Gallery','gallery'),('Landmarks','landmarks'),('Policies','policies')]:
        for n,row in rows[sheet]:
            def add():
                v=dict(row);pid=require_id(v.pop('property_id',None))
                if pid not in properties:raise ValueError('Unknown property_id.')
                dest=properties[pid]['values'];field=target
                if sheet=='Amenities':
                    value=string(v['name'])
                    if len(value)>120:raise ValueError('Amenity label too long.')
                elif sheet=='Policies':
                    kind=v.pop('kind',None)
                    if kind not in ('rules','payments'):raise ValueError('Policy kind must be rules or payments.')
                    field='policies' if kind=='rules' else 'payment_policies';value=v
                else:
                    if sheet=='Gallery' and not str(v.get('url','')).startswith('https://'):raise ValueError('Use an approved HTTPS image URL.')
                    value=v
                if len(dest[field])>=100:raise ValueError('Maximum 100 entries per property and section.')
                # Reuse the exact existing editor validators; errors point to this row.
                test=PropertyInput(**{**dest,field:[*dest[field],value]})
                dest[field]=test.model_dump(mode='json')[field]
            checked(sheet,n,add,pid=row.get('property_id'))
    for pid,p in properties.items():
        if len(p['rooms'])>100:bad('Properties',p['row'],'Maximum 100 rooms per property.');invalid_pids.add(pid)
    return provider_id,properties,errors,invalid_pids

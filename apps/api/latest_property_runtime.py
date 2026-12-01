"""Latest listing design, rendered exclusively from CMS facts; staged rollout."""
from pathlib import Path
from functools import lru_cache
from datetime import date,timedelta
from decimal import Decimal
from urllib.parse import quote, urljoin
import json,re
from copy import deepcopy
from listing_icons import icon,workbook_amenity_records
from bs4 import BeautifulSoup
from page_content import IMAGE_URL,LINK_URL,apply_overrides,apply_visual_styles
from custom_canvas import render_blocks
from native_layout import apply_layout
from location_binding import property_address,map_search,map_directions
from pricing_binding import effective_room_rate,starting_rate,contract_total
from property_facts import facts as read_property_facts, room_facts, property_stats, structured_offers, structured_policies, gbp, cashback

@lru_cache(maxsize=1)
def source():
    return (Path(__file__).with_name('cms_references')/'property-reference-20261129.html').read_text(encoding='utf-8')

def put(soup,selector,value):
    el=soup.select_one(selector)
    if el is not None:el.clear();el.append(str(value))
    return el

def node(soup,parent,tag,text=None,**attrs):
    el=soup.new_tag(tag,attrs=attrs)
    if text is not None:el.string=str(text)
    parent.append(el)
    return el

def image(soup,parent,record,**attrs):
    url=str(record.get('url') or '')
    if IMAGE_URL.fullmatch(url):
        return node(soup,parent,'img',src=url,alt=record.get('alt') or 'Accommodation photo',loading='lazy',**attrs)

def rate(amount,currency='GBP',period='week'):
    if amount is None:return 'Price on request'
    return {'GBP':'£','USD':'$','EUR':'€'}.get(currency,currency+' ')+format(Decimal(str(amount)),'.2f').rstrip('0').rstrip('.')+' / '+period

def clear(soup,selector):
    el=soup.select_one(selector)
    if el is not None:el.clear()
    return el

def remove(soup,selector):
    for el in soup.select(selector):el.decompose()

def empty(soup,parent,text):
    node(soup,parent,'p',text,**{'class':'ae-data-empty'})

def faq(soup,parent,items):
    for item in items:
        d=node(soup,parent,'details',**{'class':'ae-faq-item'})
        summary=node(soup,d,'summary',**{'class':'ae-faq-q'})
        node(soup,summary,'span',item.get('question',''))
        node(soup,summary,'span','+',**{'aria-hidden':'true','class':'ae-v2-plus'})
        node(soup,d,'p',item.get('answer',''),**{'class':'ae-v2-answer'})

def render_latest(p,data,related,public_url,preview=False,canonical_live=False,standalone=False):
    s=BeautifulSoup(source(),'html.parser')
    name=p.name;address=property_address(p)
    overrides=p.content_overrides or {}
    f=read_property_facts(overrides)
    shells={key:deepcopy(s.select_one('#'+key)) for key in ('aboutDetailsDialog','amenitiesDialog','policyDetailsDialog','aeFaqDialog','aeLandmarksDialog')}
    def shell(key,ident):
        dialog=deepcopy(shells[key]);dialog['id']=ident
        dialog.attrs.pop('aria-describedby',None);dialog.attrs.pop('aria-labelledby',None)
        for close in dialog.select('[data-about-close],[data-amx-close],[data-policy-close],#aeFaqClose,#aeLandmarksClose'):close['data-dialog-close']=''
        s.body.append(dialog)
        return dialog
    # Keep the original CSS and visible section shell, not the prototype's
    # overlays, fake facts, embedded images, scripts or external tracking.
    for tag in list(s.body.find_all(recursive=False)):
        if tag.name not in ('a','svg','header','nav','main','footer') and 'mobile-cta' not in tag.get('class',[]):tag.decompose()
    for tag in s.select('script, meta[http-equiv], base, iframe'):tag.decompose()
    for tag in s.find_all(True):
        for attr in list(tag.attrs):
            if attr.lower().startswith('on'):del tag[attr]
        if tag.name=='img' and str(tag.get('src','')).startswith('data:'):tag.attrs.pop('src',None)
    s.title.string=p.seo_title or (name+' | Accom by Emlen')
    robots='noindex,nofollow' if preview else 'noindex,follow'
    if canonical_live and not preview:
        robots=','.join(['noindex' if p.noindex else 'index','nofollow' if p.nofollow else 'follow']+[k for k in ('noarchive','noimageindex','nosnippet') if getattr(p,k,False)])
    for key,value in [('description',p.meta_description or p.description[:160]),('robots',robots)]:
        el=s.find('meta',attrs={'name':key})
        if el:el['content']=value
        else:s.head.append(s.new_tag('meta',attrs={'name':key,'content':value}))
    for el in s.select('link[rel=canonical]'):el.decompose()
    s.head.append(s.new_tag('link',attrs={'rel':'canonical','href':(p.canonical_override if canonical_live and p.canonical_override else public_url.rstrip('/')+'/property/'+quote(p.slug,safe=''))}))
    put(s,'.property-heading h1',name);put(s,'.property-address',address);put(s,'.rail-property-name',name)
    put(s,'#property-story-heading','About '+name);put(s,'.about-editorial-lede',p.description)
    photos=[v for v in (p.gallery or []) if IMAGE_URL.fullmatch(str(v.get('url','')))]
    # The existing large first tile is the selected Highlight, not an arbitrary upload.
    highlighted=next((i for i,photo in enumerate(photos) if photo.get('layout')=='large'),None)
    if highlighted is not None:photos=[photos[highlighted],*photos[:highlighted],*photos[highlighted+1:]]
    grid=clear(s,'#weGalGrid');grid['data-count']=str(min(5,len(photos)));grid['data-highlight']='true' if highlighted is not None else 'false'
    if highlighted is None and len(photos)>2:
        style=s.new_tag('style')
        style.string='@media(min-width:901px){.accom-we-gallery #weGalGrid[data-highlight="false"]{grid-template-columns:repeat('+str(min(5,len(photos)))+',minmax(0,1fr));grid-template-rows:minmax(0,1fr)}.accom-we-gallery #weGalGrid[data-highlight="false"] .we-tile{grid-row:auto;grid-column:auto;aspect-ratio:auto}}'
        s.head.append(style)
    for i,photo in enumerate(photos[:5]):
        tile=node(s,grid,'button',type='button',**{'class':'we-tile','style':'--i:'+str(i),'data-photo':str(i),'aria-label':'Open photo '+str(i+1)})
        image(s,tile,photo)
    if not photos:empty(s,grid,'Property photos coming soon.')
    dock=clear(s,'#gDock')
    if dock is not None and photos:
        node(s,dock,'span',**{'class':'we-dock__thumb','aria-hidden':'true'})
        btn=node(s,dock,'button',type='button',**{'class':'is-on','aria-pressed':'true','data-photo':'0'})
        node(s,btn,'span','All photos')
        for category in dict.fromkeys(photo.get('category') or 'Photos' for photo in photos):
            btn=node(s,dock,'button',type='button',**{'aria-pressed':'false','data-photo-category':category})
            node(s,btn,'span',category)
    ribbon=s.select_one('.gallery-ribbon-tab')
    if ribbon and p.review_score is not None and p.review_count and p.review_source_url and LINK_URL.fullmatch(p.review_source_url):
        put(s,'.gallery-ribbon-tab-score',str(p.review_score));put(s,'.gallery-ribbon-tab-stars','★')
        ribbon['aria-label']=f'Rated {p.review_score} out of 5 from {p.review_count} reviews';ribbon['href']=p.review_source_url
    elif ribbon:ribbon.decompose()
    chips=clear(s,'.about-feature-pills')
    try: highlight_icons={x['name']:x['icon'] for x in json.loads(overrides.get('overview.highlight_icons','[]')) if isinstance(x,dict) and isinstance(x.get('name'),str)}
    except (ValueError,TypeError,KeyError):highlight_icons={}
    highlights=list(dict.fromkeys([*property_stats(f),*(p.highlights or [])]))
    for value in highlights[:10]:
        n=value.casefold()
        fallback='bed' if any(x in n for x in ('suite','studio','bed')) else 'wallet' if 'bill' in n else 'bath' if 'bath' in n else 'book' if 'study' in n else 'dumbbell' if 'gym' in n else 'shield' if 'secur' in n else 'check'
        row=node(s,chips,'li',**{'class':'about-feature-pill'})
        icon(s,row,highlight_icons.get(value,fallback));node(s,row,'span',**{'class':'about-feature-divider','aria-hidden':'true'});node(s,row,'span',value)
    if not highlights:chips.decompose()
    full=overrides.get('overview.popup_body',p.description or '')
    try: blocks=json.loads(overrides.get('overview.popup_sections','[]'))
    except (ValueError,TypeError):blocks=[]
    if not isinstance(blocks,list):blocks=[]
    blocks=[b for b in blocks[:30] if isinstance(b,dict) and isinstance(b.get('heading'),str) and isinstance(b.get('body'),str) and (b['heading'].strip() or b['body'].strip())]
    if len(p.description or '')>160 or (full and full!=p.description) or blocks:
        if len(p.description or '')>160:put(s,'.about-editorial-lede',(p.description or '')[:160].rsplit(' ',1)[0]+'…')
        dialog=shell('aboutDetailsDialog','aeV2About')
        put(dialog,'#aboutDetailTitle',overrides.get('overview.popup_title') or 'About '+name)
        put(dialog,'#aboutDetailLead',(p.description or '')[:160])
        reading=clear(dialog,'.about-detail-reading')
        for entry in (blocks or [{'heading':'','body':full or p.description or ''}]):
            block=node(s,reading,'section',**{'class':'about-detail-section'})
            if entry['heading'].strip():node(s,block,'h3',entry['heading'].strip())
            for paragraph in entry['body'].splitlines():
                if paragraph.strip():node(s,block,'p',paragraph.strip())
        remove(dialog,'.about-detail-secondary')
        primary=dialog.select_one('.about-detail-primary')
        if primary:primary['data-dialog-jump']=''
        trigger=s.select_one('#aboutViewMore');trigger['aria-controls']='aeV2About';trigger['data-open-dialog']='aeV2About'
        if overrides.get('overview.popup_label'):
            for child in list(trigger.contents):
                if isinstance(child,str):child.extract()
            trigger.insert(0,overrides['overview.popup_label']+' ')
    else:remove(s,'.about-editorial-actions')
    offers=clear(s,'.ae-ticket-list')
    extra=0
    combined_offers=structured_offers(f)+list(p.offers or [])
    for i,offer in enumerate(combined_offers):
        row=node(s,offers,'li',**{'class':'ae-ticket-row'})
        if offer.get('more') is True or (offer.get('more') is None and i>=4):
            row['hidden']='';row['data-extra-offer']='';extra+=1
        button=node(s,row,'button',type='button',**{'class':'ae-ticket-offer','data-enquire':'','data-offer':offer.get('title','')})
        slot=node(s,button,'span',**{'class':'ae-ticket-icon','aria-hidden':'true'})
        icon(s,slot,offer.get('icon') or 'tag','tag')
        copy=node(s,button,'span',**{'class':'ae-ticket-copy'})
        description=offer.get('description','')
        line=description or offer.get('title','')
        emphasis=offer.get('highlight') or ''
        text_node=node(s,copy,'span')
        start=line.casefold().find(emphasis.casefold()) if emphasis else -1
        if start>=0:
            text_node.append(line[:start]);node(s,text_node,'strong',line[start:start+len(emphasis)]);text_node.append(line[start+len(emphasis):])
        else:text_node.append(line)
        arrow=icon(s,button,'arrow');arrow['class']='ae-ticket-arrow'
    if not combined_offers:empty(s,offers,'Ask our team about current offers.')
    more_offers=s.select_one('#aeOffersMore')
    if extra and more_offers:more_offers['data-offers-more']='';more_offers.attrs.pop('aria-controls',None)
    else:remove(s,'#offers .ae-ticket-footer')
    amenities=clear(s,'.amx-groups')
    records=workbook_amenity_records(p.amenities,overrides,f,data.get('currency') or 'GBP')
    def amenity_copy(parent,entry):
        copy=node(s,parent,'div',**{'class':'ae-amenity-copy'})
        node(s,copy,'span',entry['name'],**{'class':'ae-amenity-name'})
        if entry.get('included_value') is not None:
            price=node(s,copy,'div',**{'class':'ae-included-price'})
            node(s,price,'del',entry['included_value'],**{'aria-label':'Included cost: '+entry['included_value']})
            node(s,price,'small','Included in rent')
    for cat,title in [('special','Special Amenities'),('bills','Bills Included'),('common','Common Amenities')]:
        entries=[r for r in records if r['category']==cat]
        if not entries:continue
        group=node(s,amenities,'section',**{'class':'amx-group amx-group-'+cat})
        header=node(s,group,'div',**{'class':'amx-group-head'});node(s,header,'h3',title)
        if cat=='bills':node(s,header,'span','Included in rent',**{'class':'amx-included-note'})
        items=node(s,group,'div',**{'class':'amx-grid','role':'list','aria-label':title})
        for entry in [e for e in entries if not e['popup_only']]:
            item=node(s,items,'div',**{'class':'amx-item','role':'listitem'});amenity_copy(item,entry)
        ident='aeV2Amenities' if cat=='special' or not s.select_one('#aeV2Amenities') else 'aeV2Amenities-'+cat
        dialog=shell('amenitiesDialog',ident)
        put(dialog,'#amenitiesDialogTitle',title)
        dialog.select_one('#amenitiesDialogTitle')['id']=ident+'-title'
        for x in dialog.select('.ae-amx-category-details'):x.decompose()
        details=node(s,dialog.select_one('.about-detail-content'),'div',**{'class':'ae-amx-category-details','data-amx-category':cat})
        groups={}
        for entry in entries:
            label=entry['group']
            if label not in groups:
                section=node(s,details,'section',**{'class':'ae-amx-subcategory'});node(s,section,'h3',label);groups[label]=node(s,section,'ul')
            li=node(s,groups[label],'li');icon(s,li,entry['icon']);amenity_copy(li,entry)
        action=node(s,group,'div',**{'class':'ae-amx-category-action'})
        button=node(s,action,'button','View more ',type='button',**{'class':'ae-amx-more','data-open-dialog':ident,'data-amenity-category':cat,'aria-controls':ident,'aria-label':'View more '+title.lower()})
        icon(s,button,'arrow')
    if not records:empty(s,amenities,'Ask about available facilities.')
    # Construct the map only from the stored property address.
    loc=s.select_one('.ae-location-grid')
    card=loc.select_one('.ae-location-card')
    put(s,'.ae-location-map-head h3',name)
    frame=clear(s,'.ae-location-frame')
    if address and not preview:
        node(s,frame,'iframe',title='Map of '+name,src='https://maps.google.com/maps?q='+quote(address)+'&z=15&output=embed',loading='lazy',referrerpolicy='no-referrer')
    else:
        empty(s,frame,'Map for '+address if address else 'Enter the property address to display its map.')
    def landmark_detail(item):
        distance=item.get('distance')
        parts=[format(distance,'g')+' '+(f.get('distance_unit') or 'mile')] if isinstance(distance,(int,float)) and distance>=0 else []
        if item.get('detail'):parts.append(item['detail'])
        return ' · '.join(parts)
    landmarks=clear(s,'.ae-location-landmark-list')
    for item in p.landmarks or []:
        destination=', '.join(x for x in [item.get('name',''),p.city,p.country] if x)
        url=item.get('directions_url') or ''
        direction=url if url.startswith('https://') and LINK_URL.fullmatch(url) else map_directions(address,destination) if address else ''
        row=node(s,landmarks,'a' if direction else 'div',**({'href':direction,'target':'_blank','rel':'noopener noreferrer','class':'ae-location-landmark'} if direction else {'class':'ae-location-landmark'}))
        badge=node(s,row,'span',**{'class':'ae-location-landmark-icon'})
        kind=(item.get('name','')+' '+item.get('category','')).casefold()
        icon(s,badge,item.get('icon') or ('graduation' if any(x in kind for x in ('university','college','education')) else 'train' if any(x in kind for x in ('station','rail','transport')) else 'pin'),'pin')
        label=node(s,row,'div',**{'class':'ae-location-landmark-text'})
        node(s,label,'strong',item.get('name',''))
        node(s,row,'span',landmark_detail(item),**{'class':'ae-location-time'})
    if not p.landmarks:empty(s,landmarks,'Ask our team about nearby transport and universities.')
    view_all=s.select_one('#aeLocationViewAll')
    if view_all and p.landmarks:
        view_all['data-open-dialog']='aeV2Landmarks'
        view_all['aria-controls']='aeV2Landmarks'
        dialog=node(s,s.body,'dialog',id='aeV2Landmarks',**{'class':'ae-v2-dialog'})
        node(s,dialog,'button','×',type='button',**{'data-dialog-close':'','class':'ae-v2-close','aria-label':'Close landmarks'})
        node(s,dialog,'h2','Nearby landmarks')
        node(s,dialog,'p',address)
        groups={}
        for item in p.landmarks:
            category=item.get('category') or 'Other'
            if category not in groups:
                groups[category]=node(s,dialog,'section',**{'class':'ae-landmark-category'})
                node(s,groups[category],'h3',category)
            destination=', '.join(x for x in [item.get('name',''),p.city,p.country] if x)
            row=node(s,groups[category],'div',**{'class':'ae-v2-landmark'})
            url=item.get('directions_url') or ''
            direction=url if url.startswith('https://') and LINK_URL.fullmatch(url) else map_directions(address,destination) if address else ''
            node(s,row,'a',item.get('name',''),href=direction,target='_blank',rel='noopener noreferrer') if direction else node(s,row,'strong',item.get('name',''))
            node(s,row,'span',landmark_detail(item))
    elif view_all:view_all.decompose()
    rail=clear(s,'.rail-nearby-list');put(s,'.rail-nearby-header strong','Nearby landmarks');put(s,'.rail-nearby-header span','')
    for button in s.select('.save-toggle'):button['aria-label']='Save '+name
    remove(s,'.heading-actions .save-toggle')
    for item in (p.landmarks or [])[:3]:
        row=node(s,rail,'div',**{'class':'rail-walk-row'});node(s,row,'span','•',**{'class':'rail-walk-marker','aria-hidden':'true'});node(s,row,'span',item.get('name',''));node(s,row,'strong',landmark_detail(item))
    if not p.landmarks:remove(s,'.rail-nearby')
    ambassadors=getattr(p,'ambassadors',[]) or []
    if ambassadors:
        wrap=clear(s,'.ae-ambassador-compact')
        header=node(s,wrap,'header',**{'class':'ae-ambassador-intro'})
        node(s,header,'h2','Book here and meet us there!')
        node(s,header,'p','Meet our accommodation and university ambassadors, settle into life abroad and make friends from day one.')
        cards=node(s,wrap,'div',**{'class':'ae-ambassador-types'})
        for entry in ambassadors:
            card=node(s,cards,'article',**{'class':'ae-ambassador-type'})
            image(s,card,{'url':entry.get('image_url'),'alt':entry.get('image_alt') or entry.get('title')})
            node(s,card,'h3',entry.get('title',''));node(s,card,'p',entry.get('description',''))
        node(s,wrap,'button','Ask about ambassadors',type='button',**{'class':'primary-button','data-enquire':'','data-offer':'Ambassador programme'})
    else:remove(s,'#ambassadors,a[href="#ambassadors"]')
    roomlist=clear(s,'#roomList');rooms=[r for r in data.get('rooms',[]) if r.get('active') and r.get('availability')!='unavailable']
    rooms.sort(key=lambda room: room.get('image_layout')!='large')
    filters=clear(s,'.room-filter')
    for value in ['all']+sorted({r['room_type'] for r in rooms}):node(s,filters,'button','All rooms' if value=='all' else value,type='button',**{'data-room-filter':value,'class':'selected' if value=='all' else '','aria-pressed':'true' if value=='all' else 'false'})
    room_details=[]
    for r in rooms:
        card=node(s,roomlist,'article',**{'class':'room-card','data-room-type':r['room_type'],'data-room-id':str(r['id'])})
        primary=node(s,card,'div',**{'class':'room-primary'})
        media=node(s,primary,'div',**{'class':'room-media'})
        if not image(s,media,{'url':r.get('image_url'),'alt':r.get('image_alt') or r['name']}):empty(s,media,'Room photo coming soon')
        body=node(s,primary,'div',**{'class':'room-details'})
        title=node(s,body,'div',**{'class':'room-title-line'});node(s,title,'h3',r['name'])
        node(s,body,'p',r.get('details') or r['room_type'],**{'class':'room-description'})
        features=' · '.join(str(v) for v in [r.get('room_type'),r.get('kitchen'),r.get('bathroom'),f"{r['size_sqm']} m²" if r.get('size_sqm') is not None else ''] if v)
        profile=room_facts(overrides,r['id'])
        extra=[('Layout',profile['room_layout']),('Grade',profile['room_grade']),('Occupancy',profile['occupancy']),('Bathroom arrangement',profile['bathroom_arrangement']),('Living area',profile['living_access']),('Residents sharing flat',profile['cluster_size'] if r['room_type']!='Studio' else ''),('Bedrooms',profile['bedroom_count'] if r['room_type']=='Apartment' else ''),('Floor',profile['floor']),('Bed',profile['bed']),('Desk',profile['desk']),('Kitchen facilities',profile['kitchen_features']),('Dual occupancy',profile['dual_occupancy']),('Deposit',gbp(profile['deposit'],r['currency']) if profile['deposit'] is not None else ''),('Room cashback',gbp(profile['cashback'],r['currency']) if profile['cashback'] is not None else '')]
        summary=features
        conditional=[
            ('Maximum room size',profile['max_size']+' m²' if profile['max_size'] else ''),('Maximum occupancy',profile['max_occupancy']),('Number of beds',profile['bed_count']),('Accessible room',profile['accessible']),
            ('Booking type',profile['booking_type'] if r['room_type']=='Apartment' else ''),('Apartment size',profile['apartment_size']+' m²' if r['room_type']=='Apartment' and profile['apartment_size'] else ''),
            ('In-room washbasin',profile['in_room_washbasin'] if r['room_type']=='Shared' else ''),
            ('Residents sharing bathroom',profile['bathroom_residents'] if r['bathroom']=='Shared' else ''),
            ('Number of bathrooms',profile['bathroom_count'] if r['room_type']=='Apartment' or r['bathroom']=='Shared' else ''),
            ('Number of toilets',profile['toilet_count'] if r['bathroom']=='Shared' or r['room_type']=='Apartment' else ''),('Number of showers',profile['shower_count'] if r['bathroom']=='Shared' or r['room_type']=='Apartment' else ''),
            ('Ensuite bathrooms',profile['ensuite_count'] if r['room_type']=='Apartment' else ''),('Shared bathrooms',profile['shared_bath_count'] if r['room_type']=='Apartment' else ''),
            ('Bathroom cleaning',profile['bathroom_cleaning'] if r['bathroom']=='Shared' else ''),('Bathroom cleaning frequency',profile['bathroom_cleaning_frequency'] if r['bathroom']=='Shared' else ''),
            ('Residents sharing kitchen',profile['kitchen_residents'] if r['kitchen']=='Shared' else ''),('Cooking stations',profile['cooking_stations'] if r['kitchen']=='Shared' else ''),('Kitchen cleaning',profile['kitchen_cleaning'] if r['kitchen']=='Shared' else ''),
            ('Kitchen type',profile['kitchen_type']),('Kitchen layout',profile['kitchen_layout']),('Hob type',profile['hob_type']),('Hob zones',profile['hob_zones']),
            ('Living area layout',profile['living_layout'] if profile['living_access']!='Not available' else ''),('Wi-Fi speed',profile['wifi_speed']+' Mbps' if profile['wifi_speed'] else ''),
            ('Price basis',profile['price_basis']),('Dual occupancy surcharge',gbp(float(profile['dual_surcharge']),r['currency']) if profile['dual_surcharge'] else '')]
        features=' · '.join([features,*[label+': '+value for label,value in extra+conditional if value]])
        facts=node(s,body,'div',**{'class':'room-facts'})
        for feature in [*summary.split(' · '),profile['bed'],('Residents sharing kitchen: '+profile['kitchen_residents']) if r['kitchen']=='Shared' and profile['kitchen_residents'] else '',('Residents sharing bathroom: '+profile['bathroom_residents']) if r['bathroom']=='Shared' and profile['bathroom_residents'] else '']:
            if feature:node(s,facts,'span',feature)
        illustrative=preview and bool(p.is_demo) and any(t.get('illustrative') for t in r.get('tenancies',[]))
        amount=effective_room_rate(r,preview and bool(p.is_demo))
        detail={'id':r['id'],'name':r['name'],'type':r['room_type'],'details':r.get('details') or '', 'features':features,'price':rate(amount,r['currency'],r['price_period']),'image':r.get('image_url') if IMAGE_URL.fullmatch(str(r.get('image_url') or '')) else '', 'tenancies':[]}
        detail['facility_groups']=[{'title':title,'items':items} for key,title in [('bedroom_features','Bedroom'),('study_features','Study & productivity'),('bathroom_features','Bathroom facilities'),('kitchen_facilities','Kitchen facilities'),('living_features','Living & other facilities'),('comfort_features','Comfort & connectivity'),('accessibility_features','Accessibility')] if (key!='living_features' or profile['living_access']!='Not available') and (items:=json.loads(profile[key] or '[]'))]
        if r['room_type']=='Apartment' and profile['booking_type']!='Individual bedroom':
            for index,bedroom in enumerate(json.loads(profile['bedrooms'] or '[]')):
                items=[*([bedroom['size']+' m²'] if bedroom['size'] else []),*([bedroom['bed']] if bedroom['bed'] else []),*([bedroom['bathroom']] if bedroom['bathroom'] else []),*bedroom['facilities']]
                if items:detail['facility_groups'].append({'title':bedroom['name'] or 'Bedroom '+str(index+1),'items':items})
        detail['photos']=json.loads(profile['room_photos'] or '[]')
        detail['floor_plan']=profile['floor_plan']
        detail['virtual_tour']=profile['virtual_tour']
        detail['room_video']=profile['room_video']
        if profile['price_basis'] and amount is not None:detail['price']+=' · '+profile['price_basis']
        room_details.append(detail)
        tenancy=node(s,body,'div',**{'class':'room-tenancy-row'})
        dates=node(s,tenancy,'div',**{'class':'room-tenancy-dates'})
        pricing=node(s,tenancy,'div',**{'class':'room-term-price'})
        node(s,pricing,'span','Weekly rate' if r['price_period']=='week' else 'Rate')
        node(s,pricing,'strong',rate(amount,r['currency'],r['price_period']),**{'class':'ae-v2-rate'})
        if profile['price_basis'] and amount is not None:node(s,pricing,'span',profile['price_basis'])
        for t in r.get('tenancies',[]):
            if t.get('illustrative') and not illustrative:continue
            line=' · '.join(str(v) for v in [t.get('academic_year'),str(t['weeks'])+' weeks' if t.get('weeks') else '',t.get('start'),t.get('end')] if v)
            weekly=t.get('weekly') if t.get('weekly') is not None else amount if r['price_period']=='week' else None
            if r['price_period']=='week' and weekly is not None and (amount is not None or illustrative):
                line+=' · '+rate(weekly,r['currency'],'week')
                total=contract_total({**t,'weekly':weekly},r['currency'],r['price_period'])
                if total is not None:line+=' · '+rate(total,r['currency'],'contract').replace(' / contract',' total')
            monthly=t.get('monthly') if t.get('monthly') is not None else amount if r['price_period']=='month' else None
            if r['price_period']=='month' and monthly is not None and (amount is not None or illustrative):
                line+=' · '+rate(monthly,r['currency'],'month')
            if line:
                detail['tenancies'].append(line)
                if not dates.contents:
                    for label,value in [('Duration',str(t['weeks'])+' weeks' if t.get('weeks') else 'Confirm'),('Move in',t.get('start') or 'Confirm'),('Move out',t.get('end') or 'Confirm')]:
                        fact=node(s,dates,'div',**{'class':'room-term-fact'});node(s,fact,'span',label);node(s,fact,'strong',value)
        bottom=node(s,body,'div',**{'class':'room-card-bottom'})
        actions=node(s,bottom,'div',**{'class':'room-primary-actions'})
        node(s,actions,'button','View details',type='button',**{'class':'room-details-trigger','data-room-details':str(r['id'])})
        node(s,actions,'button','Compare',type='button',**{'class':'outline-button','data-compare':str(r['id']),'aria-pressed':'false'})
        booking=node(s,bottom,'div',**{'class':'room-bottom-booking'})
        node(s,booking,'button','Enquire',type='button',**{'class':'room-enquire','data-enquire':'','data-room':str(r['id'])})
    if not rooms:empty(s,roomlist,'Contact our team for available room options.')
    rules=clear(s,'#rules .policy-list');payments=clear(s,'#payments .policy-list')
    for prefix,parent,records in [('rules',rules,structured_policies(f,'rules')+list(p.policies or [])),('payments',payments,structured_policies(f,'payments')+list(getattr(p,'payment_policies',[]) or []))]:
        for i,item in enumerate(records):
            key=f'aeV2Policy-{prefix}-{i}'
            row=node(s,parent,'article',**{'class':'policy-item'})
            content=node(s,row,'div');node(s,content,'h3',item.get('question',''));node(s,content,'p',item.get('answer',''))
            node(s,row,'button','View more',type='button',**{'class':'policy-more','data-open-dialog':key,'aria-controls':key})
            dialog=shell('policyDetailsDialog',key);dialog['data-policy-drawer']=''
            put(dialog,'#policyDetailsTitle',item.get('question',''))
            body=clear(dialog,'#policyDetailsBody');body['id']=key+'-body'
            title=dialog.select_one('#policyDetailsTitle');title['id']=key+'-title'
            for line in (item.get('popup') or item.get('answer','')).splitlines():
                if line.strip():node(s,body,'p',line.strip())
    if not rules.contents:empty(s,rules,'Ask for the current house rules and cancellation terms.')
    if not payments.contents:empty(s,payments,'Ask for current payment schedules, fees and deposit terms.')
    questions=clear(s,'#faqList');faq(s,questions,p.faq or [])
    if not p.faq:empty(s,questions,'Contact our team with your questions.')
    remove(s,'#faqs button')
    if len(p.faq or [])>5:
        more=shell('aeFaqDialog','aeV2Faqs');faq(s,clear(more,'#aeFaqMore'),p.faq)
        for item in questions.select('details')[5:]:item.decompose()
        node(s,s.select_one('#faqs'),'button','View all FAQs',type='button',**{'class':'outline-button','data-open-dialog':'aeV2Faqs'})
    reviews=clear(s,'#aeReviewGroup')
    for review in p.reviews or []:
        if not review.get('quote') or not review.get('source_url') or not LINK_URL.fullmatch(review['source_url']):continue
        card=node(s,reviews,'article',**{'class':'ae-review-card'})
        node(s,card,'p',review['quote']);node(s,card,'a',review.get('name') or 'Student review',href=review['source_url'],target='_blank',rel='noopener noreferrer')
    if not reviews.contents:empty(s,reviews,'No sourced student reviews have been added.')
    # Similar rent only where currency and period are comparable; no invented popularity.
    similar=[r for r in related if r['id']!=p.id]
    near=[r for r in similar if r['city'].casefold()==p.city.casefold()]
    amount=data.get('from_price')
    comparable=[r for r in similar if amount is not None and r.get('from_price') is not None and r.get('currency')==data.get('currency') and r.get('price_period')==data.get('price_period')]
    comparable.sort(key=lambda r:abs(r['from_price']-amount))
    for ident,records in [('rent',comparable[:6]),('nearby',near[:6]),('popular',[])]:
        row=clear(s,'#aeSimRow-'+ident)
        if not records:
            if row:row.find_parent(class_='ae-sim-group').decompose()
            continue
        for r in records:
            card=node(s,row,'article',**{'class':'ae-sim-card'})
            link=node(s,card,'a',href='/property/'+quote(r['slug'],safe=''),**{'class':'ae-sim-media'})
            if r.get('gallery'):image(s,link,r['gallery'][0])
            node(s,card,'h3',r['name']);node(s,card,'p',r['city']);node(s,card,'strong',rate(r.get('from_price'),r['currency'],r['price_period']))
            node(s,card,'a','View property',href='/property/'+quote(r['slug'],safe=''))
    if not comparable and not near:remove(s,'#similar-properties,a[href="#similar-properties"]')
    amount,currency,period,_=starting_rate(rooms,preview and bool(p.is_demo))
    price=rate(amount,currency,period)
    put(s,'#railPrice',price.split(' / ')[0]);put(s,'#railPriceUnit','/'+period if amount is not None else '');put(s,'#mobilePrice',price)
    savings=cashback(f)
    if savings is not None and savings>0:
        rail_price=s.select_one('#railPrice')
        if rail_price and rail_price.parent:
            savings_tag=s.new_tag('div',attrs={'class':'ae-cashback-summary'})
            savings_tag.string='Cashback '+gbp(savings)
            rail_price.parent.insert_after(savings_tag)
    remove(s,'.page-footer p')
    footer=s.select_one('.page-footer')
    if footer and not footer.select_one('a[href="/legal"]'):
        node(s,footer,'a','Legal',href='/legal')
    for el in s.select('[data-compare-open]'):el['type']='button'
    if rooms:node(s,s.select_one('#rooms'),'button','Compare selected rooms',type='button',**{'class':'outline-button','data-compare-open':''})
    for link in s.select('a[href="listing-archive.html"]'):link['href']='/listings'
    # Remove remaining sample-only subcomponents and replace all enquiry actions.
    for el in s.select('[data-enquire]'):
        el.attrs.pop('onclick',None)
    # The address and map destination are derived from the property record, not separate copy fields.
    apply_overrides(s,{k:v for k,v in (p.content_overrides or {}).items() if k!='location.cta_link'})
    apply_visual_styles(s,p.visual_styles or {},preview)
    apply_layout(s,getattr(p,'section_order',[]) or [])
    render_blocks(s,p.custom_layers or [],preview)
    # Lightweight native dialog, independent of the retired prototype scripts.
    dlg=node(s,s.body,'dialog',**{'id':'aeV2Enquiry','class':'ae-v2-dialog'})
    node(s,dlg,'button','×',type='button',**{'data-dialog-close':'','aria-label':'Close enquiry','class':'ae-v2-close'})
    node(s,dlg,'h2','Ask about '+name)
    node(s,dlg,'p',address)
    node(s,dlg,'p',price,id='aeV2EnquiryPrice')
    node(s,dlg,'p','',id='aeV2EnquiryContext')
    form=node(s,dlg,'form',id='aeV2Form')
    for label,key,typ,req in [('Your name','name','text',True),('Email','email','email',True),('Phone (optional)','phone','tel',False),('University (optional)','university','text',False),('Move-in date (optional)','move_in_date','date',False),('Your question','message','text',False)]:
        lab=node(s,form,'label',label);inp=node(s,lab,'input',name=key,type=typ)
        if req:inp['required']=''
    lab=node(s,form,'label','I agree Accom may contact me about this enquiry.');node(s,lab,'input',name='consent',type='checkbox',required='')
    submit=node(s,form,'button','Send enquiry',type='submit',**{'class':'primary-button'})
    if preview:submit['disabled']=''
    node(s,dlg,'p','',id='aeV2Status',role='status')
    gal=node(s,s.body,'dialog',id='aeV2Gallery',**{'class':'ae-v2-dialog ae-v2-gallery'})
    node(s,gal,'button','×',type='button',**{'data-dialog-close':'','aria-label':'Close gallery','class':'ae-v2-close'})
    node(s,gal,'h2','Photos of '+name)
    categories=node(s,gal,'div',id='aeV2GalleryCategories',**{'class':'ae-v2-room-actions'})
    node(s,categories,'button','All photos',type='button',**{'data-gallery-category':'all'})
    for category in dict.fromkeys(photo.get('category') or 'Photos' for photo in photos):node(s,categories,'button',category,type='button',**{'data-gallery-category':category})
    node(s,gal,'img',id='aeV2Image',alt='')
    controls=node(s,gal,'div',**{'class':'ae-v2-gallery-controls'})
    node(s,controls,'button','Previous',type='button',id='aeV2Prev');node(s,controls,'span','',id='aeV2Counter');node(s,controls,'button','Next',type='button',id='aeV2Next')
    details=node(s,s.body,'dialog',id='aeV2RoomDetails',**{'class':'ae-v2-dialog'})
    node(s,details,'button','×',type='button',**{'data-dialog-close':'','aria-label':'Close room details','class':'ae-v2-close'})
    node(s,details,'h2','Room details',id='aeV2RoomTitle')
    node(s,details,'div',id='aeV2RoomBody')
    node(s,details,'button','Enquire',type='button',id='aeV2RoomEnquire',**{'data-enquire':'','class':'primary-button'})
    compare=node(s,s.body,'dialog',id='aeV2Compare',**{'class':'ae-v2-dialog'})
    node(s,compare,'button','×',type='button',**{'data-dialog-close':'','aria-label':'Close comparison','class':'ae-v2-close'})
    node(s,compare,'h2','Compare rooms')
    node(s,compare,'div',id='aeV2CompareBody')
    cfg=node(s,s.body,'script',type='application/json',id='aeV2Data')
    cfg.string=json.dumps({'id':p.id,'preview':preview,'photos':photos,'rooms':room_details,'starting_price':price},ensure_ascii=False).replace('<','\\u003c')
    s.body.append(s.new_tag('script',attrs={'src':'/archive-assets/property-v2.js','defer':''}))
    style=s.new_tag('style')
    style.string='[hidden]{display:none!important}.ae-v2-room{display:grid;grid-template-columns:minmax(0,38%) minmax(0,1fr);gap:1rem;border:1px solid #e6e6e6;border-radius:1rem;padding:1rem;margin:0 0 1rem;background:white}.ae-v2-room-photo{min-height:10rem;border-radius:.75rem;overflow:hidden;background:#f5f5f5}.ae-v2-room-photo img{width:100%;height:100%;object-fit:cover}.ae-v2-room-body{display:grid;gap:.6rem;align-content:start}.ae-v2-room-body .primary-button{justify-self:start}.ae-v2-room-actions{display:flex;flex-wrap:wrap;gap:.5rem}.ae-v2-room-actions button{font:inherit}.ae-v2-dialog .ae-v2-close{position:sticky;top:0;z-index:4;background:#fff;border:1px solid #ddd;border-radius:8px;min-width:40px;min-height:40px}.ae-v2-dialog:not([open]){display:none!important}.ae-v2-room-detail-photo{width:100%;max-height:240px;object-fit:cover;border-radius:12px}.ae-v2-compare-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.ae-v2-rate{font-size:1.5rem}.ae-v2-landmark{display:flex;justify-content:space-between;gap:.5rem;padding:.6rem 0;border-bottom:1px solid #eee}.ae-data-empty,.ae-v2-answer{padding:.8rem;color:#666}.ae-v2-dialog{width:min(92vw,36rem);max-height:88vh;overflow:auto;border:0;border-radius:1rem;padding:1.5rem}.ae-v2-map{width:100%;height:15rem;border:0;border-radius:.75rem;margin:.75rem 0}.ae-v2-dialog::backdrop{background:#16161699}.ae-v2-dialog form{display:grid;gap:.65rem;margin-top:1rem}.ae-v2-dialog label{display:grid;gap:.25rem;font-size:.85rem}.ae-v2-dialog input:not([type=checkbox]){border:1px solid #ddd;border-radius:.5rem;padding:.6rem;width:100%}.ae-v2-close{float:right;font-size:1.5rem}.ae-v2-gallery{width:min(92vw,70rem)}.ae-v2-gallery img{width:100%;max-height:70vh;object-fit:contain}.ae-v2-gallery-controls{display:flex;justify-content:space-between;padding:.75rem}.ae-v2-preview{padding:.75rem;background:#fff3c4;color:#161616}.ae-sim-media img{width:100%;height:100%;object-fit:cover}.offer-ribbon-row,.amx-item,.ae-review-card,.rule-card,.ae-sim-card{opacity:1!important;transform:none!important}@media(max-width:600px){.ae-v2-room{grid-template-columns:1fr}}'
    style.string += '.rail-walk-row{border-bottom:0!important}.ae-ticket-arrow{font-size:22px}.ae-ticket-copy>span{display:block}.we-dock button{position:relative}.ae-v2-dialog .policy-more{cursor:pointer}.ae-v2-preview{position:relative}.room-media .ae-data-empty{position:absolute;inset:0;display:grid;place-content:center}.ae-v2-dialog h2{margin-bottom:16px}'
    style.string += '.ae-amenity-copy{display:flex;flex-direction:column;align-items:flex-start;gap:4px;min-width:0}.amx-item .ae-amenity-name{line-height:1.4}.ae-included-price{display:flex;flex-direction:column;align-items:flex-start;gap:2px;font-size:13px;line-height:1.4}.ae-included-price del{color:#606b65;text-decoration-thickness:1.5px}.ae-included-price small{font-size:11px;color:#176647;font-weight:500}.amx-group-bills .amx-item{align-items:center}.ae-amx-category-details .ae-amenity-copy{flex:1}'
    style.string += '.ae-room-popup-gallery{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin-bottom:16px}.ae-room-popup-gallery img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:8px}.ae-room-popup-floorplan{width:100%;max-height:420px;object-fit:contain}.ae-room-popup-link{display:inline-block;margin:8px 12px 8px 0;color:#df2024}@media(max-width:550px){.ae-room-popup-gallery{grid-template-columns:repeat(2,minmax(0,1fr))}}'
    style.string += '.ae-v2-room-facility-group{margin:16px 0}.ae-v2-room-facility-group h4{font-size:16px;margin:0 0 10px}.ae-v2-room-facility-group ul{list-style:none;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px 16px}.ae-v2-room-facility-group li::before{content:"✓";color:#df2024;margin-right:8px}@media(max-width:550px){.ae-v2-room-facility-group ul{grid-template-columns:1fr}}'
    s.head.append(style)
    for sheet in s.select('style'):
        if sheet.string:
            css=str(sheet.string)
            for old,new in [('aboutDetailsDialog','#aeV2About'),('policyDetailsDialog','[data-policy-drawer]'),('amenitiesDialog','[id^="aeV2Amenities"]'),('aeFaqDialog','[id="aeV2Faqs"]'),('amenitiesDialogTitle','[id^="aeV2Amenities"][id$="-title"]')]:css=re.sub(r'#'+old+r'(?![\\w-])',lambda _:new,css)
            sheet.string=css
    fixed=s.new_tag('style')
    fixed.string='dialog.about-detail-dialog[open],dialog.ae-amx-category-drawer[open]{opacity:1!important;transform:none!important}dialog.about-detail-dialog:not([open]),dialog.ae-amx-category-drawer:not([open]){display:none!important}dialog.ae-amx-category-drawer .about-detail-topbar{flex-shrink:0}dialog.ae-amx-category-drawer .about-detail-content{min-height:0;overflow:auto}'
    s.head.append(fixed)
    if standalone and preview:
        # Downloaded file:// pages cannot resolve an origin-relative script.
        # Embed our own trusted runtime; preserve hash navigation and keep preview submissions disabled.
        runtime=s.select_one('script[src="/archive-assets/property-v2.js"]')
        if runtime:
            runtime.attrs.clear()
            runtime.string=(Path(__file__).with_name('cms_references')/'property-v2.js').read_text(encoding='utf-8')
        def absolute(value):
            return urljoin(public_url.rstrip('/')+'/',value) if isinstance(value,str) and value.startswith('/') and not value.startswith('//') else value
        for tag in s.find_all(True):
            for attr in ('src','href','poster'):
                if tag.has_attr(attr):tag[attr]=absolute(tag[attr])
        export_data=json.loads(cfg.string)
        export_data['preview']=True
        for photo in export_data['photos']:photo['url']=absolute(photo.get('url',''))
        for room in export_data['rooms']:room['image']=absolute(room.get('image',''))
        cfg.string=json.dumps(export_data,ensure_ascii=False).replace('<','\\u003c')
    return str(s)

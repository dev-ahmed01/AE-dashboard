"""Latest listing design, rendered exclusively from CMS facts; staged rollout."""
from pathlib import Path
from functools import lru_cache
from datetime import date,timedelta
from decimal import Decimal
from urllib.parse import quote
import json
from bs4 import BeautifulSoup
from page_content import IMAGE_URL,LINK_URL,apply_overrides,apply_visual_styles
from custom_canvas import render_blocks
from native_layout import apply_layout
from location_binding import property_address,map_search,map_directions
from pricing_binding import effective_room_rate,starting_rate,contract_total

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

def render_latest(p,data,related,public_url,preview=False):
    s=BeautifulSoup(source(),'html.parser')
    name=p.name;address=property_address(p)
    # Keep the original CSS and visible section shell, not the prototype's
    # overlays, fake facts, embedded images, scripts or external tracking.
    for tag in list(s.body.find_all(recursive=False)):
        if tag.name not in ('a','svg','header','nav','main','footer') and 'mobile-cta' not in tag.get('class',[]):tag.decompose()
    for tag in s.select('script, meta[http-equiv], base, iframe'):tag.decompose()
    for tag in s.find_all(True):
        for attr in list(tag.attrs):
            if attr.lower().startswith('on'):del tag[attr]
        if tag.name=='img' and str(tag.get('src','')).startswith('data:'):tag.attrs.pop('src',None)
    s.title.string=(p.seo_title or name)+' | Accom by Emlen'
    for key,value in [('description',p.meta_description or p.description[:160]),('robots','noindex,nofollow' if preview else 'noindex,follow')]:
        el=s.find('meta',attrs={'name':key})
        if el:el['content']=value
        else:s.head.append(s.new_tag('meta',attrs={'name':key,'content':value}))
    for el in s.select('link[rel=canonical]'):el.decompose()
    s.head.append(s.new_tag('link',attrs={'rel':'canonical','href':public_url.rstrip('/')+'/property/'+quote(p.slug,safe='')}))
    put(s,'.property-heading h1',name);put(s,'.property-address',address);put(s,'.rail-property-name',name)
    put(s,'#property-story-heading','About '+name);put(s,'.about-editorial-lede',p.description)
    photos=[v for v in (p.gallery or []) if IMAGE_URL.fullmatch(str(v.get('url','')))]
    grid=clear(s,'#weGalGrid');grid['data-count']=str(min(5,len(photos)))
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
    for value in (p.highlights or [])[:10]:node(s,chips,'li',value,**{'class':'about-feature-pill'})
    if not p.highlights:chips.decompose()
    # The full description is already rendered in the section; do not expose the old prototype overlay.
    if len(p.description or '')>160:
        put(s,'.about-editorial-lede',(p.description or '')[:160].rsplit(' ',1)[0]+'…')
        dialog=node(s,s.body,'dialog',id='aeV2About',**{'class':'ae-v2-dialog'})
        node(s,dialog,'button','×',type='button',**{'data-dialog-close':'','class':'ae-v2-close','aria-label':'Close description'})
        node(s,dialog,'h2','About '+name);node(s,dialog,'p',p.description)
        if address:node(s,dialog,'p',address)
        if p.highlights:
            highlights=node(s,dialog,'ul')
            for item in p.highlights:node(s,highlights,'li',item)
        if p.amenities:
            node(s,dialog,'h3','Amenities')
            amenities_list=node(s,dialog,'ul')
            for item in p.amenities:node(s,amenities_list,'li',item)
        if p.landmarks:
            node(s,dialog,'h3','Nearby landmarks')
            for item in p.landmarks:node(s,dialog,'p',' · '.join(x for x in [item.get('name'),item.get('detail')] if x))
        trigger=s.select_one('#aboutViewMore');trigger['aria-controls']='aeV2About';trigger['data-open-dialog']='aeV2About'
    else:remove(s,'.about-editorial-actions')
    offers=clear(s,'.ae-ticket-list')
    remove(s,'#offers .ae-ticket-footer')
    for offer in p.offers or []:
        row=node(s,offers,'li',**{'class':'ae-ticket-row'})
        button=node(s,row,'button',type='button',**{'class':'ae-ticket-offer','data-enquire':'','data-offer':offer.get('title','')})
        node(s,button,'span','%',**{'class':'ae-ticket-icon','aria-hidden':'true'})
        copy=node(s,button,'span',**{'class':'ae-ticket-copy'})
        node(s,copy,'strong',offer.get('title',''))
        if offer.get('description'):node(s,copy,'span',' '+offer['description'])
        if offer.get('valid_until'):node(s,copy,'small',' Valid until '+offer['valid_until'])
        node(s,button,'span','›',**{'class':'ae-ticket-arrow','aria-hidden':'true'})
    if not p.offers:empty(s,offers,'Ask our team about current offers.')
    amenities=clear(s,'.amx-groups')
    group=node(s,amenities,'section',**{'class':'amx-group'})
    node(s,group,'h3','Property amenities')
    items=node(s,group,'div',**{'class':'amx-grid','role':'list'})
    for value in p.amenities or []:node(s,items,'div',value,**{'class':'amx-item','role':'listitem'})
    if not p.amenities:empty(s,items,'Ask about available facilities.')
    remove(s,'#amenities button,#amenities dialog')
    if len(p.amenities or [])>6:
        more=node(s,s.body,'dialog',id='aeV2Amenities',**{'class':'ae-v2-dialog'})
        node(s,more,'button','×',type='button',**{'data-dialog-close':'','class':'ae-v2-close','aria-label':'Close amenities'});node(s,more,'h2','All amenities')
        listing=node(s,more,'ul')
        for value in p.amenities:node(s,listing,'li',value)
        for item in items.select('.amx-item')[6:]:item.decompose()
        node(s,amenities,'button','View all amenities',type='button',**{'class':'outline-button','data-open-dialog':'aeV2Amenities'})
    # Construct the map only from the stored property address.
    loc=s.select_one('.ae-location-grid')
    card=loc.select_one('.ae-location-card')
    put(s,'.ae-location-map-head h3',name)
    frame=clear(s,'.ae-location-frame')
    if address and not preview:
        node(s,frame,'iframe',title='Map of '+name,src='https://maps.google.com/maps?q='+quote(address)+'&z=15&output=embed',loading='lazy',referrerpolicy='no-referrer')
    else:
        empty(s,frame,'Map for '+address if address else 'Enter the property address to display its map.')
    landmarks=clear(s,'.ae-location-landmark-list')
    for item in p.landmarks or []:
        destination=', '.join(x for x in [item.get('name',''),p.city,p.country] if x)
        row=node(s,landmarks,'a' if address else 'div',**({'href':map_directions(address,destination),'target':'_blank','rel':'noopener noreferrer','class':'ae-location-landmark'} if address else {'class':'ae-location-landmark'}))
        label=node(s,row,'div',**{'class':'ae-location-landmark-text'})
        node(s,label,'strong',item.get('name',''))
        node(s,row,'span',item.get('detail',''),**{'class':'ae-location-time'})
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
            node(s,row,'a',item.get('name',''),href=map_directions(address,destination),target='_blank',rel='noopener noreferrer') if address else node(s,row,'strong',item.get('name',''))
            node(s,row,'span',item.get('detail',''))
    elif view_all:view_all.decompose()
    rail=clear(s,'.rail-nearby-list');put(s,'.rail-nearby-header strong','Nearby landmarks');put(s,'.rail-nearby-header span','')
    for button in s.select('.save-toggle'):button['aria-label']='Save '+name
    remove(s,'.heading-actions .save-toggle')
    for item in (p.landmarks or [])[:3]:
        row=node(s,rail,'div',**{'class':'rail-walk-row'});node(s,row,'span','•',**{'class':'rail-walk-marker','aria-hidden':'true'});node(s,row,'span',item.get('name',''));node(s,row,'strong',item.get('detail',''))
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
        facts=node(s,body,'div',**{'class':'room-facts'})
        for feature in features.split(' · '):node(s,facts,'span',feature)
        illustrative=preview and bool(p.is_demo) and any(t.get('illustrative') for t in r.get('tenancies',[]))
        amount=effective_room_rate(r,preview and bool(p.is_demo))
        detail={'id':r['id'],'name':r['name'],'type':r['room_type'],'details':r.get('details') or '', 'features':features,'price':rate(amount,r['currency'],r['price_period']),'image':r.get('image_url') if IMAGE_URL.fullmatch(str(r.get('image_url') or '')) else '', 'tenancies':[]}
        room_details.append(detail)
        tenancy=node(s,body,'div',**{'class':'room-tenancy-row'})
        dates=node(s,tenancy,'div',**{'class':'room-tenancy-dates'})
        pricing=node(s,tenancy,'div',**{'class':'room-term-price'})
        node(s,pricing,'span','Weekly rate' if r['price_period']=='week' else 'Rate')
        node(s,pricing,'strong',rate(amount,r['currency'],r['price_period']),**{'class':'ae-v2-rate'})
        for t in r.get('tenancies',[]):
            if t.get('illustrative') and not illustrative:continue
            line=' · '.join(str(v) for v in [str(t['weeks'])+' weeks' if t.get('weeks') else '',t.get('start'),t.get('end')] if v)
            weekly=t.get('weekly') if t.get('weekly') is not None else amount if r['price_period']=='week' else None
            if weekly is not None and (amount is not None or illustrative):
                line+=' · '+rate(weekly,r['currency'],'week')
                total=contract_total({**t,'weekly':weekly},r['currency'],r['price_period'])
                if total is not None:line+=' · '+rate(total,r['currency'],'contract').replace(' / contract',' total')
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
    for prefix,parent,records in [('rules',rules,p.policies or []),('payments',payments,getattr(p,'payment_policies',[]) or [])]:
        for i,item in enumerate(records):
            key=f'aeV2Policy-{prefix}-{i}'
            row=node(s,parent,'article',**{'class':'policy-item'})
            content=node(s,row,'div');node(s,content,'h3',item.get('question',''));node(s,content,'p',item.get('answer',''))
            node(s,row,'button','View more',type='button',**{'class':'policy-more','data-open-dialog':key,'aria-controls':key})
            dialog=node(s,s.body,'dialog',id=key,**{'class':'ae-v2-dialog'})
            node(s,dialog,'button','×',type='button',**{'class':'ae-v2-close','data-dialog-close':'','aria-label':'Close policy'})
            node(s,dialog,'h2',item.get('question',''));node(s,dialog,'p',item.get('answer',''))
    if not rules.contents:empty(s,rules,'Ask for the current house rules and cancellation terms.')
    if not payments.contents:empty(s,payments,'Ask for current payment schedules, fees and deposit terms.')
    questions=clear(s,'#faqList');faq(s,questions,p.faq or [])
    if not p.faq:empty(s,questions,'Contact our team with your questions.')
    remove(s,'#faqs button')
    if len(p.faq or [])>5:
        more=node(s,s.body,'dialog',id='aeV2Faqs',**{'class':'ae-v2-dialog'})
        node(s,more,'button','×',type='button',**{'data-dialog-close':'','class':'ae-v2-close','aria-label':'Close FAQs'});node(s,more,'h2','All FAQs');faq(s,more,p.faq)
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
    remove(s,'.page-footer p')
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
    if preview:
        notice=s.new_tag('p',attrs={'class':'ae-v2-preview','role':'status'});notice.string='Staff preview — template examples, verify before publication; enquiries disabled' if p.is_demo else 'Staff preview — enquiries disabled';s.body.insert(0,notice)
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
    s.head.append(style)
    return str(s)

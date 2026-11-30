"""Database-backed public listing archive, retaining the approved Skill Salazar shell."""
from pathlib import Path
from functools import lru_cache
from urllib.parse import quote
import re
from bs4 import BeautifulSoup
from page_content import IMAGE_URL
from location_binding import address_text

@lru_cache(maxsize=1)
def source():
    return (Path(__file__).with_name('cms_references')/'archive-latest.html').read_text(encoding='utf-8')

def city_slug(city):
    return re.sub(r'[^a-z0-9]+','-',city.lower()).strip('-')[:120]

def _node(soup,parent,tag,text=None,**attrs):
    node=soup.new_tag(tag,attrs=attrs)
    if text is not None:node.string=str(text)
    parent.append(node)
    return node

def _card(soup,parent,p):
    name=str(p['name'])
    link='/property/'+quote(p['slug'],safe='')
    price=p.get('from_price')
    period=p.get('price_period') or 'week'
    currency=p.get('currency') or 'GBP'
    types=p.get('room_types',[])
    bills=p.get('bills_included',False)
    images=[v for v in p.get('gallery',[]) if isinstance(v,dict) and IMAGE_URL.fullmatch(str(v.get('url','')))]
    card=_node(soup,parent,'article',None,**{'class':'property','data-id':str(p['id']),'data-name':name,
        'data-search':' '.join(str(p.get(k) or '') for k in ('name','city','address','postcode','university')),
        'data-types':'|'.join(types),'data-bills':'yes' if bills else '',
        'data-price':str(price) if price is not None and currency=='GBP' and period=='week' else '',
        'data-rate':str(price) if price is not None else '', 'data-currency':currency,'data-period':period})
    media=_node(soup,card,'div',None,**{'class':'media'})
    anchor=_node(soup,media,'a',None,href=link,**{'aria-label':'View '+name})
    if images:
        _node(soup,anchor,'img',None,src=images[0]['url'],alt=images[0].get('alt') or name,loading='lazy',decoding='async')
        if len(images)>1:
            for img in images[1:8]:
                _node(soup,anchor,'span',None,hidden='',**{'data-photo-src':img['url'],'data-photo-alt':img.get('alt') or name})
            for direction,label,klass in [('-1','Previous photo','prev'),('1','Next photo','next')]:
                _node(soup,media,'button','‹' if direction=='-1' else '›',type='button',**{'class':'photo-control '+klass,'data-photo':direction,'aria-label':label})
    else:_node(soup,anchor,'div','Photos coming soon',**{'class':'ae-photo-empty'})
    content=_node(soup,card,'div',None,**{'class':'property-content'})
    top=_node(soup,content,'div',None,**{'class':'property-top'})
    title=_node(soup,top,'div')
    h3=_node(soup,title,'h3')
    _node(soup,h3,'a',name,href=link)
    address=address_text(*(p.get(k,'') for k in ('address','city','postcode','country')))
    _node(soup,title,'p',address,**{'class':'address'})
    _node(soup,top,'button','♡',type='button',**{'class':'icon-btn save','data-save':'','aria-label':'Save '+name,'aria-pressed':'false'})
    if p.get('university'):_node(soup,content,'div',p['university'],**{'class':'facts'})
    chips=_node(soup,content,'div',None,**{'class':'chips'})
    for value in types:_node(soup,chips,'span',value,**{'class':'chip'})
    if bills:_node(soup,chips,'span','✓ Bills included',**{'class':'chip bills'})
    for value in p.get('highlights',[])[:3]:_node(soup,chips,'span',value,**{'class':'chip'})
    savings=p.get('cashback') or {}
    if savings.get('total'):
        _node(soup,content,'div','Cashback '+format(savings['total'],'.2f').rstrip('0').rstrip('.')+' GBP',**{'class':'facts'})
    foot=_node(soup,content,'div',None,**{'class':'foot'})
    rate=_node(soup,foot,'div',None,**{'class':'rate'})
    if price is not None:
        _node(soup,rate,'small','Starting from')
        symbol={'GBP':'£','EUR':'€','USD':'$'}.get(currency,currency+' ')
        _node(soup,rate,'strong',symbol+format(price,'.2f').rstrip('0').rstrip('.'))
        _node(soup,rate,'span',' / '+period)
    else:_node(soup,rate,'strong','Price on request')
    actions=_node(soup,foot,'div',None,**{'class':'actions'})
    _node(soup,actions,'button','Compare',type='button',**{'class':'compare','data-compare':'','aria-pressed':'false'})
    _node(soup,actions,'a','View details →',href=link,**{'class':'btn'})

def render_archive(properties,cities,public_url,city=None,indexable=True):
    soup=BeautifulSoup(source(),'html.parser')
    # All sample cards, hard-coded prices and non-verified savings claims are removed.
    cards=soup.select_one('#cards');cards.clear()
    for p in properties:_card(soup,cards,p)
    if not properties:_node(soup,cards,'p','No accommodation listings are currently published.',**{'class':'empty'})
    heading=soup.select_one('#archiveHeading');heading.clear();heading.append('Student accommodation')
    if city:
        heading.append(' ')
        _node(soup,heading,'span','in '+city,**{'class':'heading-place'})
    title='Student accommodation'+(' in '+city if city else '')+' | Accom by Emlen'
    soup.title.string=title
    for key,value in [('description','Explore published student accommodation'+(' in '+city if city else '')+'. Compare room types, current rates and locations.'),('robots','index,follow' if indexable else 'noindex,follow')]:
        el=soup.find('meta',attrs={'name':key})
        if el:el['content']=value
    canonical=public_url.rstrip('/')+'/listings'+('/'+city_slug(city) if city else '')
    soup.head.append(soup.new_tag('link',attrs={'rel':'canonical','href':canonical}))
    count=soup.select_one('#count');count.string=f'{len(properties)} '+('property' if len(properties)==1 else 'properties')
    note=soup.select_one('.ae-results-column .note')
    if note:note.decompose()
    ticket=soup.select_one('.ae-ticket-slot')
    if ticket:ticket.decompose()
    for el in soup.select('a[href]'):
        href=el['href']
        if href=='listing-archive.html':el['href']='/listings'
        elif href=='login.html':el['href']='/login'
        elif href=='listing-page-2.html':
            if 'Get help' in el.get_text(' ',strip=True):el['href']='/help'
            else:el.decompose()
        elif 'consult-expert' in href:el['href']='/help';el.attrs.pop('target',None)
    type_menu=soup.select_one('#typeMenu')
    if type_menu:
        for item in type_menu.select('[data-value]'):
            if item['data-value']:item.decompose()
        for value in sorted({t for p in properties for t in p.get('room_types',[])}):
            item=_node(soup,type_menu,'button',None,type='button',role='option',tabindex='-1',**{'aria-selected':'false','data-value':value})
            _node(soup,item,'span',value)
    hero=soup.select_one('.hero')
    if cities:
        nav=_node(soup,hero,'nav',None,**{'class':'ae-city-nav','aria-label':'Browse by city'})
        _node(soup,nav,'a','All cities',href='/listings')
        for slug,label in cities:
            el=_node(soup,nav,'a',label,href='/listings/'+slug)
            if city and city_slug(city)==slug:el['aria-current']='page'
    style=soup.new_tag('style')
    style.string=".ae-city-nav{display:flex;flex-wrap:wrap;gap:.5rem;margin-top:1rem}.ae-city-nav a{border:1px solid #e7e8e8;border-radius:2rem;padding:.4rem .85rem;font-size:.75rem}.ae-city-nav a[aria-current]{border-color:#ed2024;color:#ed2024}.ae-photo-empty{height:100%;min-height:10rem;display:grid;place-items:center;background:#f4f4f4;color:#666}.ae-guidance-card .ae-guidance-pills li{opacity:1!important;transform:none!important}.ae-guidance-card .ae-guidance-cta{opacity:1!important}.property[hidden]{display:none!important}.ae-results-column .empty{padding:2rem}.ae-guidance-rail .ae-guidance-card{min-height:0}.ae-guidance-cta{white-space:normal}"
    soup.head.append(style)
    soup.body.append(soup.new_tag('script',attrs={'src':'/archive-assets/archive.js','defer':''}))
    return str(soup)

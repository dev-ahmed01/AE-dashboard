"""Unpublished Accom page samples extracted from the approved master template.

These are *illustrative and unverified*, not facts about a newly created property.
They are offered to the editor only; opening a draft never writes to the DB.
"""
from functools import lru_cache
from pathlib import Path
import re
import base64
from bs4 import BeautifulSoup

MASTER = Path(__file__).with_name("property_master.html")
ASSETS = "/accom-template/assets/"

@lru_cache(maxsize=1)
def template_sample():
    soup = BeautifulSoup(MASTER.read_text(encoding="utf-8"), "html.parser")
    def text(selector):
        element = soup.select_one(selector)
        return element.get_text(" ", strip=True) if element else ""
    city = text(".crumbs a[href='#location']")
    full_address = text(".property-address")
    postcode_match = re.search(r"\b[A-Z]{1,2}[0-9][A-Z0-9]?\s*[0-9][A-Z]{2}\b", full_address, re.I)
    postcode = postcode_match.group(0).upper() if postcode_match else ""
    address = full_address
    if postcode:
        address = re.sub(r",?\s*" + re.escape(postcode) + r"\s*$", "", address, flags=re.I)
    if city and address.endswith(", " + city):
        # Match the master template's own conventional property address layout.
        address = address[:-(len(city) + 2)]
    facts = soup.select("#overview .overview-facts > div")
    amenities = [item.get_text(" ", strip=True) for item in soup.select("#amenities .amenity-list span")]
    def qa(selector):
        result = []
        for entry in soup.select(selector):
            title = entry.select_one("summary")
            paragraph = entry.select_one("p")
            if title and paragraph:
                # The disclosure's plus sign belongs to the control, not its text.
                question = title.get_text(" ", strip=True).rstrip(" +").strip()
                if question:
                    result.append({"question": question, "answer": paragraph.get_text(" ", strip=True)})
        return result
    landmarks = []
    for node in soup.select("#location .landmark-row"):
        label = node.select_one("span")
        detail = node.select_one("strong")
        if label:
            landmarks.append({"name": label.get_text(" ", strip=True),
                              "detail": detail.get_text(" ", strip=True) if detail else ""})
    # These are the same illustrative, local assets the approved demo seed uses.
    # Do not substitute real listing photos or invent an image source.
    photo_specs = [
        ("ensuite.webp", "Furnished en suite room"),
        ("lounge.webp", "Shared lounge"),
        ("studio.webp", "Studio room"),
        ("study.webp", "Shared study space"),
    ]
    gallery = [
        {"url": ASSETS + filename,
         "alt": "Illustrative " + label + " — not a verified property photograph",
         "category": "Rooms" if i in (0, 2) else "Shared spaces",
         "layout": "large" if i == 0 else "regular"}
        for i, (filename, label) in enumerate(photo_specs)
    ]
    university = next((item["name"] for item in landmarks if "University" in item["name"]), "")
    return {
        "city": city, "country": "United Kingdom", "address": address,
        "postcode": postcode, "university": university,
        "description": text("#overview .intro-text"),
        "highlights": [f.select_one("strong").get_text(" ", strip=True) for f in facts if f.select_one("strong")],
        "highlight_descriptions": [f.select_one("p").get_text(" ", strip=True) if f.select_one("p") else "" for f in facts if f.select_one("strong")],
        "amenities": amenities,
        "gallery": gallery,
        "policies": qa("#rules .disclosure-list details"),
        "faq": qa("#faqList details"),
        "landmarks": landmarks,
    }

def should_autofill_template(p):
    """Only untouched demonstrator drafts get unverified example data automatically."""
    name = str(getattr(p, "name", ""))
    if getattr(p, "published", False):
        return False
    if not (bool(getattr(p, "is_demo", False)) or re.fullmatch(r"demo[ _-]*[0-9]+", name, flags=re.I)):
        return False
    return not any(str(getattr(p, field, "") or "").strip() for field in ("city", "address", "university", "postcode"))


@lru_cache(maxsize=1)
def listing2_sample():
    """Use literal visible values from the approved Listing Page 2 snapshot."""
    soup=BeautifulSoup((Path(__file__).with_name('cms_references')/'property-reference-20261129.html').read_text(encoding='utf-8'),'html.parser')
    def value(root,selector):
        el=root.select_one(selector)
        return el.get_text(' ',strip=True) if el else ''
    full=value(soup,'.property-address')
    city=full.split(',')[1].strip() if len(full.split(','))>=3 else ''
    match=re.search(r'\b[A-Z]{1,2}[0-9][A-Z0-9]?\s*[0-9][A-Z]{2}\b',full,re.I)
    postcode=match.group(0).upper() if match else ''
    address=full
    if postcode:address=re.sub(r',?\s*'+re.escape(postcode)+r'\s*$','',address,flags=re.I)
    if city and address.endswith(', '+city):address=address[:-(len(city)+2)]
    landmarks=[{'name':value(el,'.ae-location-landmark-text strong'),'detail':value(el,'.ae-location-time'),'popup_only':False} for el in soup.select('.ae-location-landmark-list .ae-location-landmark')]
    landmarks=[x for x in landmarks if x['name']]
    by_name={x['name'].casefold():x for x in landmarks}
    for group in soup.select('#aeLandmarksDialog .ae-landmark-category'):
        category=value(group,'h3')
        for el in group.select('.ae-landmark-entry'):
            name=value(el,'.ae-landmark-select strong');detail=value(el,'.ae-landmark-select small')
            if not name:continue
            key=name.casefold()
            record=by_name.setdefault(key,{'name':name,'detail':detail,'popup_only':True})
            record['category']=category
            if not record['detail']:record['detail']=detail
    landmarks=list(by_name.values())
    def policies(section):
        return [{'question':value(el,'h3'),'answer':value(el,'p'),'popup':'\n'.join(x.get_text(' ',strip=True) for x in soup.select('#policy-'+section[1:]+'-'+str(i+1)+' li'))} for i,el in enumerate(soup.select(section+' .policy-item')) if value(el,'h3')]
    categories=['En suites','Shared spaces','Studios','Shared spaces','Exterior']
    gallery=[{'url':f'/api/template-assets/listing2/{i+1}','alt':el.get('alt') or 'Illustrative accommodation photo','category':categories[i],'layout':'large' if i==0 else 'regular'} for i,el in enumerate(soup.select('#weGalGrid img')[:5])]
    from listing_icons import amenity_defaults
    import json
    meta=[]
    for cat in ('special','bills','common'):
        visible={el.get_text(' ',strip=True) for el in soup.select('.amx-group-'+cat+' .amx-item')}
        for group in soup.select('#amenitiesDialog [data-amx-category="'+cat+'"] .ae-amx-subcategory'):
            for el in group.select('li'):
                name=el.get_text(' ',strip=True);_,_,ic=amenity_defaults(name)
                meta.append({'name':name,'category':cat,'group':value(group,'h3'),'icon':'check','popup_only':name not in visible})
    return {
        'content_overrides':{'amenities.meta':json.dumps(meta,ensure_ascii=False),'overview.popup_title':value(soup,'#aboutDetailTitle'),'overview.popup_body':'\n\n'.join(el.get_text(' ',strip=True) for el in soup.select('#aboutDetailsDialog .about-detail-reading h3,#aboutDetailsDialog .about-detail-reading p'))[:12000]},
        'city':city,'country':'United Kingdom','address':address,'postcode':postcode,
        'university':next((x['name'] for x in landmarks if 'University' in x['name']),''),
        'description':'\n\n'.join([value(soup,'.about-editorial-lede'),value(soup,'#aboutDetailLead'),*[el.get_text(' ',strip=True) for el in soup.select('#aboutDetailsDialog .about-detail-reading > section:first-child > p')]]),
        'highlights':[el.get_text(' ',strip=True) for el in soup.select('.about-feature-pills li')],
        'highlight_descriptions':[],
        'amenities':list(dict.fromkeys(x['name'] for x in meta)),
        'gallery':gallery,'landmarks':landmarks,
        'policies':policies('#rules'),'payment_policies':policies('#payments'),
        'offers':[{'title':el.get('data-offer') or value(el,'.ae-ticket-copy'),'description':value(el,'.ae-ticket-copy'),'icon':'tag','more':bool(el.find_parent('li').has_attr('hidden'))} for el in soup.select('#offers .ae-ticket-offer')],
        'faq':[{'question':value(el,'summary'),'answer':value(el,'.ae-faq-a')} for el in soup.select('#faqList details,#aeFaqDialog details')],
    }

def should_prefill_listing2(p):
    """Only entirely untouched unpublished drafts; never overwrite entered details."""
    if getattr(p,'published',False):return False
    return not any(getattr(p,key,None) for key in ('city','address','postcode','university','description','gallery','highlights','amenities','landmarks','policies','payment_policies','offers','faq','reviews','rooms'))


@lru_cache(maxsize=5)
def listing2_photo(index):
    if not 1<=index<=5:raise ValueError('Unknown template photo')
    soup=BeautifulSoup((Path(__file__).with_name('cms_references')/'property-reference-20261129.html').read_text(encoding='utf-8'),'html.parser')
    image=soup.select('#weGalGrid img')[index-1]
    src=image.get('src','')
    prefix='data:image/webp;base64,'
    if not src.startswith(prefix):raise ValueError('Unexpected template image')
    raw=base64.b64decode(src[len(prefix):],validate=True)
    if len(raw)>2_000_000 or raw[:4]!=b'RIFF' or raw[8:12]!=b'WEBP':raise ValueError('Invalid template image')
    return raw


def listing2_room_samples():
    """Literal room examples from listing-page-2.html (7f0e9f5e).
    The source explicitly marks its prices and dates illustrative.
    """
    rows=[
        ('Saver En Suite','En suite','12 m² (approx.)','Shared kitchen',315,44,'15/07/28',1),
        ('Silver En Suite','En suite','14–16 m² (approx.)','Shared kitchen',325,44,'15/07/28',None),
        ('Gold En Suite','En suite','14–16 m² (approx.)','Shared kitchen',345,44,'15/07/28',None),
        ('Platinum En Suite','En suite','18 m² (approx.)','Shared kitchen',365,51,'02/09/28',None),
        ('Silver Studio','Studio','14–16 m² (approx.)','Private kitchen',395,51,'02/09/28',3),
    ]
    return [{'name':name,'room_type':kind,'details':size,'kitchen':kitchen,'bathroom':'Private bathroom',
        'price':price,'currency':'GBP','price_period':'week','availability':'enquire',
        'image_url':f'/api/template-assets/listing2/{photo}' if photo else '',
        'image_alt':'Original illustrative template room' if photo else '',
        'tenancies':[{'weeks':weeks,'start':'11/09/27','end':end,'weekly':None,'availability':'Confirm availability','illustrative':True}]}
        for name,kind,size,kitchen,price,weeks,end,photo in rows]

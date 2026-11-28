"""Safe, section-local authored canvas layers; no user HTML, CSS or scripts."""
import re
from page_content import IMAGE_URL, LINK_URL

CANVAS_SECTIONS=('overview','about','tours','amenities','rules','payments','floorplan','neighbourhood','faqs','location','reviews')
KINDS={'text','image','button','shape'}
FIELDS={'id','section','kind','text','url','alt','x','y','width','height','font_size','color','background','radius','hidden','locked'}

def valid_blocks(value):
    if not isinstance(value,list) or len(value)>60:
        raise ValueError('Maximum 60 custom layers per property')
    seen=set()
    result=[]
    for item in value:
        if not isinstance(item,dict) or set(item)!=FIELDS:
            raise ValueError('Invalid custom layer fields')
        block=dict(item)
        ident=block['id']
        if not isinstance(ident,str) or not re.fullmatch(r'[a-f0-9-]{36}',ident) or ident in seen:
            raise ValueError('Invalid or duplicate custom layer ID')
        seen.add(ident)
        if block['section'] not in CANVAS_SECTIONS or block['kind'] not in KINDS:
            raise ValueError('Unsupported custom layer section or type')
        for key,low,high in [('x',0,95),('y',0,95),('width',5,100),('height',5,100),('font_size',12,48),('radius',0,50)]:
            if type(block[key]) not in (int,float) or not low<=block[key]<=high:
                raise ValueError('Invalid custom layer geometry or typography')
        if block['x']+block['width']>100.00001 or block['y']+block['height']>100.00001:
            raise ValueError('Custom layers must remain inside their canvas')
        for key,length in [('text',1500),('url',2048),('alt',240)]:
            if not isinstance(block[key],str) or len(block[key])>length:
                raise ValueError('Invalid custom layer content')
        for key in ('color','background'):
            if not isinstance(block[key],str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',block[key]):
                raise ValueError('Invalid custom layer colour')
        if any(type(block[key]) is not bool for key in ('hidden','locked')):
            raise ValueError('Invalid custom layer flags')
        url=block['url']
        if block['kind']=='image' and url and not IMAGE_URL.fullmatch(url):
            raise ValueError('Invalid image URL')
        if block['kind']=='button' and url and not LINK_URL.fullmatch(url):
            raise ValueError('Invalid button destination')
        if block['kind'] in ('text','shape') and url:
            raise ValueError('This layer does not support URLs')
        if sum(b['section']==block['section'] for b in result)>=20:
            raise ValueError('Maximum 20 layers per section')
        result.append(block)
    return result

def render_blocks(soup, blocks, preview=False):
    try:blocks=valid_blocks(blocks or [])
    except (ValueError,TypeError):return
    if not blocks:return
    css=soup.new_tag('style')
    css.string=('.ae-custom-canvas{position:relative;isolation:isolate;aspect-ratio:2/1;'
                'min-height:12rem;margin:1.5rem 0;overflow:hidden;border-radius:12px;container-type:inline-size}'
                '.ae-custom-layer{position:absolute;box-sizing:border-box;overflow:hidden;display:flex;'
                'align-items:center;justify-content:center;text-align:center;overflow-wrap:anywhere;white-space:pre-wrap;'
                'line-height:1.25;padding:0 .25em;text-decoration:none}'
                '.ae-custom-layer img{width:100%;height:100%;object-fit:cover;display:block}'
                '@media(max-width:600px){.ae-custom-canvas{aspect-ratio:4/3}}')
    soup.head.append(css)
    for section in CANVAS_SECTIONS:
        items=[b for b in blocks if b['section']==section and not b['hidden'] and (b['kind']!='image' or b['url'] or preview)]
        target=soup.select_one('#'+section)
        if not items or target is None:continue
        canvas=soup.new_tag('div',attrs={'class':'ae-custom-canvas','data-custom-section':section})
        for order,b in enumerate(items,1):
            kind=b['kind']
            tag='a' if kind=='button' and b['url'] and not preview else 'div'
            node=soup.new_tag(tag,attrs={'class':'ae-custom-layer ae-custom-'+kind,
                'style':f"left:{b['x']}%;top:{b['y']}%;width:{b['width']}%;height:{b['height']}%;z-index:{order};color:{b['color']};background:{b['background']};border-radius:{b['radius']}px;font-size:clamp(12px,{b['font_size']/7.5:.3f}cqw,{b['font_size']}px);"})
            if preview:node['data-ac-layer']='custom.'+b['id']
            if tag=='a':node['href']=b['url'];node['rel']='noopener noreferrer'
            if kind=='image':
                if b['url']:node.append(soup.new_tag('img',attrs={'src':b['url'],'alt':b['alt'],'loading':'lazy'}))
                elif preview:node.string='Choose an image'
            elif kind=='shape':node['aria-hidden']='true'
            else:node.string=b['text']
            canvas.append(node)
        target.insert_after(canvas)

"""Authenticated, non-persistent HTML previews for the approved Accom property template.

Never writes listing state or enables booking/enquiry submission. Only fields
used by the trusted built-in template are copied from an editor draft.
"""
from types import SimpleNamespace
import re
from decimal import Decimal,InvalidOperation
from original_runtime import render_property
from page_content import valid_styles
from custom_canvas import valid_blocks
from native_layout import validate_layout

TEXT_FIELDS = {
    'name', 'city', 'country', 'address', 'postcode', 'university',
    'description', 'seo_title', 'meta_description', 'canonical_override', 'review_source_url', 'tour_url', 
}
COLLECTIONS = {
    'highlights', 'highlight_descriptions', 'amenities', 'policies', 'payment_policies', 'ambassadors', 'faq', 'landmarks',
    'gallery', 'floorplans', 'offers', 'reviews',
}
WEB_IMAGE = re.compile(r'^https://[^\s<>"\']+$', re.I)
LOCAL_IMAGE = re.compile(r'^/(?:api/media/[1-9][0-9]*|api/template-assets/listing2/[1-5]|accom-template/assets/[a-z0-9_-]+\.(?:webp|jpg|png))$', re.I)


def _draft_list(key, value):
    if not isinstance(value, list):
        return []
    result = []
    for item in value[:80]:
        if key in ('highlights', 'highlight_descriptions', 'amenities'):
            if isinstance(item, str) and item.strip():
                result.append(item[:350])
            continue
        if not isinstance(item, dict):
            continue
        if key in ('gallery', 'floorplans'):
            url = str(item.get('url') or '').strip()
            if not (WEB_IMAGE.fullmatch(url) or LOCAL_IMAGE.fullmatch(url)):
                continue
            result.append({
                'url': url[:2048], 'alt': str(item.get('alt') or '')[:240],
                'category': str(item.get('category') or 'Photos')[:100],
                'layout': 'large' if item.get('layout') == 'large' else 'regular',
            })
            continue
        record = {}
        expected = {
            'policies': ('question', 'answer','popup'),
            'payment_policies': ('question', 'answer','popup'),
            'ambassadors': ('title', 'description', 'image_url', 'image_alt'),
            'faq': ('question', 'answer'),
            'landmarks': ('name', 'detail', 'category','icon'),
            'offers': ('title', 'description', 'highlight', 'icon'),
            'reviews': ('name', 'quote', 'source_url'),
        }.get(key, ())
        for field in expected:
            record[field] = str(item.get(field) or '')[:3500]
        if key=='offers' and isinstance(item.get('more'),bool):record['more']=item['more']
        if key=='landmarks':
            distance=item.get('distance')
            if type(distance) in (int,float) and 0<=distance<=100000:record['distance']=distance
            record['directions_url']=str(item.get('directions_url') or '')[:2048]
        if any(record.values()):
            result.append(record)
    return result


def draft_values(property_record, changes, snapshot):
    if not isinstance(changes, dict):
        changes = {}
    fields = (TEXT_FIELDS | COLLECTIONS | {'id', 'slug', 'noindex', 'nofollow', 'noarchive', 'noimageindex', 'nosnippet', 'is_demo', 'review_score', 'review_count', 'content_overrides', 'visual_styles', 'custom_layers', 'section_order'})
    transient = SimpleNamespace(**{key: getattr(property_record, key, None) for key in fields})
    for key in TEXT_FIELDS:
        value = changes.get(key)
        if isinstance(value, str):
            setattr(transient, key, value[:3500])
    for key in COLLECTIONS:
        if key in changes:
            setattr(transient, key, _draft_list(key, changes[key]))
    if 'section_order' in changes:
        try:transient.section_order=validate_layout(changes['section_order'])
        except ValueError:pass
    if isinstance(changes.get('content_overrides'), dict):
        transient.content_overrides = dict(list(changes['content_overrides'].items())[:600])
    if 'custom_layers' in changes:
        try:transient.custom_layers=valid_blocks(changes['custom_layers'])
        except (ValueError,TypeError):pass
    if 'visual_styles' in changes:
        try:transient.visual_styles=valid_styles(changes['visual_styles'])
        except ValueError:pass
    if isinstance(changes.get('is_demo'), bool):
        transient.is_demo = changes['is_demo']
    if isinstance(changes.get('noindex'), bool):
        transient.noindex = changes['noindex']
    if isinstance(changes.get('nofollow'), bool):
        transient.nofollow = changes['nofollow']
    for option in ('noarchive', 'noimageindex', 'nosnippet'):
        if isinstance(changes.get(option), bool):
            setattr(transient, option, changes[option])
    for key in ('review_score', 'review_count'):
        if key not in changes:continue
        value = changes.get(key)
        if value is None or isinstance(value, (int, float)):
            setattr(transient, key, value)
    snapshot = dict(snapshot)
    # Only override prices of rooms already belonging to this listing.
    edits=changes.get('room_price_updates')
    if isinstance(edits,list):
        overrides={}
        for row in edits[:100]:
            if not isinstance(row,dict) or type(row.get('id')) is not int:continue
            try:
                amount=None if row.get('price') is None else Decimal(str(row['price']))
                if amount is not None and (not amount.is_finite() or not 0<=amount<=10000000):continue
            except (InvalidOperation,ValueError):continue
            overrides[row['id']]=None if amount is None else float(amount)
        snapshot['rooms']=[{**room,'price':overrides[room['id']]} if room['id'] in overrides else room for room in snapshot.get('rooms',[])]
    for key in fields:
        if hasattr(transient, key) and key not in ('slug',):
            snapshot[key] = getattr(transient, key)
    return transient,snapshot


def render_draft(property_record, changes, snapshot, public_site_url):
    transient,snapshot=draft_values(property_record,changes,snapshot)
    return render_property(transient,snapshot,public_site_url,preview=True)

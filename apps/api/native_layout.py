"""Safe ordering and visibility for the native Listing Page 2 content sections."""
ORDER=('overview','offers','amenities','location','ambassadors','rooms','rules','payments','faqs','reviews','similar-properties')
REQUIRED={'overview','rooms','rules','payments'}
def validate_layout(value):
    if not isinstance(value,list) or any(not isinstance(v,str) for v in value):raise ValueError('Invalid section list')
    if len(value)!=len(set(value)) or not set(value)<=set(ORDER):raise ValueError('Invalid or duplicate sections')
    if value and not REQUIRED<=set(value):raise ValueError('Required property sections cannot be removed')
    return value
def apply_layout(soup,value):
    if not value:return
    order=validate_layout(value)
    nodes={key:soup.find(id=key) for key in ORDER}
    nodes={k:n for k,n in nodes.items() if n is not None}
    if not nodes:return
    parent=next(iter(nodes.values())).parent
    if any(n.parent is not parent for n in nodes.values()):return
    for key in list(nodes):
        if key not in order:
            nodes.pop(key).decompose()
            for link in soup.select('a[href="#'+key+'"]'):link.decompose()
    markers=[]
    for key,n in nodes.items():
        marker=soup.new_tag('span',attrs={'hidden':''})
        n.replace_with(marker);markers.append(marker)
    for marker,key in zip(markers,[k for k in order if k in nodes]):
        marker.replace_with(nodes[key])

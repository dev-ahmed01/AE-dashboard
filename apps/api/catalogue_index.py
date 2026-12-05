"""Transactionally maintained catalogue projection and SQL faceted search.

The projection is derived exclusively from a publication snapshot. Live room
withdrawals and price freshness are checked in SQL on every request. No
search-time writes, external search service or manually maintained tags.
"""
from datetime import date, timedelta
from types import SimpleNamespace
import sqlalchemy as sa
from catalogue_search import project, _room_requested, ROOM_AMENITIES, ACCESSIBILITY
from catalogue_vocabulary import key

FEATURES = tuple(sorted(ROOM_AMENITIES))
FACETS = ('city','university','room_type','amenities','bills','move_in_month','duration','accessibility','occupancy','pets','instalments','guarantor','student_type','sharing','locality','guests','commute_destination')

def install(metadata):
    global prop, candidate, facet, route, live_property, live_room
    live_property = metadata.tables['properties']
    live_room = metadata.tables['rooms']
    prop = sa.Table('catalogue_property_index', metadata,
        sa.Column('property_id',sa.Integer,sa.ForeignKey('properties.id',ondelete='CASCADE'),primary_key=True),
        sa.Column('version',sa.Integer,nullable=False),
        sa.Column('name',sa.String(250),nullable=False),
        sa.Column('name_key',sa.String(250),nullable=False),
        sa.Column('slug',sa.String(240),nullable=False),
        sa.Column('city',sa.String(120),nullable=False),
        sa.Column('city_key',sa.String(120),nullable=False,index=True),
        sa.Column('country',sa.String(100),nullable=False),
        sa.Column('address',sa.Text,nullable=False),
        sa.Column('postcode',sa.String(40),nullable=False),
        sa.Column('search_text',sa.Text,nullable=False),
        sa.Column('bills',sa.String(12),index=True),
        sa.Column('pets',sa.Boolean),
        sa.Column('guests',sa.Boolean),
        sa.Column('locality',sa.String(250)),
        sa.Column('locality_key',sa.String(250),index=True),
        sa.Column('rating',sa.Numeric(3,1)),
        sa.Column('gallery',sa.JSON,nullable=False))
    candidate = sa.Table('catalogue_candidate_index',metadata,
        sa.Column('id',sa.Integer,primary_key=True),
        sa.Column('property_id',sa.Integer,sa.ForeignKey('catalogue_property_index.property_id',ondelete='CASCADE'),nullable=False,index=True),
        sa.Column('room_id',sa.Integer,sa.ForeignKey('rooms.id',ondelete='CASCADE'),nullable=False,index=True),
        sa.Column('tenancy_index',sa.Integer),
        sa.Column('room_type',sa.String(30),index=True),
        sa.Column('size',sa.Numeric(10,2)),
        sa.Column('flat_residents',sa.Integer),
        sa.Column('individual',sa.Boolean,nullable=False),
        sa.Column('couples',sa.Boolean,nullable=False),
        sa.Column('group_booking',sa.Boolean,nullable=False,server_default=sa.false()),
        sa.Column('instalments',sa.Integer,index=True),
        sa.Column('guarantor',sa.String(40)),
        sa.Column('student_type',sa.String(30)),
        sa.Column('sharing',sa.String(30)),
        *(sa.Column(f,sa.Boolean,nullable=False) for f in FEATURES),
        sa.Column('currency',sa.String(3),nullable=False),
        sa.Column('period',sa.String(12),nullable=False),
        sa.Column('rate',sa.Numeric(12,2)),
        sa.Column('checked',sa.Date,index=True),
        sa.Column('start',sa.Date,index=True),
        sa.Column('end',sa.Date),
        sa.Column('duration',sa.String(20)),
        sa.Index('ix_catalogue_candidate_rate','currency','period','rate'),
        sa.Index('ix_catalogue_candidate_property_type','property_id','room_type'))
    facet = sa.Table('catalogue_property_facet',metadata,
        sa.Column('property_id',sa.Integer,sa.ForeignKey('catalogue_property_index.property_id',ondelete='CASCADE'),primary_key=True),
        sa.Column('kind',sa.String(20),primary_key=True),
        sa.Column('value',sa.String(240),primary_key=True),
        sa.Column('label',sa.String(240),nullable=False),
        sa.Index('ix_catalogue_facet_lookup','kind','value','property_id'))
    route=sa.Table('catalogue_commute_index',metadata,
        sa.Column('id',sa.Integer,primary_key=True),
        sa.Column('property_id',sa.Integer,sa.ForeignKey('catalogue_property_index.property_id',ondelete='CASCADE'),nullable=False,index=True),
        sa.Column('destination',sa.String(340),nullable=False),
        sa.Column('destination_key',sa.String(340),nullable=False),
        sa.Column('mode',sa.String(12),nullable=False),
        sa.Column('minutes',sa.Integer,nullable=False),
        sa.Column('checked',sa.Date,nullable=False),
        sa.Index('ix_catalogue_commute_lookup','destination_key','mode','minutes'))
    return (prop,candidate,facet,route)

def clear(db, property_id):
    for table in (route,facet,candidate,prop):
        db.execute(sa.delete(table).where(table.c.property_id==property_id))

def sync(db, p):
    """Call within the same transaction that updates the approved version."""
    clear(db,p.id)
    raw=p.published_snapshot
    if not p.published or p.archived or not isinstance(raw,dict) or raw.get('is_demo') or p.published_version is None:
        return
    # Deliberately use approved room data, including rooms currently withdrawn.
    # The query joins live rooms so a restored approved room becomes eligible
    # without exposing new draft prices or features.
    live_ids={r.id for r in p.rooms}
    snapshot=SimpleNamespace(**{**raw,'id':p.id,
        'rooms':[SimpleNamespace(**r) for r in raw.get('rooms',[]) if r.get('id') in live_ids]})
    record=project(snapshot,index_mode=True)
    db.execute(sa.insert(prop),dict(property_id=p.id,version=p.published_version,
        name=record['name'],name_key=key(record['name']),slug=record['slug'],
        city=record['city'],city_key=key(record['city']),country=record['country'] or '',
        address=record['address'] or '',postcode=record['postcode'] or '',
        search_text=key(' '.join(str(v or '') for v in (record['name'],record['city'],record['address'],record['postcode'],*record['universities'].values()))),
        bills=record['bills'],pets=record['pets'],guests=record['guests'],locality=record['locality'],locality_key=key(record['locality']) or None,rating=record['rating'],gallery=record['gallery']))
    attributes=[dict(property_id=p.id,kind='university',value=k,label=v) for k,v in record['universities'].items()]
    attributes.extend(dict(property_id=p.id,kind='amenities',value=v,label=v) for v in sorted(record['amenities']))
    if attributes:
        db.execute(sa.insert(facet),attributes)
    if record['commutes']:
        db.execute(sa.insert(route),[dict(property_id=p.id,destination=v['destination'],destination_key=key(v['destination']),mode=v['mode'],minutes=v['minutes'],checked=v['checked']) for v in record['commutes']])
    rows=[]
    for c in record['candidates']:
        rows.append(dict(property_id=p.id,**{k:c[k] for k in ('room_id','tenancy_index','room_type','size','flat_residents','currency','period','rate','checked','start','end','duration','instalments','guarantor','student_type','sharing')},
            individual='individual' in c['occupancy'],couples='couples' in c['occupancy'],group_booking=c['group'],
            **{f:f in c['features'] for f in FEATURES}))
    if rows:
        db.execute(sa.insert(candidate),rows)

def _attribute_exists(kind,value):
    return sa.exists(sa.select(1).select_from(facet).where(facet.c.property_id==prop.c.property_id,
        facet.c.kind==kind,facet.c.value==value))

def _relations(s,today):
    p,c,lp,lr=prop.c,candidate.c,live_property.c,live_room.c
    conditions=[lp.published.is_(True),lp.archived.is_(False),lp.published_version==p.version]
    if s.property_ids is not None:conditions.append(p.property_id.in_(s.property_ids))
    if s.city:conditions.append(p.city_key==key(s.city))
    if s.university:conditions.append(_attribute_exists('university',key(s.university)))
    if s.q:conditions.append(p.search_text.contains(key(s.q),autoescape=True))
    if s.bills:conditions.append(p.bills==s.bills)
    if s.pets is not None:conditions.append(p.pets.is_(s.pets))
    if s.guests is not None:conditions.append(p.guests.is_(s.guests))
    if s.locality:conditions.append(p.locality_key==key(s.locality))
    if s.commute_destination:conditions.append(sa.exists(sa.select(1).select_from(route).where(route.c.property_id==p.property_id,route.c.destination_key==key(s.commute_destination),route.c.mode==s.commute_mode,route.c.minutes<=s.commute_max_minutes,route.c.checked>=today-timedelta(days=180),route.c.checked<=today)))
    for a in set(s.amenities)-ROOM_AMENITIES:
        conditions.append(_attribute_exists('amenities',a))
    eligible=sa.select(p.property_id).select_from(prop.join(live_property,lp.id==p.property_id)).where(*conditions).cte('eligible_properties')
    fresh=sa.and_(c.checked>=today-timedelta(days=30),c.checked<=today,c.currency==s.currency,c.period==s.period)
    rate=sa.case((fresh,c.rate),else_=None)
    start=sa.case((c.start>=today,c.start),else_=None)
    filters=[lr.active.is_(True),lr.availability=='available',
        sa.or_(c.tenancy_index.is_(None),sa.and_(sa.or_(c.start.is_(None),c.start>=today),sa.or_(c.end.is_(None),c.end>today)))]
    if s.room_type:filters.append(c.room_type==s.room_type)
    if s.min_room_size is not None:filters.append(c.size>=s.min_room_size)
    if s.max_flat_residents is not None:filters.append(c.flat_residents<=s.max_flat_residents)
    if s.occupancy:filters.append(c['group_booking' if s.occupancy=='group' else s.occupancy].is_(True))
    for field in ('instalments','guarantor','student_type','sharing'):
        value=getattr(s,field)
        if value is not None:filters.append(c[field]==value)
    for a in set(s.accessibility)|(set(s.amenities)&ROOM_AMENITIES):
        filters.append(c[a].is_(True))
    if s.move_in_month is not None:filters.append(sa.extract('month',start)==s.move_in_month)
    if s.move_in_year is not None:filters.append(sa.extract('year',start)==s.move_in_year)
    if s.duration:filters.append(c.duration==s.duration)
    if s.budget is not None:filters.extend([fresh,c.rate<=s.budget])
    matched=sa.select(c.property_id,c.room_id,c.room_type,c.duration,c.individual,c.couples,c.group_booking,c.instalments,c.guarantor,c.student_type,c.sharing,
        *(c[f] for f in FEATURES),start.label('start'),rate.label('rate')).select_from(
        candidate.join(eligible,eligible.c.property_id==c.property_id).join(live_room,sa.and_(lr.id==c.room_id,lr.property_id==c.property_id))
        ).where(*filters).cte('matched_candidates')
    prices=sa.select(matched.c.property_id,sa.func.min(matched.c.rate).label('from_price')).group_by(matched.c.property_id).cte('matching_prices')
    qualified=sa.select(eligible.c.property_id,prices.c.from_price).select_from(
        eligible.join(prices,eligible.c.property_id==prices.c.property_id,isouter=not _room_requested(s))).cte('qualified_properties')
    return matched,qualified

def _counts(db,matched,qualified,today):
    m,q,p,f=matched.c,qualified.c,prop.c,facet.c
    properties=qualified.join(prop,p.property_id==q.property_id)
    attrs=qualified.join(facet,f.property_id==q.property_id)
    routes=qualified.join(route,route.c.property_id==q.property_id)
    def rows(kind,value,pid,source,where=None):
        statement=sa.select(sa.literal(kind).label('kind'),sa.cast(value,sa.String).label('value'),pid.label('pid')).select_from(source).where(value.is_not(None))
        return statement.where(where) if where is not None else statement
    parts=[rows('city',p.city,q.property_id,properties,p.city!=''),
        rows('bills',p.bills,q.property_id,properties),
        rows('locality',p.locality,q.property_id,properties),
        rows('commute_destination',route.c.destination,q.property_id,routes,sa.and_(route.c.checked>=today-timedelta(days=180),route.c.checked<=today)),
        rows('guests',sa.case((p.guests.is_(True),'true'),(p.guests.is_(False),'false'),else_=None),q.property_id,properties),
        *(rows(v,m[v],m.property_id,matched) for v in ('instalments','guarantor','student_type','sharing')),
        rows('pets',sa.case((p.pets.is_(True),'true'),(p.pets.is_(False),'false'),else_=None),q.property_id,properties),
        rows('university',f.label,q.property_id,attrs,f.kind=='university'),
        rows('amenities',f.value,q.property_id,attrs,f.kind=='amenities'),
        rows('room_type',m.room_type,m.property_id,matched),
        rows('duration',m.duration,m.property_id,matched),
        rows('move_in_month',sa.cast(sa.extract('month',m.start),sa.Integer),m.property_id,matched)]
    parts.append(rows('occupancy',sa.literal('group'),m.property_id,matched,m.group_booking.is_(True)))
    for v in ('individual','couples'):
        parts.append(rows('occupancy',sa.literal(v),m.property_id,matched,m[v].is_(True)))
    for v in FEATURES:
        parts.append(rows('amenities',sa.literal(v),m.property_id,matched,m[v].is_(True)))
        if v in ACCESSIBILITY:
            parts.append(rows('accessibility',sa.literal(v),m.property_id,matched,m[v].is_(True)))
    u=sa.union_all(*parts).subquery()
    statement=sa.select(u.c.kind,u.c.value,sa.func.count(sa.distinct(u.c.pid))).group_by(u.c.kind,u.c.value)
    out={k:{} for k in FACETS}
    for kind,value,count in db.execute(statement):
        out[kind][value]=count
    return {k:dict(sorted(v.items())) for k,v in out.items()}

def search_sql(db,s,today=None):
    """Bounded page hydration; filtering, sorting, counting and facets run in SQL."""
    today=today or date.today()
    matched,qualified=_relations(s,today)
    q,p=qualified.c,prop.c
    total=db.scalar(sa.select(sa.func.count()).select_from(qualified))
    ordering=[p.name_key,p.property_id]
    if s.sort in ('low','high'):
        ordering=[q.from_price.is_(None),q.from_price.asc() if s.sort=='low' else q.from_price.desc(),*ordering]
    elif s.sort=='rated':
        ordering=[p.rating.is_(None),p.rating.desc(),*ordering]
    page=list(db.execute(sa.select(prop,q.from_price).select_from(qualified.join(prop,p.property_id==q.property_id))
        .order_by(*ordering).limit(s.page_size).offset((s.page-1)*s.page_size)).mappings())
    ids=[r['property_id'] for r in page]
    universities={i:[] for i in ids}
    rooms={i:set() for i in ids}
    types={i:set() for i in ids}
    if ids:
        for pid,label in db.execute(sa.select(facet.c.property_id,facet.c.label).where(facet.c.property_id.in_(ids),facet.c.kind=='university')):
            universities[pid].append(label)
        for pid,rid,typ in db.execute(sa.select(matched.c.property_id,matched.c.room_id,matched.c.room_type).where(matched.c.property_id.in_(ids)).distinct()):
            rooms[pid].add(rid)
            if typ:types[pid].add(typ)
    items=[]
    for r in page:
        i=r['property_id']
        items.append(dict(id=i,name=r['name'],slug=r['slug'],city=r['city'],country=r['country'],
            address=r['address'],postcode=r['postcode'],universities=sorted(universities[i]),gallery=r['gallery'],
            room_types=sorted(types[i]),bills=r['bills'],from_price=float(r['from_price']) if r['from_price'] is not None else None,
            currency=s.currency,price_period=s.period,rating=float(r['rating']) if r['rating'] is not None else None,
            matching_room_ids=sorted(rooms[i])))
    return dict(items=items,total=total,page=s.page,page_size=s.page_size,total_pages=(total+s.page_size-1)//s.page_size,
        facets=_counts(db,matched,qualified,today),facet_semantics='current_matching_properties')

import json,re
from property_facts import gbp
ICONS={"tag":"M20.5 13.5 11 4H4v7l9.5 9.5a1.5 1.5 0 0 0 2.1 0l4.9-4.9a1.5 1.5 0 0 0 0-2.1Z M7.5 7.5h.01","bed":"M3 19V5m18 14V9M3 14h18v5H3m3-9h6a4 4 0 0 1 4 4","wallet":"M3 5h18v15H3z M3 10h18m-6 5h3","bath":"M3 13h18v2c0 3-2.5 5-5.5 5h-7C5.5 20 3 18 3 15v-2Zm2 0V6a2 2 0 0 1 2-2h2m0 0v3m0-3 2 2","book":"M12 20c-2-2-5-3-9-3V5c4 0 7 1 9 3m0 12c2-2 5-3 9-3V5c-4 0-7 1-9 3m0 0v12","dumbbell":"M6 8v8M3 10v4m15-6v8m3-6v4M6 12h12","shield":"m12 2 8 4v6c0 5-3 8-8 10-5-2-8-5-8-10V6Z M8.5 12l2.2 2.2 4.8-5","graduation":"m2 9 10-5 10 5-10 5-10-5Zm4 2v6c4 3 8 3 12 0v-6M22 9v7","train":"M5 5h14v13H5z M5 11h14M8 18l-2 3m10-3 2 3M8 15h.01M16 15h.01","pin":"M12 21s-7-5-7-12a7 7 0 0 1 14 0c0 7-7 12-7 12Z M12 9h.01","wifi":"M2 9a16 16 0 0 1 20 0M5 13a11 11 0 0 1 14 0m-11 4a6 6 0 0 1 8 0m-4 3h.01","bolt":"m13 2-9 12h7l-1 8 10-12h-7l1-8","flame":"M12 2c4 6 7 8 7 13a7 7 0 1 1-14 0c0-4 2-7 4-9 0 3 1 4 2 4 2-3 2-5 1-8Z","droplet":"M12 2s-7 8-7 13a7 7 0 0 0 14 0c0-5-7-13-7-13Z","film":"M3 4h18v16H3z M7 4v16m10-16v16M3 9h4m-4 6h4m10-6h4m-4 6h4","gamepad":"M7 8h10c3 0 4 2 5 6s-1 6-3 4l-3-3H8l-3 3c-2 2-4 0-3-4s2-6 5-6Zm0 2v4m-2-2h4m7-1h.01m3 2h.01","sun":"M12 2v2m0 16v2M2 12h2m16 0h2M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2 M12 7a5 5 0 1 0 0 10 5 5 0 0 0 0-10Z","laundry":"M4 3h16v18H4z M4 8h16M7 5.5h.01M10 5.5h.01 M12 11a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z","bike":"M5 13a5 5 0 1 0 0 10 5 5 0 0 0 0-10Zm14 0a5 5 0 1 0 0 10 5 5 0 0 0 0-10ZM5 18l5-9 4 9H5m9 0 5-10-2-4h-3","package":"m3 7 9-4 9 4v10l-9 4-9-4Z M3 7l9 5 9-5m-9 5v9M7 5l10 5","users":"M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2m6-9a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm8 3a4 4 0 0 1 4 4v2m-5-17a4 4 0 0 1 0 8","briefcase":"M3 7h18v14H3z M8 7V3h8v4M3 13h18m-11 0v2h4v-2","check":"m5 12 4 4L19 6","home":"m3 10 9-7 9 7v11h-7v-7h-4v7H3z","coffee":"M3 8h15v8a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4Zm15 1h2a3 3 0 0 1 0 6h-2M7 3v2m5-2v2","gift":"M3 8h18v4H3z M5 12v9h14v-9M12 8v13M12 8H8c-5 0-5-6-1-6 3 0 5 6 5 6Zm0 0h4c5 0 5-6 1-6-3 0-5 6-5 6Z","percent":"M4 20 20 4M7 4a3 3 0 1 0 0 6 3 3 0 0 0 0-6Zm10 10a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z","star":"m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.2l-5.6 3 1.1-6.2L3 9.6l6.2-.9Z","arrow":"m9 5 7 7-7 7","clock":"M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm0 4v5l3 2","lock":"M5 10h14v11H5z M8 10V6a4 4 0 0 1 8 0v4","key":"M8 3a5 5 0 1 0 5 5l8 8-3 3-3-3-2 2-4-4","heart":"M20.8 8.7c0 4.9-8.8 10.5-8.8 10.5S3.2 13.6 3.2 8.7c0-5.3 6.2-6.5 8.8-2.2 2.8-4.3 8.8-3.1 8.8 2.2Z"}
RULES=[["wi-fi|wifi|internet","bills","Internet","wifi"],["electric","bills","Utilities","bolt"],["heat","bills","Utilities","flame"],["water","bills","Utilities","droplet"],["insurance","bills","Insurance","shield"],["study","special","Study & productivity","book"],["gym|tennis|fitness","special","Fitness & recreation","dumbbell"],["cinema|tv lounge","special","Entertainment & social life","film"],["games|social|events","special","Entertainment & social life","gamepad"],["terrace|courtyard|garden|outdoor","special","Outdoor spaces","sun"],["laundry","common","Everyday facilities","laundry"],["bike","common","Everyday facilities","bike"],["secur","common","Safety & security","shield"]]
def icon(soup,parent,name,fallback='check'):
    svg=soup.new_tag('svg',attrs={'xmlns':'http://www.w3.org/2000/svg','viewBox':'0 0 24 24','width':'22','height':'22','fill':'none','stroke':'currentColor','stroke-width':'1.7','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true','focusable':'false'})
    svg.append(soup.new_tag('path',attrs={'d':ICONS.get(name,ICONS[fallback]) if isinstance(name,str) else ICONS[fallback]}))
    parent.append(svg)
    return svg
def amenity_defaults(name):
    for pattern,cat,group,ic in RULES:
        if re.search(pattern,name,re.I):return cat,group,ic
    return 'common','Resident services','package'
def amenity_records(names,overrides):
    try: meta=json.loads((overrides or {}).get('amenities.meta','[]'))
    except (ValueError,TypeError):meta=[]
    if not isinstance(meta,list):meta=[]
    by_name={x.get('name'):x for x in meta if isinstance(x,dict) and isinstance(x.get('name'),str)}
    records=[]
    for name in names or []:
        cat,sub,ic=amenity_defaults(name);m=by_name.get(name,{})
        records.append({'name':name,'category':m.get('category') if m.get('category') in ('special','bills','common') else cat,'group':str(m.get('group') or sub)[:100],'icon':m.get('icon') if isinstance(m.get('icon'),str) and m.get('icon') in ICONS else ic,'popup_only':m.get('popup_only') is True})
    return records

def workbook_amenity_records(names,overrides,facts,currency='GBP'):
    """Keep saved selections and enrich only the workbook fields explicitly entered."""
    records=amenity_records(names,overrides)
    by_name={r['name'].strip().casefold():r for r in records}
    def add(label,category,group,icon,display=None):
        key=label.casefold()
        if key in by_name:
            if display:by_name[key]['name']=display
            return
        row={'name':display or label,'category':category,'group':group,'icon':icon,'popup_only':False}
        records.append(row);by_name[key]=row
    for label,key in [('Wi-Fi','bill_wifi'),('Electricity','bill_electricity'),('Heating','bill_heating'),('Water','bill_water'),('Contents insurance','bill_insurance')]:
        if label.casefold() in by_name and facts.get(key) is not None:
            by_name[label.casefold()]['included_value']=gbp(facts[key],facts.get('currency') or currency or 'GBP')+' / month'
    parking=facts.get('car_parking')
    if parking=='Not Available':
        records=[r for r in records if r['name'].casefold()!='car parking']
    elif parking:
        add('Car parking','special','Outdoor spaces','check','Car parking · '+parking)
    laundry=facts.get('laundry_monthly')
    if laundry is not None:
        add('Laundry','common','Everyday facilities','laundry','Laundry · '+gbp(laundry,facts.get('currency') or currency or 'GBP')+' / month')
    elif facts.get('laundry_details','').strip():
        add('Laundry','common','Everyday facilities','laundry','Laundry · '+facts['laundry_details'].strip())
    for key,category in [('other_special','special'),('other_common','common')]:
        raw=facts.get(key,'')
        if not raw:continue
        try: items=json.loads(raw)
        except (ValueError,TypeError):items=raw.splitlines()
        if not isinstance(items,list):items=[raw]
        for name in items:
            if isinstance(name,str) and name.strip():add(name.strip(),category,'Other amenities','check')
    for row in json.loads(facts.get('additional_bills') or '[]'):
        label=row['name'].strip()
        if label and row.get('amount') is not None:
            add(label,'bills','Other bills','wallet')
            by_name[label.casefold()].update(category='bills',included_value=gbp(row['amount'],facts.get('currency') or currency or 'GBP')+' / month')
    for key,category,group in [('outdoor_games','special','Outdoor spaces'),('indoor_games','common','Fitness & recreation')]:
        raw=facts.get(key,'')
        if not raw:continue
        try: games=json.loads(raw)
        except (ValueError,TypeError):games=raw.splitlines()
        if isinstance(games,list):
            for game in games:
                if isinstance(game,str) and game.strip():add(game.strip(),category,group,'gamepad')
    return records

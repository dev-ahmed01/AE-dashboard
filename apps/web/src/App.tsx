import {useEffect,useMemo,useRef,useState} from 'react'
import {ArrowRight,ArrowUpRight,Plus,Check,ChevronDown,ChevronLeft,ChevronRight,Compass,Heart,Home,Image as ImageIcon,LayoutDashboard,MapPin,Menu,Search,ShieldCheck,SlidersHorizontal,Sparkles,Users,Wallet,Upload,X} from 'lucide-react'
import {Archive,Building2,FileText,Globe,LayoutTemplate,LogOut,Eye,EyeOff,Layers,Download,GripVertical,ArrowUp,ArrowDown,Copy,Trash2} from 'lucide-react'
import RepeatableField from './RepeatableField'
import IconPicker,{amenityRows,amenityDefaults,highlightIcon,landmarkIcon,type AmenityRecord} from './listing-icons'
import AddPageWorkspace from './AddPageWorkspace'
import BulkListingWorkspace from './BulkListingWorkspace'
import {type VisualStyles} from './VisualLayerPanel'
import {type CustomLayer} from './CustomCanvasPanel'
import TenancyEditor,{type Tenancy} from './TenancyEditor'

type Room={id:number;property_id:number;name:string;room_type:string;details:string;size_sqm:number|null;kitchen:string;bathroom:string;price:number|null;currency:string;price_period:string;available_from:string|null;availability:string;rate_checked_at:string|null;source_url:string;image_url:string;image_alt?:string;image_layout?:'regular'|'large';edit_version:number;active:boolean;tenancies?:Tenancy[]}
type Pair={question:string;answer:string;popup?:string}
type Landmark={name:string;detail:string;category?:string;icon?:string;directions_url?:string;distance?:number|null}
type Media={url:string;alt:string;category?:string;layout?:'regular'|'large'}
const AMENITY_CATALOG:Record<string,Record<string,string[]>>={
 special:{'Study & productivity':['Study spaces','Study rooms','Private study rooms','Coworking space','Meeting rooms'],'Fitness & recreation':['On-site gym','Gym','Fitness studio','Sauna','Ice baths','Yoga & movement classes','Sports courts','Outdoor table tennis','Wild spa'],'Entertainment & social life':['Cinema room','Games & social spaces','Games room','TV lounge','Resident events','Social events','Music room'],'Outdoor spaces':['Outdoor games','Terrace / Sky lounge','Roof terrace','Terrace courtyard','Courtyard','Garden','Outdoor seating','Car parking'],'Food & shared facilities':['Kitchen cleaning','Common kitchen','Breakfast']},
 bills:{'Internet':['Wi-Fi','High-speed internet'],'Utilities':['Electricity','Heating','Water','Gas'],'Insurance':['Contents insurance'],'Bills included':['Council tax','Room maintenance','24/7 concierge','All utility bills']},
 common:{'Everyday facilities':['On-site laundry','Secure bike storage','Laundry','Bike storage','Cycle storage','Lift','Parking','Vending machine','Vending machines'],'Safety & security':['CCTV','Secure entry','24/7 security','Fob access'],'Resident services':['Courier handling','Reception & parcels','Residents’ app','Wellbeing support','On-site management','On-site maintenance','Reception','Parcel collection','Maintenance','On-site team'],'Shared community':['Communal kitchen','Common room / Lounge','Common room','On-site cafe','Coworking space','Event spaces','Meeting rooms','Regular events','Laundry facilities (paid)'],'Fitness & recreation':['Gym','Indoor games','Recording & podcast studio','Artist-in-residence programme'],'Study & internet':['Wi-Fi','Study area'],'Outdoor spaces':['Courtyard'],'Security':['CCTV','Fob access','24/7 security'],'House rules':['Pets not allowed']}
}
const LANDMARK_CATEGORIES=['Universities & education','Universities & colleges','Stations & transport','Shopping & groceries','Health & wellbeing','Supermarkets & shopping','Restaurants & cafes','Healthcare & pharmacies','Parks & recreation','Entertainment & leisure','Banks & ATMs','Other']
const walkMinutes=(detail:string)=>/^\s*\d+\s*(?:min(?:ute)?s?\s*(?:walk|walking)?)?\s*$/i.test(detail)?detail.match(/\d+/)?.[0]||'':''
const roomFacilities=(category:string):{bathroom:string;kitchen:string}=>category==='Shared'?{bathroom:'Shared',kitchen:'Shared'}:category==='Studio'||category==='Apartment'?{bathroom:'Private',kitchen:'Private'}:{bathroom:'Private',kitchen:'Shared'}
const GALLERY_CATEGORIES=['Amenities','En suites','Studios','Flat','Exterior','Videos','Shared spaces','Rooms','Private rooms','Bathrooms','Kitchen','Other']
function singleHighlight(photos:Media[]):Media[]{let found=false;return photos.map(photo=>{const large=photo.layout==='large'&&!found;if(large)found=true;return {...photo,layout:large?'large':'regular'}})}
type MasterField={key:string;section:string;kind:'text'|'textarea'|'cta_label'|'cta_link'|'image'|'image_alt';label:string;group:string;value:string}
type MasterSection={id:string;title:string;fields:MasterField[]}
type Property={id:number;name:string;slug:string;city:string;country:string;address:string;postcode:string;university:string;description:string;gallery:Media[];content_overrides?:Record<string,string>;visual_styles?:VisualStyles;custom_layers?:CustomLayer[];published_version?:number|null;has_unpublished_changes?:boolean;published:boolean;archived:boolean;is_demo?:boolean;edit_version:number;price_note?:string;verified_at:string|null;from_price:number|null;currency:string;price_period:string;highlights?:string[];highlight_descriptions?:string[];amenities?:string[];policies?:Pair[];payment_policies?:Pair[];ambassadors?:Ambassador[];section_order?:string[];faq?:Pair[];landmarks?:Landmark[];floorplans?:Media[];tour_url?:string;offers?:Offer[];reviews?:{name:string;quote:string;source_url:string}[];review_source_url?:string;review_score?:number|null;review_count?:number|null;seo_title?:string;meta_description?:string;noindex?:boolean;nofollow?:boolean;noarchive?:boolean;noimageindex?:boolean;nosnippet?:boolean;static_sections?:string[];canonical_override?:string;rooms?:Room[]}
type User={id:number;name:string;email:string;role:string}
type LoginResult={token:string;user:User}
type Enquiry={id:number;property:string;property_id:number;room_id:number|null;name:string;email:string;phone:string;university:string;move_in_date:string|null;message:string;status:string;assigned_to_id:number|null;created_at:string}
type Overview={user:User;saved:Property[];enquiries:{id:number;property:string;status:string;assigned_consultant:string|null;created_at:string}[];cashback:{enquiry_id:number;amount:number|null;currency:string;status:string}[]}

let token=sessionStorage.getItem('accom_token')||''
async function api<T>(path:string,options:RequestInit={}):Promise<T>{
 const headers:Record<string,string>={...(options.headers as Record<string,string>||{})}
 if(!(options.body instanceof FormData))headers['Content-Type']='application/json'
 if(token)headers.Authorization=`Bearer ${token}`
 const response=await fetch(path,{...options,headers})
 if(!response.ok){const detail=await response.json().catch(()=>({detail:'Request failed'}));throw new Error(typeof detail.detail==='string'?detail.detail:Array.isArray(detail.detail)?detail.detail.map((issue:{loc?:unknown[];msg?:string})=>[issue.loc?.filter(x=>x!=='body').join(' / '),issue.msg].filter(Boolean).join(': ')).join(' · '):`Request failed (${response.status})`)}
 return response.json() as Promise<T>
}
async function uploadPhoto(file:File):Promise<string>{
 const form=new FormData();form.append('file',file)
 const result=await api<{url:string}>('/api/admin/media',{method:'POST',body:form})
 return result.url
}
const money=(amount:number|null|undefined,currency='GBP',period='week')=>amount===null||amount===undefined?'Price on request':`${new Intl.NumberFormat('en-GB',{style:'currency',currency,maximumFractionDigits:2,minimumFractionDigits:0}).format(amount)}/${period==='week'?'wk':'mo'}`
const absolute=(url?:string)=>!!url&&(/^(https:\/\/|\/api\/media\/[0-9]+$|\/api\/template-assets\/listing2\/[1-5]$|\/accom-template\/assets\/[a-z0-9_-]+\.(webp|png|jpg)$)/i.test(url))
const fmt=(d?:string|null)=>d?new Date(d).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'}):'To confirm'
const readPath=()=>window.location.pathname
type Ambassador={title:string;description:string;image_url:string;image_alt:string}
type Offer={title:string;description:string;highlight?:string;icon?:string;more?:boolean;valid_until?:string}
type Review={name:string;quote:string;source_url:string}
const defaults={room_price_updates:[] as {id:number;edit_version:number;price:number|null}[],name:'',slug:'',is_demo:false,city:'',country:'United Kingdom',address:'',postcode:'',university:'',description:'',content_overrides:{} as Record<string,string>,visual_styles:{} as VisualStyles,custom_layers:[] as CustomLayer[],published:false,noindex:false,nofollow:false,noarchive:false,noimageindex:false,nosnippet:false,static_sections:[] as string[],canonical_override:'',seo_title:'',meta_description:'',gallery:[] as Media[],amenities:[] as string[],highlights:[] as string[],highlight_descriptions:[] as string[],policies:[] as Pair[],payment_policies:[] as Pair[],ambassadors:[] as Ambassador[],section_order:[] as string[],faq:[] as Pair[],landmarks:[] as Landmark[],floorplans:[] as Media[],tour_url:'',offers:[] as Offer[],reviews:[] as Review[],review_source_url:'',review_score:null as number|null,review_count:null as number|null}
const blankRoom={name:'',room_type:'En suite',details:'',size_sqm:null as number|null,kitchen:'Shared',bathroom:'Private',price:null as number|null,currency:'GBP',price_period:'week',available_from:null as string|null,availability:'enquire',rate_checked_at:null as string|null,source_url:'',image_url:'',image_alt:'',image_layout:'regular' as 'regular'|'large',active:true,tenancies:[] as Tenancy[]}

function Logo(){return <span className="brand"><span className="brand-icon">a<span>.</span></span><span className="brand-text">accom<small>BY EMLEN</small></span></span>}
function Photo({url,alt,className=''}:{url?:string;alt?:string;className?:string}){return url&&absolute(url)?<img className={className} src={url} alt={alt||'Accommodation'} loading="lazy"/>:<div className={`photo-fallback ${className}`}><Home size={28}/><span>Property image</span></div>}
function Badge({children}:{children:React.ReactNode}){return <span className="badge">{children}</span>}
function Header({go,user,logout,hideExplore=false}:{go:(s:string)=>void;user:User|null;logout:()=>void;hideExplore?:boolean}){return <header className="site-header"><div className="header-inner"><button className="brand-link" onClick={()=>go('/')} aria-label="Accom home"><Logo/></button><nav>{!hideExplore&&<button onClick={()=>go('/listings')}>Explore stays</button>}{user?.role==='student'&&<button onClick={()=>go('/student')}>My journey</button>}{user&&user.role!=='student'&&<button onClick={()=>go('/admin')}>Dashboard</button>}</nav><div className="nav-actions">{user?<><span className="hello">{user.name}</span><button className="outline tiny" onClick={logout}>Log out</button></>:<button className="outline tiny" onClick={()=>go('/login')}>Sign in</button>}<button className="nav-main" onClick={()=>go(user?.role==='student'?'/student':'/help')}>{user?.role==='student'?'My account':'Get help'} <ArrowRight size={15}/></button></div></div></header>}
function PropertyCard({p,go,save}:{p:Property;go:(s:string)=>void;save:(id:number)=>void}){return <article className="property-card"><button className="property-photo" onClick={()=>go('/property/'+p.slug)}><Photo url={p.gallery?.[0]?.url} alt={p.gallery?.[0]?.alt||p.name}/><span className="image-tag">Student accommodation</span></button><div className="property-card-body"><div className="card-meta"><MapPin size={14}/>{p.city}, {p.country}</div><h3>{p.name}</h3><p>{p.university||p.address||'Explore this property and its rooms'}</p><div className="property-bottom"><div><span className="muted">Rooms from</span><strong>{money(p.from_price,p.currency,p.price_period)}</strong></div><div className="card-actions"><button className="heart-button" aria-label={`Save ${p.name}`} title="Save property" onClick={()=>save(p.id)}><Heart size={19}/></button><button className="primary compact" onClick={()=>go('/property/'+p.slug)}>View rooms <ArrowRight size={15}/></button></div></div></div></article>}
function Directory({go,user}:{go:(s:string)=>void;user:User|null}){const [results,setResults]=useState<Property[]>([]),[loading,setLoading]=useState(true),[error,setError]=useState(''),[q,setQ]=useState(''),[city,setCity]=useState(''),[university,setUniversity]=useState(''),[kind,setKind]=useState(''),[budget,setBudget]=useState(''),[applied,setApplied]=useState(0)
 useEffect(()=>{const params=new URLSearchParams();if(q)params.set('q',q);if(city)params.set('city',city);if(university)params.set('university',university);if(kind)params.set('room_type',kind);if(budget)params.set('max_price',budget);setLoading(true);api<Property[]>('/api/properties?'+params).then(setResults).catch(e=>setError(e.message)).finally(()=>setLoading(false))},[applied])
 const save=async(id:number)=>{if(!user){go('/login');return}try{await api('/api/me/saved/'+id,{method:'POST'});alert('Added to your shortlist')}catch(e){alert((e as Error).message)}}
 return <main><section className="directory-hero"><div className="wrap"><span className="eyebrow">STUDENT LIVING · MADE SIMPLE</span><h1>Find a place that feels <em>like yours.</em></h1><p>Explore student residences, compare real room options and ask the right questions before moving in.</p><div className="search-panel"><label><Search size={18}/><input placeholder="Search property, city or university" value={q} onChange={e=>setQ(e.target.value)} onKeyDown={e=>e.key==='Enter'&&setApplied(x=>x+1)} /></label><button className="primary" onClick={()=>setApplied(x=>x+1)}>Find my room <ArrowRight size={17}/></button></div></div></section><section className="wrap results"><div className="section-intro"><span className="eyebrow">EXPLORE ACCOMMODATION</span><h2>Spaces worth coming home to.</h2><p>Use the filters to narrow your options. Prices and availability are only shown when entered and dated by the Accom team.</p></div><div className="filters"><div className="filter-label"><SlidersHorizontal size={16}/> Filters</div><input aria-label="City" placeholder="City" value={city} onChange={e=>setCity(e.target.value)}/><input aria-label="University" placeholder="University" value={university} onChange={e=>setUniversity(e.target.value)}/><select aria-label="Room type" value={kind} onChange={e=>setKind(e.target.value)}><option value="">All rooms</option><option>En suite</option><option>Studio</option></select><input aria-label="Maximum weekly or monthly price" type="number" min="0" placeholder="Max price" value={budget} onChange={e=>setBudget(e.target.value)}/><button className="outline" onClick={()=>setApplied(x=>x+1)}>Apply</button></div><div className="result-heading">{loading?'Loading accommodation…':`${results.length} ${results.length===1?'property':'properties'} found`}</div>{error&&<p className="error">{error}</p>}{!loading&&!results.length?<div className="empty-state"><Home size={33}/><h3>No published listings match yet.</h3><p>Change your filters, or ask Accom for help. Properties will appear here when the team publishes them from the dashboard.</p><button className="outline" onClick={()=>{setQ('');setCity('');setUniversity('');setKind('');setBudget('');setApplied(x=>x+1)}}>Clear filters</button></div>:<div className="property-grid">{results.map(p=><PropertyCard key={p.id} p={p} go={go} save={save}/>)}</div>}</section></main>}
function EnquiryModal({p,room,close,onSent}:{p:Property;room:Room|null;close:()=>void;onSent:()=>void}){const [name,setName]=useState(''),[email,setEmail]=useState(''),[phone,setPhone]=useState(''),[uni,setUni]=useState(''),[move,setMove]=useState(''),[message,setMessage]=useState(''),[consent,setConsent]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState(''),[done,setDone]=useState(false)
 const submit=async(e:React.FormEvent)=>{e.preventDefault();setBusy(true);setError('');try{await api('/api/enquiries',{method:'POST',body:JSON.stringify({property_id:p.id,room_id:room?.id||null,name,email,phone,university:uni,move_in_date:move||null,message,consent})});setDone(true);onSent()}catch(err){setError((err as Error).message)}finally{setBusy(false)}}
 return <div className="modal-overlay" role="presentation" onMouseDown={e=>e.target===e.currentTarget&&close()}><div className="modal" role="dialog" aria-modal="true" aria-labelledby="enquire-heading"><button className="close-modal" onClick={close} aria-label="Close"><X/></button>{done?<div className="success-state"><Check size={36}/><h2>Enquiry received.</h2><p>Accom can now review your question about {room?.name||p.name}. This is not a booking confirmation.</p><button className="primary" onClick={close}>Return to listing</button></div>:<><span className="eyebrow">PERSONAL SUPPORT</span><h2 id="enquire-heading">Ask about {room?.name||p.name}.</h2><p>Tell Accom what you need to know. No payment is taken here.</p><form className="form-grid" onSubmit={submit}><label>Your name<input required value={name} onChange={e=>setName(e.target.value)} minLength={2}/></label><label>Email address<input type="email" required value={email} onChange={e=>setEmail(e.target.value)}/></label><label>Phone (optional)<input value={phone} onChange={e=>setPhone(e.target.value)}/></label><label>University (optional)<input value={uni} onChange={e=>setUni(e.target.value)}/></label><label>Preferred move-in date<input type="date" value={move} onChange={e=>setMove(e.target.value)}/></label><label className="full">Your question<textarea rows={3} value={message} onChange={e=>setMessage(e.target.value)}/></label><label className="consent full"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)} required/><span>I agree that Accom may contact me about this enquiry.</span></label>{error&&<p className="error full">{error}</p>}<button className="primary full" disabled={busy}>{busy?'Sending…':'Send enquiry'} <ArrowRight size={16}/></button></form></>}</div></div>}
function Listing({slug,go,user,previewData}:{slug:string;go:(s:string)=>void;user:User|null;previewData?:Property|null}){const [p,setP]=useState<Property|null>(previewData||null),[error,setError]=useState(''),[tab,setTab]=useState('overview'),[gallery,setGallery]=useState(-1),[room,setRoom]=useState<Room|null>(null),[enquiry,setEnquiry]=useState(false),[compare,setCompare]=useState<number[]>([]),[compareOpen,setCompareOpen]=useState(false),[roomFilter,setRoomFilter]=useState('All'),[faqSearch,setFaqSearch]=useState(''),[costs,setCosts]=useState([0,0,0,0,0]),[weeks,setWeeks]=useState(44)
 useEffect(()=>{(previewData?Promise.resolve(previewData):api<Property>('/api/properties/'+encodeURIComponent(slug))).then(setP).catch(e=>setError(e.message))},[slug,previewData])
 useEffect(()=>{if(!p)return;document.title=(p.seo_title||p.name+' | Accom by Emlen');},[p])
 const galleryPhotos=p?.gallery?.filter(g=>absolute(g.url))||[];const roomList=(p?.rooms||[]).filter(r=>r.active&&(roomFilter==='All'||r.room_type===roomFilter));const costSum=costs.reduce((a,b)=>a+b,0)
 const seeSection=(name:string)=>{setTab(name);document.getElementById(name)?.scrollIntoView({behavior:'smooth',block:'start'})}
 const toggleCompare=(id:number)=>setCompare(cur=>cur.includes(id)?cur.filter(x=>x!==id):cur.length<2?[...cur,id]:cur)
 const save=async()=>{if(!user){go('/login');return}try{await api('/api/me/saved/'+p!.id,{method:'POST'});alert('Saved to your student portal')}catch(e){alert((e as Error).message)}}
 if(error)return <main className="wrap empty-state"><h2>Listing unavailable</h2><p>{error}</p><button onClick={()=>go('/')} className="outline">Back to accommodation</button></main>
 if(!p)return <main className="wrap loading">Loading property details…</main>
 const currentRoom=p.rooms?.find(r=>r.id===compare[0]);const secondRoom=p.rooms?.find(r=>r.id===compare[1])
 return <main><div className="wrap listing-head"><div className="breadcrumbs"><button onClick={()=>go('/')}>Student accommodation</button><ChevronRight size={13}/>{p.city}<ChevronRight size={13}/>{p.name}</div><div className="listing-title-row"><div><span className="eyebrow">YOUR NEXT PLACE</span><h1>{p.name}</h1><p><MapPin size={16}/>{[p.address,p.postcode,p.city].filter(Boolean).join(', ')}</p>{p.review_score!==null&&p.review_score!==undefined&&p.review_source_url&&<a className="review-link" href={p.review_source_url} rel="noopener noreferrer" target="_blank">★ {p.review_score}/5 · {p.review_count??'View'} source reviews</a>}</div><div className="title-actions"><button className="outline" onClick={save}><Heart size={16}/> Save</button><button className="outline" onClick={()=>navigator.clipboard?.writeText(window.location.href)}>Share</button></div></div></div><section className={'wrap listing-gallery gallery-dynamic '+((p.gallery?.length||0)<=1?'gallery-one':'')} aria-label="Property photo gallery">{(p.gallery?.length?p.gallery:[{url:'',alt:'Property image',layout:'large' as const}]).slice(0,5).map((photo,i)=><button key={i} className={'gallery-tile '+((photo.layout||(i===0?'large':'regular'))==='large'?'is-large':'is-regular')} aria-label={`View property photo ${i+1}${photo.category?' — '+photo.category:''}`} onClick={()=>setGallery(i)}><Photo url={photo.url} alt={photo.alt||p.name}/></button>)}<button className="gallery-all" onClick={()=>setGallery(0)}><ImageIcon size={16}/> View gallery {p.gallery?.length||0}</button></section><div className="wrap listing-grid"><div className="listing-main"><nav className="section-nav" aria-label="Property sections">{[['overview','Overview'],['rooms','Rooms'],['amenities','Included'],['policies','Terms'],['location','Location'],['faqs','FAQs'],['reviews','Reviews']].map(([id,title])=><button key={id} className={tab===id?'active':''} onClick={()=>seeSection(id)}>{title}</button>)}</nav><section id="overview" className="listing-section"><span className="eyebrow">THE RESIDENCE</span><h2>Make yourself at home.</h2><p className="lede">{p.description||'Explore the rooms, included amenities and important policies before making an enquiry.'}</p><div className="highlight-grid">{(p.highlights||[]).map((h,i)=><div key={i} className="glass-highlight"><Check size={16}/><strong>{h}</strong></div>)}</div>{p.tour_url&&absolute(p.tour_url)&&<a className="inline-link" href={p.tour_url} rel="noopener noreferrer" target="_blank">Explore official virtual tour <ArrowRight size={15}/></a>}</section><section id="rooms" className="listing-section"><span className="eyebrow">FIND YOUR FIT</span><div className="section-split"><div><h2>Choose your room.</h2><p>Compare privacy, size and rate snapshots. Confirm the full contract before booking.</p></div><div className="pills">{['All','En suite','Studio'].map(t=><button key={t} className={t===roomFilter?'selected':''} onClick={()=>setRoomFilter(t)}>{t}</button>)}</div></div>{roomList.length?<div className="rooms-list">{roomList.map(r=><article key={r.id} className={'room-card '+(r.image_layout==='large'?'room-card-large':'room-card-regular')}><Photo url={r.image_url} alt={r.image_alt||r.name}/><div className="room-details"><Badge>{r.room_type}</Badge><h3>{r.name}</h3><p>{[r.size_sqm?`${r.size_sqm} m²`:null,r.bathroom&&`${r.bathroom} bathroom`,r.kitchen&&`${r.kitchen} kitchen`].filter(Boolean).join(' · ')}</p>{r.details&&<p>{r.details}</p>}<div className="room-actions"><button onClick={()=>toggleCompare(r.id)} className="link-button">{compare.includes(r.id)?'✓ Added to compare':'＋ Compare'}</button><button onClick={()=>{setRoom(r);setEnquiry(true)}} className="outline">Enquire about this room</button></div></div><div className="rate"><small>{r.rate_checked_at?'LISTING SNAPSHOT':'RATE TO CONFIRM'}</small><strong>{money(r.price,r.currency,r.price_period)}</strong><span>{r.availability==='available'?`Available from ${fmt(r.available_from)}`:r.availability==='unavailable'?'Currently unavailable':'Confirm availability'}</span>{r.rate_checked_at&&<span>Rate checked {fmt(r.rate_checked_at)}</span>}</div></article>)}</div>:<div className="empty-inline">No matching room types are published yet.</div>}{compare.length>0&&<div className="compare-bar"><span>{compare.length} room{compare.length>1?'s':''} selected</span><button className="outline" onClick={()=>setCompareOpen(true)}>Compare rooms</button><button className="link-button" onClick={()=>setCompare([])}>Clear</button></div>}</section><section id="amenities" className="listing-section"><span className="eyebrow">LIFE MADE EASIER</span><h2>What's included.</h2><div className="amenity-grid">{(p.amenities||[]).map((a,i)=><div key={i}><Check size={18}/>{a}</div>)}</div>{!(p.amenities?.length)&&<p>Ask Accom for the current amenity list.</p>}<div className="budget-box"><div><span className="eyebrow">BUDGET TOOL</span><h3>Compare your own weekly bills.</h3><p>This is your personal estimate—not a guaranteed saving.</p></div><div className="budget-fields">{['Wi-Fi','Electricity','Heating','Water','Insurance'].map((label,i)=><label key={label}>{label}<div>£<input type="number" min="0" value={costs[i]||''} onChange={e=>setCosts(cur=>cur.map((v,n)=>n===i?Math.max(0,Number(e.target.value)||0):v))}/></div></label>)}</div><div className="budget-result"><strong>£{costSum} / week</strong><span>£{costSum*weeks} over {weeks} weeks</span><div className="pills">{[44,51].map(w=><button className={weeks===w?'selected':''} onClick={()=>setWeeks(w)} key={w}>{w} weeks</button>)}</div></div></div></section><section id="policies" className="listing-section"><span className="eyebrow">READ BEFORE YOU DECIDE</span><h2>Terms, policies & offers.</h2>{(p.offers||[]).map((o,i)=><div className="offer" key={i}><Sparkles size={19}/><div><strong>{o.title}</strong><p>{o.description}</p></div></div>)}{(p.policies||[]).map((x,i)=><details key={i}><summary>{x.question}<ChevronDown size={16}/></summary><p>{x.answer}</p></details>)}{!p.policies?.length&&<p>Request the latest cancellation, payment and visitor policies from the accommodation provider before paying.</p>}{(p.floorplans||[]).length>0&&<div className="floorplans"><h3>Floor plans</h3>{p.floorplans!.map((f,i)=><a key={i} href={f.url} target="_blank" rel="noopener noreferrer">{f.alt||`Floor plan ${i+1}`} <ArrowRight size={14}/></a>)}</div>}</section><section id="location" className="listing-section"><span className="eyebrow">YOUR NEIGHBOURHOOD</span><h2>Location & nearby landmarks.</h2><p><MapPin size={16}/>{[p.address,p.city,p.postcode].filter(Boolean).join(', ')}</p><div className="landmarks">{(p.landmarks||[]).map((x,i)=><div key={i}><strong>{x.name}</strong><span>{x.detail}</span></div>)}</div><a href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent([p.address,p.city,p.postcode].join(' '))}`} className="inline-link" target="_blank" rel="noopener noreferrer">Check live directions <ArrowRight size={16}/></a></section><section id="faqs" className="listing-section"><span className="eyebrow">QUESTIONS ANSWERED</span><h2>Before you decide.</h2><input aria-label="Search FAQ" className="faq-search" placeholder="Search questions…" value={faqSearch} onChange={e=>setFaqSearch(e.target.value)}/>{(p.faq||[]).filter(f=>(f.question+' '+f.answer).toLowerCase().includes(faqSearch.toLowerCase())).map((f,i)=><details key={i}><summary>{f.question}<ChevronDown size={16}/></summary><p>{f.answer}</p></details>)}{!p.faq?.length&&<p>Contact Accom to ask about guarantors, check-in and cancellation terms.</p>}</section><section id="reviews" className="listing-section"><span className="eyebrow">STUDENT VOICES</span><h2>Reviews & trust.</h2>{p.review_source_url&&<p>View attributed third-party reviews <a className="inline-link" href={p.review_source_url} target="_blank" rel="noopener noreferrer">at the original source <ArrowRight size={15}/></a></p>}{(p.reviews||[]).map((r,i)=><blockquote className="review" key={i}><p>“{r.quote}”</p><strong>{r.name}</strong>{absolute(r.source_url)&&<a href={r.source_url} target="_blank" rel="noopener noreferrer">Original review</a>}</blockquote>)}{!p.reviews?.length&&!p.review_source_url&&<p>Verified reviews are not currently published for this listing.</p>}</section></div><aside className="listing-aside"><div className="sticky-offer"><span className="eyebrow">STUDENT ACCOMMODATION</span><small>Rooms from</small><strong>{money(p.from_price,p.currency,p.price_period)}</strong><p>Weekly or monthly rate is determined by the room. Confirm exact availability and the total contract cost.</p><button className="primary" onClick={()=>{setRoom(null);setEnquiry(true)}}>Enquire about this property <ArrowRight size={16}/></button><button className="outline" onClick={()=>seeSection('rooms')}>Explore room types</button><div className="offer-divider"></div><div className="trust-line"><ShieldCheck size={18}/> No accommodation rent collected here</div><div className="trust-line"><Users size={18}/> Enquiry handled by the Accom team</div>{!p.verified_at&&<div className="needs-check">Latest rates and listing details should be confirmed before making decisions.</div>}</div></aside></div>{enquiry&&<EnquiryModal p={p} room={room} close={()=>setEnquiry(false)} onSent={()=>{}}/>}{gallery>=0&&<div className="lightbox" role="dialog" aria-modal="true" aria-label="Property photo gallery"><div className="lightbox-head"><strong>{p.name} · Photo gallery</strong><button onClick={()=>setGallery(-1)}><X/></button></div>{galleryPhotos.length?<div className="lightbox-view"><button aria-label="Previous photo" onClick={()=>setGallery(i=>(i-1+galleryPhotos.length)%galleryPhotos.length)}><ChevronLeft size={30}/></button><img src={galleryPhotos[gallery%galleryPhotos.length].url} alt={galleryPhotos[gallery%galleryPhotos.length].alt||p.name}/><button aria-label="Next photo" onClick={()=>setGallery(i=>(i+1)%galleryPhotos.length)}><ChevronRight size={30}/></button></div>:<div className="lightbox-empty">Approved property photographs have not been uploaded.</div>}<p>{galleryPhotos.length?`${gallery+1} / ${galleryPhotos.length}`:'No photos available'}</p></div>}{compareOpen&&<div className="modal-overlay" role="presentation" onMouseDown={e=>e.target===e.currentTarget&&setCompareOpen(false)}><div className="modal compare-modal" role="dialog" aria-modal="true" aria-label="Compare room types"><button className="close-modal" onClick={()=>setCompareOpen(false)}><X/></button><span className="eyebrow">SIDE BY SIDE</span><h2>Compare your rooms.</h2><div className="comparison-table"><div>Room</div><strong>{currentRoom?.name||'—'}</strong><strong>{secondRoom?.name||'Select another room'}</strong>{(['room_type','size_sqm','kitchen','bathroom','price','availability'] as const).map(k=><div className="compare-row" key={k}><span>{k.replace('_',' ')}</span><span>{k==='price'?money(currentRoom?.price,currentRoom?.currency,currentRoom?.price_period):String(currentRoom?.[k]??'To confirm')}</span><span>{k==='price'?money(secondRoom?.price,secondRoom?.currency,secondRoom?.price_period):String(secondRoom?.[k]??'To confirm')}</span></div>)}</div></div></div>}</main>}
function Auth({go,setUser,registration=false}:{go:(s:string)=>void;setUser:(u:User)=>void;registration?:boolean}){
 const register=registration;
 const [showPassword,setShowPassword]=useState(false);
 const [name,setName]=useState(''),[identifier,setIdentifier]=useState(''),[email,setEmail]=useState(''),[username,setUsername]=useState(''),[password,setPassword]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState(''),[info,setInfo]=useState('');
 const submit=async(e:React.FormEvent)=>{e.preventDefault();setBusy(true);setError('');setInfo('');try{
  const result=await api<LoginResult&{verification_required?:boolean;message?:string}>(register?'/api/auth/register':'/api/auth/login',{
   method:'POST',body:JSON.stringify(register?{name,email,username:username.trim()||null,password}:{identifier:identifier.trim(),password})
  });
  if(result.verification_required){setInfo(result.message||'Verify your email address to activate your student account.');return}
  token=result.token;sessionStorage.setItem('accom_token',token);setUser(result.user);go(result.user.role==='student'?'/student':'/admin')
 }catch(e){setError((e as Error).message)}finally{setBusy(false)}};
 return <main className="auth-page ae-auth-workspace"><div className="auth-card"><div className="ae-auth-brand"><Logo/></div><h1>{register?'Create your account':'Sign in'}</h1>{!register&&<p>Sign in to Accom by Emlen.</p>}{register&&<p>Save properties and track your accommodation enquiries in one place.</p>}
 <form onSubmit={submit} className="auth-form">
 {register?<><label>Full name<input required minLength={2} autoComplete="name" value={name} onChange={e=>setName(e.target.value)}/></label><label>Email address<input type="email" required autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)}/></label><label>Username (optional)<input type="text" autoComplete="username" minLength={3} maxLength={32} pattern="[A-Za-z][A-Za-z0-9_.-]{2,31}" title="3–32 letters, numbers, underscores, hyphens or dots. Begin with a letter." value={username} onChange={e=>setUsername(e.target.value)} placeholder="Choose a username"/></label></>:<label>Email or username<input type="text" required autoComplete="username" value={identifier} onChange={e=>setIdentifier(e.target.value)} placeholder="Email address or username"/></label>}
 <label>Password<div className="ae-password-field"><input type={showPassword?'text':'password'} required autoComplete={register?'new-password':'current-password'} minLength={register?12:1} value={password} onChange={e=>setPassword(e.target.value)} placeholder={register?'At least 12 characters':''}/><button type="button" aria-label={showPassword?'Hide password':'Show password'} aria-pressed={showPassword} onClick={()=>setShowPassword(v=>!v)}>{showPassword?<EyeOff size={18}/>:<Eye size={18}/>}</button></div></label>
 {error&&<p className="error" role="alert">{error}</p>}{info&&<p className="notice" role="status">{info}</p>}
 <button disabled={busy} className="primary">{busy?'Checking…':register?'Create account':'Sign in'} <ArrowRight size={17}/></button>
 </form>{register&&<button type="button" className="text-link" onClick={()=>go('/login')}>Already have an account? Sign in</button>}</div></main>
}
function Student({go,user}:{go:(s:string)=>void;user:User|null}){const [data,setData]=useState<Overview|null>(null),[error,setError]=useState('');useEffect(()=>{if(user?.role==='student')api<Overview>('/api/me/overview').then(setData).catch(e=>setError(e.message))},[user]);if(!user)return <div className="wrap empty-state"><h2>Your student journey starts here.</h2><p>Sign in to save accommodation and track your enquiries.</p><button className="primary" onClick={()=>go('/login')}>Sign in or register</button></div>;if(user.role!=='student')return <div className="wrap empty-state"><h2>Student-only area</h2><button onClick={()=>go('/admin')} className="outline">Go to dashboard</button></div>;return <main className="wrap portal"><span className="eyebrow">YOUR PERSONAL SPACE</span><h1>Hello, {user.name.split(' ')[0]}.</h1><p>Everything about your accommodation search in one place.</p>{error&&<p className="error">{error}</p>}<div className="portal-stats"><div><strong>{data?.saved.length??'—'}</strong><span>Saved properties</span></div><div><strong>{data?.enquiries.length??'—'}</strong><span>Enquiries</span></div><div><strong>{data?.cashback.length??'—'}</strong><span>Cashback records</span></div></div><div className="portal-columns"><section className="panel"><div className="panel-header"><h2>My shortlist</h2><button onClick={()=>go('/')}>Explore stays <ArrowRight size={14}/></button></div>{data?.saved.length?data.saved.map(p=><button className="item-row" key={p.id} onClick={()=>go('/property/'+p.slug)}><Home size={18}/><span><strong>{p.name}</strong><small>{p.city}</small></span><ArrowRight size={16}/></button>):<p>No saved homes yet. Browse listings and tap the heart to build your shortlist.</p>}</section><section className="panel"><h2>Enquiry progress</h2>{data?.enquiries.length?data.enquiries.map(e=><div className="item-row" key={e.id}><Compass size={18}/><span><strong>{e.property}</strong><small>{e.assigned_consultant?'Consultant: '+e.assigned_consultant:'Consultant to be assigned'}</small></span><Badge>{e.status.replace('_',' ')}</Badge></div>):<p>Your enquiries will appear here once submitted. An enquiry is not a confirmed booking.</p>}</section><section className="panel"><h2>Cashback (if applicable)</h2>{data?.cashback.length?data.cashback.map(e=><div className="item-row" key={e.enquiry_id}><Wallet size={18}/><span><strong>{money(e.amount,e.currency,'week').split('/')[0]}</strong><small>Enquiry #{e.enquiry_id}</small></span><Badge>{e.status.replace('_',' ')}</Badge></div>):<p>No cashback eligibility or payout record has been confirmed for your enquiries.</p>}</section></div></main>}
type ProjectPage={file:string;route:string;type:string;headings:string[];cta_labels:string[];image_references:string[];fields:{kind:string;tag?:string;value:string}[];renderable_html:boolean;requires_build:boolean}
type ProjectInspection={filename:string;framework:string;pages:ProjectPage[];source_files:number;total_fields:number;renderable_pages:number;recommended_build_command:string;message:string}
type AccomTemplate={id:number;name:string;approved:boolean;retired?:boolean;revision:string;sections:{id:string;name:string;order:number}[];fields:{key:string;section_id:string;label:string;kind:string;tag?:string;default:string;mode:'page'|'static'}[]}
type Editorial={id:number;kind:'editorial';page_module:'category'|'solution';template_id:number;title:string;slug:string;values:Record<string,string>;seo_title:string;meta_description:string;noindex:boolean;published:boolean;archived:boolean;edit_version:number;published_version?:number|null;has_unpublished_changes?:boolean}
function Admin({go,user}:{go:(s:string)=>void;user:User|null}){
 const [tab,setTab]=useState<'All Pages'|'Add Page'|'Edit Template'>('All Pages')
 const [module,setModule]=useState<'Category'|'Solution'|'Property'|'Templates'|'Saved Drafts'|'Published'|'Archived'|'SEO'|'Media Library'|'Shared Content'>('Property')
 const moduleTitle=module==='Property'?'Property':module==='Solution'?'Home':module==='Category'?'Archive Listing':module
 const [sidebarOpen,setSidebarOpen]=useState(false)
 const [passwordOpen,setPasswordOpen]=useState(false),[currentPassword,setCurrentPassword]=useState(''),[newPassword,setNewPassword]=useState(''),[confirmPassword,setConfirmPassword]=useState(''),[passwordError,setPasswordError]=useState(''),[passwordBusy,setPasswordBusy]=useState(false)
 const [assets,setAssets]=useState<{id:number;url:string;alt:string;filename:string;bytes:number}[]>([])
 const [assetFile,setAssetFile]=useState<File|null>(null)
 const [assetAlt,setAssetAlt]=useState('')
 const [mediaEditing,setMediaEditing]=useState<{id:number;filename:string;alt:string}|null>(null)
 const [mediaUsage,setMediaUsage]=useState<{id:number;rows:{kind:string;id:number;name:string;version:string}[]}|null>(null)
 useEffect(()=>{if(module!=='Media Library'||user?.role!=='admin')return;let alive=true;api<typeof assets>('/api/admin/media').then(v=>{if(alive)setAssets(v)}).catch(e=>{if(alive)setError(e.message)});return()=>{alive=false}},[module,user?.role])
 const [previewDevice,setPreviewDevice]=useState<'desktop'|'tablet'|'mobile'>('desktop')
 const deviceWidth=previewDevice==='mobile'?390:previewDevice==='tablet'?768:1280
 const [properties,setProperties]=useState<Property[]>([]),[pages,setPages]=useState<Editorial[]>([]),[templates,setTemplates]=useState<AccomTemplate[]>([])
 const [selectedRows,setSelectedRows]=useState<string[]>([])
 const [search,setSearch]=useState(''),[filter,setFilter]=useState<'All'|'Published'|'Draft'|'Archived'>('All')
 const [editing,setEditing]=useState<Property|null>(null),[creating,setCreating]=useState(false),[roomParent,setRoomParent]=useState<Property|null>(null),[room,setRoom]=useState<Room|null>(null)
 const [returnToEditor,setReturnToEditor]=useState(false)
 const [editEditorial,setEditEditorial]=useState<Editorial|null>(null),[preview,setPreview]=useState<Property|null>(null),[previewHTML,setPreviewHTML]=useState('')
 const [templateName,setTemplateName]=useState(''),[file,setFile]=useState<File|null>(null),[selectedTemplate,setSelectedTemplate]=useState<AccomTemplate|null>(null),[mappingFields,setMappingFields]=useState<AccomTemplate['fields']>([])
 const [inspection,setInspection]=useState<ProjectInspection|null>(null),[selectedSource,setSelectedSource]=useState('')
 const [dragSection,setDragSection]=useState('')
 const [importTemplate,setImportTemplate]=useState('')
 const [importSection,setImportSection]=useState('')
 const templateInUse=!!selectedTemplate&&pages.some(p=>p.template_id===selectedTemplate.id)
 const [addTemplatePreview,setAddTemplatePreview]=useState('')
 const templateFrameContainer=useRef<HTMLDivElement|null>(null)
 const [templateFrameScale,setTemplateFrameScale]=useState(.5)
 useEffect(()=>{
   const el=templateFrameContainer.current
   if(!el)return
   const update=()=>setTemplateFrameScale(Math.max(.2,Math.min(.9,(el.clientWidth-28)/(tab==='Add Page'?deviceWidth:1280))))
   update()
   const observer=new ResizeObserver(update);observer.observe(el)
   return()=>observer.disconnect()
 },[tab,deviceWidth,module])
 const [pageTitle,setPageTitle]=useState(''),[pageTemplate,setPageTemplate]=useState('')
 const [includeExample,setIncludeExample]=useState(false)
 const [bulkMode,setBulkMode]=useState(false)
 const [cityFilter,setCityFilter]=useState('')
 useEffect(()=>{
  setAddTemplatePreview('');if(!pageTemplate)return
  if(pageTemplate==='native-property'){let active=true;apiText('/api/admin/cms/reference-layouts/property').then(html=>{if(active)setAddTemplatePreview(html)}).catch(()=>{if(active)setAddTemplatePreview('')});return()=>{active=false}}
  let active=true
  apiText('/api/admin/templates/'+pageTemplate+'/preview').then(html=>{if(active)setAddTemplatePreview(html)}).catch(()=>{if(active)setAddTemplatePreview('')})
  return()=>{active=false}
 },[pageTemplate])
 const [referenceLayout,setReferenceLayout]=useState<'property'|'archive'|null>(null)
 const [referenceHtml,setReferenceHtml]=useState('')
 const [referenceBusy,setReferenceBusy]=useState(false)
 const [listingPreview,setListingPreview]=useState<{name:string;html:string}|null>(null)
 const openListingPreview=async(p:Property)=>{setListingPreview({name:p.name,html:''});try{const html=await apiText('/api/admin/properties/'+p.id+'/latest-preview');setListingPreview(current=>current?{name:p.name,html}:null)}catch(e){setListingPreview(null);report(e)}}
 const openReference=async(kind:'property'|'archive')=>{setReferenceLayout(kind);setReferenceHtml('');setReferenceBusy(true);try{setReferenceHtml(await apiText('/api/admin/cms/reference-layouts/'+kind))}catch(e){setReferenceLayout(null);setError((e as Error).message)}finally{setReferenceBusy(false)}}
 const [notice,setNotice]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false)
 const report=(e:unknown)=>setError(e instanceof Error?e.message:String(e))
 const [loadingPages,setLoadingPages]=useState(true)
 const refresh=async()=>{
  setLoadingPages(true)
  try{
   const [list,editorial,template]=await Promise.allSettled([
    api<Property[]>('/api/admin/properties'),api<Editorial[]>('/api/admin/pages'),api<AccomTemplate[]>('/api/admin/templates')
   ])
   if(list.status==='fulfilled')setProperties(list.value)
   if(editorial.status==='fulfilled')setPages(editorial.value)
   if(template.status==='fulfilled')setTemplates(template.value)
   const failures=[['Listings',list],['Editorial pages',editorial],['Templates',template]] as const
   const errors=failures.flatMap(([label,result])=>result.status==='rejected'?[label+': '+String(result.reason instanceof Error?result.reason.message:result.reason)]:[])
   if(errors.length)setError(errors.join(' · '))
  }finally{setLoadingPages(false)}
 }
 useEffect(()=>{if(user?.role==='admin'||user?.role==='editor')refresh()},[user])
 if(!user)return <main className="wrap empty-state"><h2>Staff sign-in required</h2><button className="primary" onClick={()=>go('/login')}>Sign in</button></main>
 if(user.role==='student')return <main className="wrap empty-state"><h2>Staff access only</h2><button onClick={()=>go('/student')} className="outline">My portal</button></main>
 const action=async(task:()=>Promise<unknown>,success:string)=>{setError('');setBusy(true);try{await task();await refresh();setNotice(success)}catch(e){await refresh();report(e)}finally{setBusy(false)}}
 const allRecords=[...properties.filter(p=>!(p.is_demo&&p.slug==='iq-kingston'&&p.name==='iQ Kingston')).map(p=>({...p,kind:'property' as const,title:p.name})),...pages.map(p=>({...p,kind:'editorial' as const,name:p.title,city:'Editorial page',rooms:[] as Room[]}))]
 const moduleRecords=allRecords.filter(p=>module==='Category'?p.kind==='editorial'&&p.page_module!=='solution':module==='Solution'?p.kind==='editorial'&&p.page_module==='solution':module==='Property'?p.kind==='property':true)
 const filtered=moduleRecords
  .filter(p=>(p.title+' '+p.slug+' '+p.city).toLowerCase().includes(search.toLowerCase()))
  .filter(p=>module!=='Property'||!cityFilter||p.city===cityFilter)
  .filter(p=>(filter==='All'&&!p.archived)||(filter==='Archived'&&p.archived)||(filter==='Published'&&p.published&&!p.archived)||(filter==='Draft'&&(!p.published||p.has_unpublished_changes)&&!p.archived))
 const selectedRecords=filtered.filter(p=>selectedRows.includes(p.kind+'-'+p.id))
 const changeSelectedStatus=async(kind:'publish'|'archive'|'restore')=>{
  const records=selectedRecords.filter(p=>kind==='restore'?p.archived:kind==='archive'?!p.archived:!p.archived&&(!p.published||p.has_unpublished_changes))
  if(!records.length||!window.confirm((kind==='publish'?'Publish':kind==='archive'?'Archive':'Restore')+' '+records.length+' selected page(s)?'))return
  setBusy(true);setError('');const errors:string[]=[];let changed=0
  for(const p of records){try{await api('/api/admin/'+(p.kind==='property'?'properties':'pages')+'/'+p.id+'/'+kind,{method:'POST'});changed++}catch(e){errors.push(p.title+': '+(e as Error).message)}}
  await refresh();setSelectedRows([]);setBusy(false);setNotice(changed+' page(s) '+(kind==='publish'?'published':kind==='archive'?'archived':'restored')+'.');if(errors.length)setError(errors.join(' · '))
 }
 const deleteSelected=async()=>{const records=filtered.filter(p=>selectedRows.includes(p.kind+'-'+p.id));if(!records.length)return;if(records.some(p=>p.published)){setError('Archive published pages before deleting them.');return}if(!window.confirm('Permanently delete '+records.length+' selected page(s)?'))return;setBusy(true);setError('');const errors:string[]=[];let deleted=0;for(const p of records){try{await api('/api/admin/'+(p.kind==='property'?'properties':'pages')+'/'+p.id+'?edit_version='+p.edit_version,{method:'DELETE'});deleted++}catch(e){errors.push(p.title+': '+(e as Error).message)}}await refresh();setSelectedRows([]);setBusy(false);setNotice(deleted+' page(s) deleted.');if(errors.length)setError(errors.join(' · '))}
 const navigateModule=(next:typeof module)=>{setBulkMode(false);setCityFilter('');setSelectedRows([]);setModule(next);setSidebarOpen(false);setError('');setNotice('');setSearch('');setSelectedTemplate(null);setPreviewHTML('');setFilter(next==='Saved Drafts'?'Draft':next==='Published'?'Published':next==='Archived'?'Archived':'All');setTab(next==='Templates'?'Edit Template':'All Pages');setPageTitle('');setPageTemplate('')}
 const startEdit=(p:Property)=>{setEditing(p);setCreating(false)}
 const finishRoomManager=async(saved:boolean)=>{const id=roomParent?.id;if(saved)setNotice('Room changes saved');if(returnToEditor&&id&&saved){try{const fresh=await api<Property[]>('/api/admin/properties');setProperties(fresh);const property=fresh.find(p=>p.id===id);if(property)setEditing(property)}catch(e){report(e)}}else if(saved)await refresh();setRoomParent(null);setReturnToEditor(false)}
 const create=async()=>{
  if(pageTitle.trim().length<3){setError('Enter a page name of at least 3 characters.');return}
  if(!pageTemplate||((module==='Category'||module==='Solution')&&pageTemplate==='native-property')){setError('Choose an approved template.');return}
  if(pageTemplate==='native-property'){
   await action(async()=>{
    const created=await api<Property>('/api/admin/properties/draft',{method:'POST',body:JSON.stringify({name:pageTitle.trim(),use_listing2_template:includeExample,clean_start:!includeExample})})
    setEditing(created);setCreating(false);setTab('All Pages');setPageTitle('');setIncludeExample(false)
   },'Draft created. Add property details before publishing.');return
  }
  await action(async()=>{
   const created=await api<Editorial>('/api/admin/pages',{method:'POST',body:JSON.stringify({title:pageTitle.trim(),template_id:Number(pageTemplate),page_module:module==='Solution'?'solution':'category'})})
   setEditEditorial(created);setTab('All Pages');setPageTitle('')
  },'Editorial draft created.')
 }
 const duplicateLayout=async(p:Property)=>{const title=window.prompt('Name of the new property',p.name+' copy');if(title===null)return;if(title.trim().length<3){setError('Enter a property name of at least 3 characters.');return}await action(async()=>{const created=await api<Property>('/api/admin/properties/draft',{method:'POST',body:JSON.stringify({name:title.trim(),clean_start:true,copy_layout_id:p.id})});setEditing(created);setCreating(false);setTab('All Pages')},'New draft created from listing layout.')}
 const openTemplate=(t:AccomTemplate)=>{setSelectedTemplate(t);setMappingFields(t.fields.map(f=>({...f})));apiText('/api/admin/templates/'+t.id+'/preview').then(setPreviewHTML).catch(report)}
 const upload=async()=>{
  if(!file)return setError('Choose an HTML file, project ZIP or page component.')
  setBusy(true);setError('');setInspection(null);setSelectedSource('')
  try{
   const body=new FormData();body.append('file',file)
   if(/\\.html?$/i.test(file.name)){
     body.append('name',templateName||file.name.replace(/\\.html?$/i,''))
     const t=await api<AccomTemplate>('/api/admin/templates',{method:'POST',body})
     await refresh();openTemplate(t)
     setNotice('HTML imported. Review detected sections and fields before approval.')
   }else{
     const result=await api<ProjectInspection>('/api/admin/projects/inspect',{method:'POST',body})
     setInspection(result)
     setSelectedSource(result.pages.find(p=>p.renderable_html)?.file||result.pages[0]?.file||'')
     setNotice('Project scanned safely. Review the discovered pages and choose a built HTML page to import.')
   }
  }catch(e){report(e)}finally{setBusy(false)}
 }
 const importSelectedSource=async()=>{
  if(!file||!selectedSource)return
  setBusy(true);setError('')
  try{
   const body=new FormData();body.append('file',file);body.append('source_path',selectedSource);body.append('name',templateName||selectedSource.split('/').pop()?.replace(/\\.html?$/i,'')||'Imported page')
   const t=await api<AccomTemplate>('/api/admin/templates/import-project',{method:'POST',body})
   await refresh();openTemplate(t);setInspection(null);setNotice('Built HTML page imported. Review content mapping before approval.')
  }catch(e){report(e)}finally{setBusy(false)}
 }
 const saveMapping=async()=>{if(!selectedTemplate)return;await action(async()=>{const t=await api<AccomTemplate>('/api/admin/templates/'+selectedTemplate.id,{method:'PATCH',body:JSON.stringify({fields:mappingFields,approved:true})});openTemplate(t)},'Template mapping approved')}
 const forkTemplate=async()=>{if(!selectedTemplate)return;await action(async()=>{const copy=await api<AccomTemplate>('/api/admin/templates/'+selectedTemplate.id+'/fork',{method:'POST'});openTemplate(copy)},'Template copy created')}
 const structuralChange=async(operation:'reorder'|'delete'|'duplicate'|'import',sectionId='',orderedIds:string[]=[],sourceId?:number)=>{
  if(!selectedTemplate||templateInUse||user.role!=='admin'||busy)return
  if(JSON.stringify(mappingFields)!==JSON.stringify(selectedTemplate.fields)){setError('Save or reload the field mapping before editing sections.');return}
  if(operation==='delete'&&!window.confirm('Delete this section from the template?'))return
  await action(async()=>{const updated=await api<AccomTemplate>('/api/admin/templates/'+selectedTemplate.id+'/sections',{method:'POST',body:JSON.stringify({operation,section_id:sectionId,ordered_section_ids:orderedIds,source_template_id:sourceId,revision:selectedTemplate.revision})});openTemplate(updated);setImportSection('')},'Section changes saved. Review and approve the template.')
 }
 const moveSection=(from:string,to:string,after=false)=>{if(!selectedTemplate||from===to)return;const ids=selectedTemplate.sections.map(s=>s.id).filter(id=>id!==from);const at=ids.indexOf(to);if(at<0)return;ids.splice(at+(after?1:0),0,from);void structuralChange('reorder','',ids)}
 return <main className="category-shell">
  <aside inert={!!(editing||creating)} className={"category-sidebar"+(sidebarOpen?" ae-sidebar-open":"")}><div className="category-sidebar-brand"><Logo/></div><nav aria-label="Admin navigation" className="ae-admin-nav">{([{name:"Property",icon:Building2},{name:"Category",icon:Layers}] as {name:typeof module;icon:typeof Layers}[]).map(item=><button type="button" key={item.name} className={"category-sidebar-item"+(module===item.name?" active":"")} aria-current={module===item.name?"page":undefined} onClick={()=>navigateModule(item.name)}><item.icon size={17}/>{item.name==="Property"?"Property":"Archive Listing"}<ChevronRight size={15} className="ae-nav-chevron"/></button>)}</nav><div className="category-sidebar-spacer"/><button className="category-exit" onClick={()=>{token='';sessionStorage.removeItem('accom_token');window.location.href='/login'}}><LogOut size={16}/> Sign out</button></aside>
  <div className="category-content" inert={!!(editing||creating)}><div className="category-heading"><div className="ae-heading-title"><button type="button" className="ae-menu-toggle" aria-label="Toggle navigation" aria-expanded={sidebarOpen} onClick={()=>setSidebarOpen(v=>!v)}><Menu size={22}/></button><span className="ae-breadcrumb">Accom <ChevronRight size={14}/> <strong>{moduleTitle}</strong></span></div><div className="category-heading-actions"><button className="ae-password-link" onClick={()=>{setPasswordError('');setCurrentPassword('');setNewPassword('');setConfirmPassword('');setPasswordOpen(true)}}>Change password</button><span className="signed-user">{user.role}</span><span className="ae-user-avatar" aria-label={user.name}>{user.email[0].toUpperCase()}</span></div></div>
  <h1 className="ae-module-title">{moduleTitle}</h1>{module==='Category'&&<div className="ae-catalogue-shortcut"><a className="outline" href="/listings" target="_blank" rel="noopener noreferrer">View published listings <ArrowUpRight size={15}/></a></div>}
  {(module==='Category'||module==='Solution'||module==='Property')&&<nav className="category-tabs" role="tablist" aria-label={moduleTitle+' tabs'}>{(['All Pages','Add Page',...(user.role==='admin'?['Edit Template' as const]:[])] as typeof tab[]).map(t=><button key={t} type="button" className={tab===t?'active':''} aria-selected={tab===t} role="tab" onClick={()=>{setTab(t);setError('');setNotice('')}}>{module==='Property'?(t==='All Pages'?'All Properties':t==='Add Page'?'Add Property':t):t}</button>)}</nav>}
    {error&&<div className="error admin-message" role="alert">{error}<button onClick={()=>setError('')} aria-label="Dismiss error">×</button></div>}
  {notice&&<div className="notice admin-message" role="status">{notice}<button onClick={()=>setNotice('')} aria-label="Dismiss message">×</button></div>}
  {tab==='All Pages'&&module!=='Media Library'&&module!=='Shared Content'&&module!=='SEO'&&<>
    <div className="category-list-toolbar" role="search">
      <div className="category-filters" role="group" aria-label="Page publishing status">{((module==='Saved Drafts'?['Draft']:module==='Published'?['Published']:module==='Archived'?['Archived']:['All','Published','Draft']) as typeof filter[]).map(t=><button key={t} type="button" aria-pressed={filter===t} className={filter===t?'selected':''} onClick={()=>setFilter(t)}>{t}<small>{t==='All'?moduleRecords.filter(p=>!p.archived).length:t==='Published'?moduleRecords.filter(p=>p.published&&!p.archived).length:t==='Archived'?moduleRecords.filter(p=>p.archived).length:moduleRecords.filter(p=>(!p.published||p.has_unpublished_changes)&&!p.archived).length}</small></button>)}</div>
      <div className="category-search"><Search size={16}/><input aria-label={module==='Property'?'Search properties':'Search pages'} type="search" placeholder={module==='Property'?'Search properties or cities…':'Search pages or cities…'} value={search} onChange={e=>{setSearch(e.target.value);setSelectedRows([])}}/></div>{module==='Property'&&<select className="ae-city-filter" aria-label="Filter by city" value={cityFilter} onChange={e=>{setCityFilter(e.target.value);setSelectedRows([])}}><option value="">All cities</option>{Array.from(new Set(properties.filter(p=>!p.archived&&p.city).map(p=>p.city))).sort().map(city=><option key={city}>{city}</option>)}</select>}
    </div>
    <div className="category-table-wrap">
      {selectedRecords.length>0&&<div className="ae-bulk-actions"><span>{selectedRecords.length} selected</span>
        {selectedRecords.length===1&&<button type="button" className="outline" disabled={busy} onClick={()=>{const p=selectedRecords[0];if(p.kind==='property')void openListingPreview(p as Property);else{apiText('/api/admin/pages/'+p.id+'/preview').then(setPreviewHTML).catch(report);setSelectedTemplate(null)}}}>Preview</button>}
        {user.role==='admin'&&<>
          {selectedRecords.length===1&&selectedRecords[0].kind==='property'&&<button type="button" className="outline" disabled={busy} onClick={()=>void duplicateLayout(selectedRecords[0] as Property)}>Duplicate layout</button>}
          {selectedRecords.some(p=>!p.archived&&(!p.published||p.has_unpublished_changes))&&<button type="button" className="outline" disabled={busy} onClick={()=>void changeSelectedStatus('publish')}>{module==='Property'?'Push selected to listing':'Publish selected'}</button>}
          {selectedRecords.some(p=>!p.archived)&&<button type="button" className="outline" disabled={busy} onClick={()=>void changeSelectedStatus('archive')}>Archive selected</button>}
          {selectedRecords.some(p=>p.archived)&&<button type="button" className="outline" disabled={busy} onClick={()=>void changeSelectedStatus('restore')}>Restore selected</button>}
          <button type="button" className="outline ae-bulk-delete" disabled={busy} onClick={()=>void deleteSelected()}><Trash2 size={15}/> Delete selected</button>
        </>}<button type="button" className="outline" onClick={()=>setSelectedRows([])}>Clear</button></div>}
      <div className="category-table-header"><span><input aria-label="Select all visible pages" type="checkbox" checked={filtered.length>0&&filtered.every(p=>selectedRows.includes(p.kind+'-'+p.id))} onChange={e=>setSelectedRows(e.target.checked?filtered.map(p=>p.kind+'-'+p.id):[])}/></span><span>{module==='Property'?'Property Name':'Page Name'}</span><span>Template</span><span>Status</span><span>Updated</span><span>Action</span></div>
      <div className="category-page-list">
      {filtered.map(p=><article key={p.kind+'-'+p.id} className="category-page-row">
        <span><input type="checkbox" aria-label={"Select "+p.title} checked={selectedRows.includes(p.kind+"-"+p.id)} onChange={e=>setSelectedRows(prev=>e.target.checked?[...prev,p.kind+"-"+p.id]:prev.filter(k=>k!==p.kind+"-"+p.id))}/></span><div className="category-table-name"><h3>{p.title}</h3><small>/{p.slug}/{p.kind==='property'&&p.city?' · '+p.city:''}{p.has_unpublished_changes?' · Unpublished changes':''}</small></div>
        <span className="category-table-type">{p.kind==='property'?'Property':(templates.find(t=>t.id===(p as Editorial).template_id)?.name||'Imported template')}</span>
        <span className={'category-page-status '+(p.archived?'archived':p.published?'published':'draft')}>{p.archived?'Archived':p.published?'Published':'Draft'}</span>
        <span className="category-table-date">{p.kind==='property'&&p.verified_at?fmt(p.verified_at):'—'}</span>
        <div className="category-page-actions">
          <details className="category-row-action-menu" onToggle={e=>{const menu=e.currentTarget;if(!menu.open)return;const anchor=menu.querySelector("summary")?.getBoundingClientRect();const dropdown=menu.querySelector<HTMLElement>(".category-row-action-dropdown");if(!anchor||!dropdown)return;const height=Math.min(dropdown.scrollHeight+12,window.innerHeight-16);dropdown.style.top=Math.max(8,Math.min(anchor.bottom+7,window.innerHeight-height-8))+"px";dropdown.style.right=Math.max(8,window.innerWidth-anchor.right)+"px"}}><summary aria-label="Actions">•••</summary><div className="category-row-action-dropdown">
            {!p.archived&&(user.role!=='editor'||!p.published)&&<button type="button" onClick={e=>{e.currentTarget.closest('details')?.removeAttribute('open');p.kind==='property'?startEdit(p as Property):setEditEditorial(p as Editorial)}}>{p.kind==='property'?'Edit property':'Edit page'}</button>}
            {p.kind==='property'&&!p.archived&&user.role==='admin'&&<button type="button" disabled={busy||(p.published&&!p.has_unpublished_changes)} onClick={e=>{e.currentTarget.closest('details')?.removeAttribute('open');if(window.confirm((p.published?'Push updated property':'Push property')+' "'+p.title+'" to the public listing?'))void action(async()=>{await api('/api/admin/properties/'+p.id+'/publish',{method:'POST'})},'Property pushed to listing.')}}><ArrowUpRight size={15}/> {p.published&&!p.has_unpublished_changes?'Pushed to listing':'Push to listing'}</button>}
            {user.role==='admin'&&<button type="button" className="ae-delete-page" onClick={e=>{e.currentTarget.closest('details')?.removeAttribute('open');if(p.published){setError('Archive this published page before deleting it.');return}if(window.confirm('Permanently delete "'+p.title+'"? This cannot be undone.'))void action(async()=>{await api('/api/admin/'+(p.kind==='property'?'properties':'pages')+'/'+p.id+'?edit_version='+p.edit_version,{method:'DELETE'});setSelectedRows(prev=>prev.filter(k=>k!==p.kind+'-'+p.id))},'Page deleted.')}}><Trash2 size={15}/> {p.kind==='property'?'Delete property':'Delete page'}</button>}
          </div></details>
        </div>
      </article>)}
      {!filtered.length&&<div className="category-empty"><strong>{loadingPages?'Loading pages…':error?'Could not load all page records.':module==='Property'?'No properties here yet.':'No pages here yet.'}</strong>{!loadingPages&&error&&<button type="button" className="outline" onClick={()=>{setError('');void refresh()}}>Retry loading pages</button>}{(module==='Category'||module==='Solution'||module==='Property')&&<button type="button" className="primary" onClick={()=>setTab('Add Page')}>{module==='Property'?'Add a property':'Add a page'} <ArrowRight size={15}/></button>}</div>}
      </div>
    </div>
    {(module==='Category'||module==='Solution'||module==='Property')&&moduleRecords.some(p=>p.archived)&&<button type="button" className="category-archived-link" onClick={()=>setFilter(cur=>cur==='Archived'?'All':'Archived')}>{filter==='Archived'?'← Back to active pages':'View archived pages'}</button>}
  </>}
  {tab==='Add Page'&&module==='Property'&&<div className="ae-create-mode" role="group" aria-label="Listing creation mode"><button type="button" aria-pressed={!bulkMode} onClick={()=>setBulkMode(false)}>Single property</button><button type="button" aria-pressed={bulkMode} onClick={()=>setBulkMode(true)}>Bulk create</button></div>}
  {tab==='Add Page'&&module==='Property'&&bulkMode&&<BulkListingWorkspace sources={properties.filter(p=>!p.archived).map(p=>({id:p.id,name:p.name,city:p.city}))} request={(payload)=>api('/api/admin/properties/bulk-draft',{method:'POST',body:JSON.stringify(payload)})} onComplete={async count=>{await refresh();setBulkMode(false);setTab('All Pages');setFilter('Draft');setSearch('');setCityFilter('');setNotice(count+' independent listing drafts created.')}}/>}
  {tab==='Add Page'&&!(module==='Property'&&bulkMode)&&(()=>{const choices=module==='Property'?[{id:-1,name:'Property Page',category:'Property Page',sections:[{id:'gallery',name:'Gallery'},{id:'top',name:'Property identity'},...NATIVE_ORDER.map(id=>({id,name:NATIVE_LABELS[id]})),{id:'enquiry',name:'Enquiry rail'}]}]:templates.filter(t=>t.approved&&!t.retired).map(t=>({...t,category:moduleTitle}));const selectedId=pageTemplate==='native-property'?-1:pageTemplate?Number(pageTemplate):null;return <AddPageWorkspace propertyMode={module==='Property'} name={pageTitle} selectedId={selectedId} templates={choices} selected={choices.find(t=>t.id===selectedId)||null} previewHtml={addTemplatePreview} busy={busy} isAdmin={user.role==='admin'} onNameChange={setPageTitle} includeExample={includeExample} onExampleChange={setIncludeExample} onSelect={id=>setPageTemplate(id===-1?'native-property':id===null?'':String(id))} onSubmit={()=>void create()} onCancel={()=>{setPageTitle('');setPageTemplate('');setTab('All Pages')}} onUpload={()=>setTab('Edit Template')}/>})()}
  {tab==='Edit Template'&&<section className="category-template-workspace">
    {module!=='Property'&&<><div className="category-split-workspace category-import-workspace">
      <div className="category-form-card category-import-form">
        <h2>Edit Template</h2>
        <p className="category-import-subtitle">Import an HTML template or select an existing one.</p>
        <div className="category-upload-card">
          <label className="category-upload-drop">
            <span className="category-upload-glyph"><Upload size={25}/></span>
            <strong>{file?'File selected':'Drop a project file here'}</strong>
            <span className="category-file-button">{file?'Choose another':'Choose file'}</span>
            <input type="file" accept=".html,.htm,.zip,.jsx,.tsx,.vue,.svelte,.astro" onChange={e=>{setFile(e.target.files?.[0]||null);setInspection(null);setSelectedSource('');setSelectedTemplate(null)}}/>
            <small>{file?.name||'HTML up to 1.5 MB · project ZIP up to 24 MB · JSX / TSX / Vue / Astro'}</small>
          </label>
          <label>Template name (optional)<input value={templateName} onChange={e=>setTemplateName(e.target.value)} placeholder="e.g. Student residence detail"/></label>
          <button type="button" className="primary category-submit" disabled={busy||user.role!=='admin'||!file} onClick={upload}>{busy?'Inspecting…':'Inspect project'} <ArrowRight size={16}/></button>
        </div>
        
      </div>
      <div className="category-template-preview-pane">
        <div className="category-preview-pane-heading"><h3>Template Inspection</h3><span className="category-light-status">{inspection?'Project inspected':selectedTemplate?'Mapped template':'Ready to inspect'}</span></div>
        <div className="category-frame-shell" ref={templateFrameContainer}>
         <div className="category-frame-scaled" style={{width:1280*templateFrameScale,height:960*templateFrameScale}}>
         {inspection?<div className="category-source-preview-message"><ImageIcon size={31}/><strong>{inspection.pages.length} routes or components detected</strong><p>Select a route in the inspection panel below. A pixel-accurate live preview needs a static build/export and its assets.</p></div>:
          selectedTemplate&&previewHTML?<iframe title="Imported template preview" srcDoc={previewHTML} sandbox="" style={{width:1280,height:960,transform:'scale('+templateFrameScale+')',transformOrigin:'top left'}}/>:
          <div className="category-source-preview-message"><LayoutTemplate size={31}/><strong>No template selected</strong><p>Upload a new editorial template or select an existing one. The Property Page master is available in Property → Edit Template.</p></div>}
         </div>
        </div>
        <p className="category-preview-helper">Imported project fields and pages appear below after inspection.</p>
      </div>
    </div>
    {inspection&&<section className="category-project-results">
      <div className="category-detection-header"><div><span className="eyebrow">PROJECT DISCOVERY</span><h3>{inspection.filename}</h3><p>{inspection.framework} · {inspection.pages.length} page candidates · {inspection.total_fields} text and media candidates</p></div></div>
      <div className="category-project-content">
        <div className="category-project-routes"><h4>Detected routes & components</h4>{inspection.pages.map(p=><button key={p.file} type="button" className={selectedSource===p.file?'selected':''} onClick={()=>setSelectedSource(p.file)}><strong>{p.route}</strong><span>{p.file}</span><small>{p.renderable_html?'HTML ready for mapping':'Source · build required'}</small></button>)}</div>
        <div className="category-project-fields">{inspection.pages.filter(p=>p.file===selectedSource).map(p=><div key={p.file}><h4>{p.route==='(component)'?p.file:p.route}</h4><p>{p.type} · {p.fields.length} detected fields</p><div className="category-project-field-list">{p.fields.length?p.fields.map((field,i)=><div key={i}><span>{field.kind}{field.tag?' · '+field.tag:''}</span><strong>{field.value}</strong></div>):<p>No static fields found. Dynamic content may be loaded at runtime.</p>}</div>{p.renderable_html&&file?.name.endsWith('.zip')?<button type="button" className="primary" disabled={busy} onClick={importSelectedSource}>Import this HTML page <ArrowRight size={15}/></button>:<div className="category-project-note"><strong>Build/export required for visual editing.</strong><p>The source was analyzed, but it cannot be rendered as the original site without its compiled assets and runtime. {inspection.recommended_build_command} and upload the output ZIP.</p></div>}</div>)}</div>
      </div>
    </section>}
    </>}
    {module==='Property'&&<ListingTemplateWorkspace admin={user.role==='admin'} preview={()=>void openReference('property')}/>}
    {module!=='Property'&&templates.some(t=>!t.retired)&&<div className="category-template-library"><div className="category-subheading"><h3>Uploaded templates</h3><span>{templates.filter(t=>!t.retired).length} total</span></div><div className="category-template-list">{templates.filter(t=>!t.retired).map(t=><button key={t.id} type="button" className={selectedTemplate?.id===t.id?'selected':''} aria-pressed={selectedTemplate?.id===t.id} onClick={()=>openTemplate(t)}><strong>{t.name}</strong><small>{t.sections.length} sections · {t.fields.length} fields · {t.approved?'Approved':'Needs review'}</small></button>)}</div></div>}
   {module!=='Property'&&selectedTemplate&&<div className="category-detection-results">
    <div className="category-detection-header"><div><span className="eyebrow">DETECTION RESULTS</span><h3>{selectedTemplate.name}</h3><p>Inspect all detected sections, field types, original values and edit permissions.</p></div><div className="category-detection-metrics"><div><strong>{selectedTemplate.sections.length}</strong><span>Sections</span></div><div><strong>{mappingFields.length}</strong><span>Fields</span></div><div><strong>{mappingFields.filter(f=>f.mode==='page').length}</strong><span>Editable</span></div></div></div>
    <div className="category-detection-layout">
     <div className="category-detection-map"><div className="category-map-topbar"><h4>Detected sections</h4><span>{selectedTemplate.sections.length} mapped</span></div>
      {user.role==='admin'&&<div className="ae-template-tools"><button type="button" className="outline tiny" disabled={busy} onClick={forkTemplate}><Copy size={14}/> Duplicate template</button>{templateInUse?<p>Used by an existing page. Duplicate this template to edit its structure or permissions.</p>:<><label>Source template<select value={importTemplate} onChange={e=>{setImportTemplate(e.target.value);setImportSection('')}}><option value="">Choose template</option>{templates.filter(t=>t.id!==selectedTemplate.id&&!t.retired).map(t=><option key={t.id} value={t.id}>{t.name}</option>)}</select></label><label>Section<select value={importSection} onChange={e=>setImportSection(e.target.value)}><option value="">Choose section</option>{templates.find(t=>String(t.id)===importTemplate)?.sections.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label><button type="button" className="outline tiny" disabled={busy||!importTemplate||!importSection} onClick={()=>structuralChange('import',importSection,[],Number(importTemplate))}>Import section</button></>}</div>}
      {selectedTemplate.sections.map((sec,i)=>{const fields=mappingFields.filter(f=>f.section_id===sec.id);return <details className="category-map-section" key={sec.id} open onDragOver={e=>{if(dragSection&&!templateInUse)e.preventDefault()}} onDrop={e=>{e.preventDefault();if(dragSection)moveSection(dragSection,sec.id,e.clientY>e.currentTarget.getBoundingClientRect().top+e.currentTarget.getBoundingClientRect().height/2);setDragSection('')}}>
       <summary><span className="category-section-number">{String(i+1).padStart(2,'0')}</span><span className="category-section-title">{sec.name}<small>{sec.id}</small></span><span className="category-section-count">{fields.length} {fields.length===1?'field':'fields'}</span><button type="button" className="ae-section-mode" disabled={user.role!=='admin'||templateInUse||!fields.length} onClick={e=>{e.preventDefault();e.stopPropagation();const mode=fields.every(f=>f.mode==='static')?'page':'static';setMappingFields(prev=>prev.map(f=>f.section_id===sec.id?{...f,mode}:f))}}>{fields.every(f=>f.mode==='static')?'Static':'Editable'}</button><ChevronDown size={16}/></summary>
       {user.role==='admin'&&!templateInUse&&<div className="ae-section-actions"><span className="ae-section-grip" draggable={!busy} title="Drag to reorder" onDragStart={e=>{setDragSection(sec.id);e.dataTransfer.effectAllowed='move';e.dataTransfer.setData('text/plain',sec.id)}} onDragEnd={()=>setDragSection('')}><GripVertical size={17}/></span><button type="button" aria-label={'Move '+sec.name+' up'} disabled={busy||i===0} onClick={()=>moveSection(sec.id,selectedTemplate.sections[i-1].id)}><ArrowUp size={15}/></button><button type="button" aria-label={'Move '+sec.name+' down'} disabled={busy||i===selectedTemplate.sections.length-1} onClick={()=>moveSection(sec.id,selectedTemplate.sections[i+1].id,true)}><ArrowDown size={15}/></button><button type="button" aria-label={'Duplicate '+sec.name} disabled={busy} onClick={()=>structuralChange('duplicate',sec.id)}><Copy size={15}/></button><button type="button" aria-label={'Delete '+sec.name} disabled={busy||selectedTemplate.sections.length<=1} onClick={()=>structuralChange('delete',sec.id)}><Trash2 size={15}/></button></div>}
       {fields.length?<div className="category-map-fields"><div className="category-map-column-head"><span>Field name</span><span>Detected content / type</span><span>Editing</span></div>{fields.map(f=><div className="category-map-field" key={f.key}>
         <label><span className="sr-only">Field name</span><input aria-label={'Field name for '+f.key} value={f.label} onChange={e=>setMappingFields(prev=>prev.map(x=>x.key===f.key?{...x,label:e.target.value}:x))}/></label>
         <div className="category-field-info"><span>{f.kind} · {f.tag||'element'}</span><small title={f.default}>{f.default?.trim()||'No default value'}</small></div>
         <label><span className="sr-only">Edit permissions</span><select aria-label={'Editing mode for '+f.key} value={f.mode} onChange={e=>setMappingFields(prev=>prev.map(x=>x.key===f.key?{...x,mode:e.target.value as 'static'|'page'}:x))}><option value="page">Editable</option><option value="static">Static</option></select></label>
       </div>)}</div>:<p className="category-no-fields">No editable content detected in this section.</p>}
      </details>})}
      <div className="category-map-footer"><span>{selectedTemplate.approved?'Approved template · update its mapping below':'Review before approval.'}</span>{user.role==='admin'&&<button type="button" className="primary" disabled={busy||templateInUse} onClick={saveMapping}>Save & approve</button>}</div>
     </div>
     <aside className="category-detection-preview"><div className="category-preview-title"><h4>Visual preview</h4><p>Sanitized HTML from the selected template</p></div><iframe title={'Preview of '+selectedTemplate.name} className="category-preview-frame" sandbox="" srcDoc={previewHTML}/></aside>
    </div>
   </div>}
  </section>}
  {module==='Media Library'&&user.role==='admin'&&<section className="ae-admin-panel"><form className="ae-media-upload" onSubmit={async e=>{e.preventDefault();if(!assetFile)return;setBusy(true);setError('');try{const body=new FormData();body.append('file',assetFile);body.append('alt',assetAlt);await api('/api/admin/media',{method:'POST',body});setAssets(await api<typeof assets>('/api/admin/media'));setAssetAlt('');setAssetFile(null);setNotice('Image uploaded')}catch(e){report(e)}finally{setBusy(false)}}}><label>Image<input type="file" accept="image/jpeg,image/png,image/webp" required onChange={e=>setAssetFile(e.target.files?.[0]||null)}/></label><label>Alt text<input maxLength={240} value={assetAlt} onChange={e=>setAssetAlt(e.target.value)}/></label><button className="primary" disabled={busy||!assetFile}>Upload image</button></form><div className="ae-media-grid">{assets.map(asset=><article key={asset.id} className="ae-media-item"><img src={asset.url} alt={asset.alt||''} loading="lazy"/><strong title={asset.filename}>{asset.filename}</strong><small>{asset.alt||'No alt text'}</small><div className="ae-media-actions"><button type="button" className="outline tiny" onClick={()=>setMediaEditing({id:asset.id,filename:asset.filename,alt:asset.alt})}>Edit details</button><button type="button" className="outline tiny" onClick={async()=>{try{setMediaUsage({id:asset.id,rows:await api('/api/admin/media/'+asset.id+'/usage')})}catch(e){report(e)}}}>Usage</button></div><button type="button" className="outline tiny" onClick={async()=>{try{await navigator.clipboard.writeText(new URL(asset.url,window.location.origin).href);setNotice('Image URL copied')}catch(e){report(e)}}}>Copy URL</button></article>)}</div>{!assets.length&&<p>No images uploaded yet.</p>}{mediaEditing&&<div className="drawer-shade"><div className="drawer"><div className="drawer-header"><h2>Media details</h2><button onClick={()=>setMediaEditing(null)} aria-label="Close media details"><X/></button></div><form className="drawer-form" onSubmit={async e=>{e.preventDefault();try{const updated=await api<typeof assets[number]>('/api/admin/media/'+mediaEditing.id,{method:'PATCH',body:JSON.stringify(mediaEditing)});setAssets(prev=>prev.map(x=>x.id===updated.id?updated:x));setMediaEditing(null);setNotice('Media details saved')}catch(e){report(e)}}}><label>Filename<input required maxLength={220} value={mediaEditing.filename} onChange={e=>setMediaEditing({...mediaEditing,filename:e.target.value})}/></label><label>Alt text<input maxLength={240} value={mediaEditing.alt} onChange={e=>setMediaEditing({...mediaEditing,alt:e.target.value})}/></label><small>Existing page-specific alt text remains unchanged.</small><button className="primary">Save details</button></form></div></div>}{mediaUsage&&<div className="drawer-shade"><div className="drawer"><div className="drawer-header"><h2>Asset usage</h2><button onClick={()=>setMediaUsage(null)} aria-label="Close usage"><X/></button></div><div className="drawer-form">{mediaUsage.rows.map(r=><div className="ae-defaults-row" key={r.kind+'-'+r.id+'-'+r.version}><strong>{r.name}</strong><small>{r.kind} · {r.version}</small></div>)}{!mediaUsage.rows.length&&<p>No direct CMS references found.</p>}</div></div></div>}</section>}
  {module==='SEO'&&<SeoManagementPanel admin={user.role==='admin'} openPage={(kind,id)=>{if(kind==='property'){const p=properties.find(x=>x.id===id);if(p)startEdit(p)}else{const p=pages.find(x=>x.id===id);if(p)setEditEditorial(p)}}}/>}
  {module==='Shared Content'&&<><CmsDefaultsPanel admin={user.role==='admin'} mode="copy"/><SharedUsagePanel admin={user.role==='admin'}/></>}
  </div>
  {passwordOpen&&<div className="drawer-shade"><div className="drawer" role="dialog" aria-modal="true" aria-label="Change password"><div className="drawer-header"><h2>Change password</h2><button onClick={()=>setPasswordOpen(false)} aria-label="Close change password"><X/></button></div><form className="drawer-form" onSubmit={async e=>{e.preventDefault();setPasswordError('');if(newPassword!==confirmPassword){setPasswordError('Passwords do not match');return}setPasswordBusy(true);try{await api('/api/auth/change-password',{method:'POST',body:JSON.stringify({current_password:currentPassword,new_password:newPassword})});token='';sessionStorage.removeItem('accom_token');window.location.href='/login'}catch(e){setPasswordError((e as Error).message)}finally{setPasswordBusy(false)}}}><label>Current password<input type="password" autoComplete="current-password" required value={currentPassword} onChange={e=>setCurrentPassword(e.target.value)}/></label><label>New password<input type="password" autoComplete="new-password" minLength={12} maxLength={128} required value={newPassword} onChange={e=>setNewPassword(e.target.value)}/></label><label>Confirm password<input type="password" autoComplete="new-password" minLength={12} maxLength={128} required value={confirmPassword} onChange={e=>setConfirmPassword(e.target.value)}/></label>{passwordError&&<p className="error" role="alert">{passwordError}</p>}<div className="ae-media-actions"><button type="button" className="outline" onClick={()=>setPasswordOpen(false)}>Cancel</button><button className="primary" disabled={passwordBusy}>Change password</button></div></form></div></div>}
  {(editing||creating)&&<PropertyEditor cities={[...new Set(properties.map(p=>p.city).filter(Boolean))]} source={editing} close={(next='Property')=>{setEditing(null);setCreating(false);navigateModule(next);void refresh()}} saved={()=>{refresh().then(()=>{setEditing(null);setCreating(false);setTab('All Pages');setNotice('Property saved as draft')})}} editRoom={(chosen,property)=>{setReturnToEditor(true);setEditing(property);setRoomParent(property);setRoom(chosen?property.rooms?.find(r=>r.id===chosen.id)||chosen:null)}}/>}
  {roomParent&&<RoomManager p={roomParent} close={()=>void finishRoomManager(false)} saved={()=>void finishRoomManager(true)} current={room} setCurrent={setRoom}/>}
  {referenceLayout&&<div className="category-preview-overlay" role="dialog" aria-modal="true" aria-label="Latest design reference"><div className="category-preview-bar"><div><strong>{referenceLayout==='property'?'Latest Property Page':'Latest listing archive'}</strong></div><button type="button" className="outline tiny" onClick={()=>{setReferenceLayout(null);setReferenceHtml('')}}>Close <X size={15}/></button></div>{referenceBusy?<div className="loading">Loading reference…</div>:<iframe className="category-preview-full" title="Latest Skill Salazar design reference" sandbox="" srcDoc={referenceHtml}/>}</div>}
  {listingPreview&&<div className="category-preview-overlay" role="dialog" aria-modal="true" aria-label="Listing preview"><div className="category-preview-bar"><strong>{listingPreview.name}</strong><button type="button" className="outline tiny" onClick={()=>setListingPreview(null)}>Close <X size={15}/></button></div>{listingPreview.html?<iframe className="category-preview-full" title="Listing preview" sandbox="allow-scripts allow-same-origin" srcDoc={listingPreview.html}/>:<p className="loading">Loading…</p>}</div>}
  {preview&&<div className="category-preview-overlay"><div className="category-preview-bar"><strong>Preview · {preview.name} {preview.published?'':'(Draft)'}</strong><button className="outline tiny" onClick={()=>setPreview(null)}>Close preview <X size={15}/></button></div><div className="category-preview-scroll"><Listing slug={preview.slug} go={go} user={user} previewData={preview}/></div></div>}
  {previewHTML&&!selectedTemplate&&<div className="category-preview-overlay"><div className="category-preview-bar"><strong>Editorial page preview</strong><button className="outline tiny" onClick={()=>setPreviewHTML('')}>Close <X size={15}/></button></div><iframe title="Editorial page preview" sandbox="" className="category-preview-full" srcDoc={previewHTML}/></div>}
  {editEditorial&&<EditorialEditor page={editEditorial} templates={templates} close={()=>setEditEditorial(null)} onSaved={async()=>{await refresh();setEditEditorial(null);setNotice('Page saved')}}/>}
 </main>
}
async function apiText(path:string):Promise<string>{const response=await fetch(path,{headers:token?{Authorization:'Bearer '+token}:{}});if(!response.ok)throw new Error('Preview unavailable ('+response.status+')');return response.text()}

type CmsDefaultsData={version:number;section_order:string[];static_sections:string[];shared_copy:Record<string,string>;sections:{id:string;title:string}[];shared_fields:{key:string;section:string;label:string}[]}
function CityCataloguePanel(){
 const [cities,setCities]=useState<{slug:string;city:string;published:number;drafts:number}[]>([])
 const [error,setError]=useState('')
 const load=()=>{setError('');api<typeof cities>('/api/admin/cms/cities').then(setCities).catch(e=>setError(e.message))}
 useEffect(load,[])
 return <section className="ae-city-catalogue"><div className="ae-city-catalogue-head"><strong>City categories</strong><a className="outline tiny" href="/listings" target="_blank" rel="noopener noreferrer">Open catalogue <ArrowRight size={14}/></a></div>{error&&<p role="alert">{error}</p>}{cities.length?<div className="ae-city-catalogue-list">{cities.map(c=><article key={c.slug}><div><strong>{c.city}</strong><small>{c.published} published · {c.drafts} drafts</small></div>{c.published>0?<a href={'/listings/'+encodeURIComponent(c.slug)} target="_blank" rel="noopener noreferrer">View page <ArrowRight size={13}/></a>:<small>Not published</small>}</article>)}</div>:<small>City categories are generated from your property inventory.</small>}</section>
}

const NATIVE_ORDER=['overview','offers','amenities','location','ambassadors','rooms','rules','payments','faqs','reviews','similar-properties']
const NATIVE_REQUIRED=['overview','rooms','rules','payments']
const NATIVE_LABELS:Record<string,string>={overview:'About property',offers:'Offers',amenities:'Amenities',location:'Location',ambassadors:'Ambassadors',rooms:'Rooms',rules:'House rules',payments:'Payments & fees',faqs:'FAQs',reviews:'Reviews','similar-properties':'Similar properties'}
function NativeOrder({order,change,disabled=false}:{order:string[];change:(v:string[])=>void;disabled?:boolean}){
 const current=order.length?order:NATIVE_ORDER;const [drag,setDrag]=useState('')
 const move=(from:string,to:string)=>{if(disabled||from===to)return;const copy=current.filter(x=>x!==from);const at=current.indexOf(to);if(at<0)return;copy.splice(at,0,from);change(copy)}
 return <div className="ae-native-order"><h3>Property Page sections</h3>{current.map((key,i)=><div key={key} className="ae-defaults-row" draggable={!disabled} onDragStart={()=>setDrag(key)} onDragOver={e=>{if(!disabled)e.preventDefault()}} onDrop={e=>{e.preventDefault();if(drag)move(drag,key);setDrag('')}}><GripVertical size={16}/><span className="category-section-number">{String(i+1).padStart(2,'0')}</span><strong>{NATIVE_LABELS[key]}</strong><button type="button" className="outline tiny" disabled={disabled||i===0} aria-label={'Move '+NATIVE_LABELS[key]+' up'} onClick={()=>move(key,current[i-1])}><ArrowUp size={14}/></button><button type="button" className="outline tiny" disabled={disabled||i===current.length-1} aria-label={'Move '+NATIVE_LABELS[key]+' down'} onClick={()=>move(key,current[i+1])}><ArrowDown size={14}/></button><button type="button" className="outline tiny" disabled={disabled||NATIVE_REQUIRED.includes(key)} aria-label={'Remove '+NATIVE_LABELS[key]} onClick={()=>change(current.filter(x=>x!==key))}><Trash2 size={14}/></button></div>)}{NATIVE_ORDER.filter(k=>!current.includes(k)).map(k=><button type="button" className="outline tiny" key={k} disabled={disabled} onClick={()=>change([...current,k])}>+ {NATIVE_LABELS[k]}</button>)}<button type="button" className="outline tiny" disabled={disabled} onClick={()=>change([...NATIVE_ORDER])}>Reset order</button></div>
}
function ListingTemplateWorkspace({admin,preview}:{admin:boolean;preview:()=>void}){
 const [data,setData]=useState<CmsDefaultsData|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('')
 const [drag,setDrag]=useState(''),[dropSection,setDropSection]=useState<{id:string;after:boolean}|null>(null),[expanded,setExpanded]=useState<string[]>([]),[restoreSection,setRestoreSection]=useState('')
 useEffect(()=>{api<CmsDefaultsData>('/api/admin/cms/defaults').then(setData).catch(e=>setError(e.message))},[])
 const save=async()=>{if(!data||!admin||busy)return;setBusy(true);setError('');setNotice('');try{const saved=await api<CmsDefaultsData>('/api/admin/cms/defaults',{method:'PATCH',body:JSON.stringify({version:data.version,section_order:data.section_order,static_sections:data.static_sections,shared_copy:Object.fromEntries(Object.entries(data.shared_copy).filter(([,v])=>v.trim()))})});setData({...data,...saved});setNotice('Changes saved.')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 const order=data?.section_order?.length?data.section_order:NATIVE_ORDER
 const rows=[{id:'gallery',name:'Gallery',fixed:true},{id:'top',name:'Property identity',fixed:true},...order.map(id=>({id,name:NATIVE_LABELS[id],fixed:false})),{id:'enquiry',name:'Enquiry rail',fixed:true}]
 const move=(from:string,to:string,after=false)=>{if(!data||!admin||busy||!order.includes(from)||!order.includes(to)||from===to)return;const next=order.filter(x=>x!==from);next.splice(next.indexOf(to)+(after?1:0),0,from);setData({...data,section_order:next})}
 const staticKey=(id:string)=>id==='overview'?'overview':id
 const linkedFields:Record<string,[string,string][]>={gallery:[['Gallery images','Property gallery'],['Image categories and alt text','Property gallery']],top:[['Property name','Property identity'],['Address, city, postcode and country','Property identity'],['Rating and review source','Verified reviews']],overview:[['Description and highlights','About property']],offers:[['Offer titles and terms','Offers']],amenities:[['Facilities and bills included','Amenities']],location:[['Property address','Property identity'],['Map and direction URLs','Generated from property address'],['Nearby landmarks','Location & landmarks']],ambassadors:[['Ambassador content','Ambassador programme']],rooms:[['Room types, rates and tenancies','Room inventory']],rules:[['House rules','House rules']],payments:[['Payment policies','Payments & fees']],faqs:[['Questions and answers','FAQs']],reviews:[['Verified review content','Student reviews']], 'similar-properties':[['Nearby listings','Published properties in the same city'],['Similar prices','Comparable published room rates']],enquiry:[['Property name','Property identity'],['Starting price','Available room inventory'],['Nearby landmarks','Location & landmarks']]}

 return <section className="we-template-editor ae-listing-template">
 <div className="we-template-toolbar"><label>Template<select aria-label="Approved listing template"><option>Property Page</option></select></label><div className="we-template-toolbar-actions"><button type="button" className="outline" onClick={preview}><Eye size={16}/> Preview</button><button type="button" className="primary" disabled={!data||!admin||busy} onClick={()=>void save()}><Check size={16}/> {busy?'Saving…':'Save changes'}</button></div></div>
 <div className="we-template-sections-heading"><h2>Sections <small>({rows.length})</small></h2><span className="approve"><Check size={16}/> Approved</span></div>
 {error&&<p className="error" role="alert">{error}</p>}{notice&&<p className="notice" role="status">{notice}</p>}
 {!data?<p>Loading sections…</p>:<div className="we-template-sections">{rows.map((row,i)=>{const key=staticKey(row.id),locked=data.static_sections.includes(key),canLock=data.sections.some(s=>s.id===key),opened=expanded.includes(row.id);return <article className={'category-section-card '+(opened?'is-open':'')+(locked?' is-static':'')+(drag===row.id?' we-section-dragging':'')+(dropSection?.id===row.id&&drag!==row.id?(dropSection.after?' we-section-drop-after':' we-section-drop-before'):'')} key={row.id} onDragOver={e=>{if(!drag||row.fixed||busy)return;e.preventDefault();e.dataTransfer.dropEffect='move';const bounds=e.currentTarget.getBoundingClientRect();setDropSection({id:row.id,after:e.clientY>bounds.top+bounds.height/2})}} onDrop={e=>{if(!drag||row.fixed||busy)return;e.preventDefault();const bounds=e.currentTarget.getBoundingClientRect();move(drag,row.id,e.clientY>bounds.top+bounds.height/2);setDrag('');setDropSection(null)}}><div className="category-section-card-header we-template-section-row"><button className="we-template-drag" type="button" draggable={admin&&!busy&&!row.fixed} disabled={!admin||busy||row.fixed} aria-label={'Reorder section '+(i+1)+': '+row.name} title="Drag to reorder · use Up/Down keys" onDragStart={e=>{e.dataTransfer.effectAllowed='move';setDrag(row.id);e.dataTransfer.setData('text/plain',row.id)}} onDragEnd={()=>{setDrag('');setDropSection(null)}} onKeyDown={e=>{if(row.fixed)return;const i=order.indexOf(row.id);if(e.key==='ArrowUp'&&i>0){e.preventDefault();move(row.id,order[i-1])}if(e.key==='ArrowDown'&&i<order.length-1){e.preventDefault();move(row.id,order[i+1],true)}}}><GripVertical size={18}/></button><span className="category-section-number">{String(i+1).padStart(2,'0')}</span><button type="button" className="we-template-section-name" aria-expanded={opened} onClick={()=>setExpanded(prev=>opened?prev.filter(x=>x!==row.id):[...prev,row.id])}>{row.name}<ChevronRight size={16}/></button><button className={'ae-default-toggle we-template-toggle '+(locked?'selected':'')} role="switch" aria-checked={locked} aria-label={'Default static '+row.name} type="button" disabled={!admin||busy||!canLock} onClick={()=>setData({...data,static_sections:locked?data.static_sections.filter(x=>x!==key):[...data.static_sections,key]})} ><span className="we-toggle-label">{locked?'Static':'Editable'}</span><span className="we-toggle-track"/></button><button className="we-template-delete" type="button" aria-label={'Remove '+row.name} disabled={!admin||busy||row.fixed||NATIVE_REQUIRED.includes(row.id)} onClick={()=>{if(window.confirm('Remove '+row.name+' from the listing template?'))setData({...data,section_order:order.filter(x=>x!==row.id)})}}><Trash2 size={16}/></button></div>{opened&&<div className="ae-template-section-fields"><div className="ae-linked-fields-table"><div className="ae-linked-fields-head"><span>Detected field</span><span>Source / default content</span><span>Behavior</span></div>{(linkedFields[row.id]||[]).map(([label,source])=><div className="ae-linked-fields-row" key={label}><strong>{label}</strong><span>{source}</span><span>Linked</span></div>)}{data.shared_fields.filter(f=>f.section===key).map(f=><div className="ae-linked-fields-row" key={f.key}><label htmlFor={'default-'+f.key}>{f.label}</label><input id={'default-'+f.key} value={data.shared_copy[f.key]||''} placeholder="Use approved design default" disabled={!admin||busy} onChange={e=>setData({...data,shared_copy:{...data.shared_copy,[f.key]:e.target.value}})}/><span>{locked?'Static':'Editable'}</span></div>)}</div>{row.fixed&&<small>Fixed placement in the approved Property Page layout.</small>}</div>}</article>})}
 </div>}{data&&<div className="we-template-import"><h2>Import section</h2><div className="we-template-import-controls"><label>From template<select aria-label="Source template"><option>Property Page</option></select></label><label>Section<select aria-label="Section to import" value={restoreSection} onChange={e=>setRestoreSection(e.target.value)}><option value="">Select section</option>{NATIVE_ORDER.filter(id=>!order.includes(id)).map(id=><option key={id} value={id}>{NATIVE_LABELS[id]}</option>)}</select></label><button className="outline" type="button" disabled={!admin||busy||!restoreSection||order.includes(restoreSection)} onClick={()=>{setData({...data,section_order:[...order,restoreSection]});setRestoreSection('')}}>Import</button></div></div>}
 </section>
}
function CmsDefaultsPanel({admin,mode}:{admin:boolean;mode:'copy'|'sections'}){
 const [data,setData]=useState<CmsDefaultsData|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('')
 const load=()=>{setError('');setNotice('');api<CmsDefaultsData>('/api/admin/cms/defaults').then(setData).catch(e=>setError(e.message))}
 useEffect(load,[])
 const save=async()=>{if(!data||!admin)return;setBusy(true);setError('');setNotice('');try{setData(await api<CmsDefaultsData>('/api/admin/cms/defaults',{method:'PATCH',body:JSON.stringify({version:data.version,section_order:data.section_order,static_sections:data.static_sections,shared_copy:Object.fromEntries(Object.entries(data.shared_copy).filter(([,v])=>v.trim()))})}));setNotice('Shared defaults saved. Linked drafts updated; publish changes to update the website.')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <section className="ae-admin-panel ae-defaults-panel"><div className="ae-defaults-heading"><div><h2>{mode==='sections'?'Sections':'Shared content'}</h2></div><button className="outline tiny" type="button" onClick={load} disabled={busy}>Reload</button></div>{error&&<p className="error" role="alert">{error}</p>}{notice&&<p className="notice" role="status">{notice}</p>}{!data?<p>Loading defaults…</p>:<>{mode==='sections'&&<NativeOrder order={data.section_order} disabled={!admin||busy} change={section_order=>setData(prev=>prev?{...prev,section_order}:prev)}/>}<div className="ae-defaults-list">{mode==='sections'?data.sections.map((s,i)=><div className="ae-defaults-row" key={s.id}><span className="category-section-number">{String(i+1).padStart(2,'0')}</span><strong>{s.title}</strong><button type="button" role="switch" aria-checked={data.static_sections.includes(s.id)} aria-label={'Default static '+s.title} disabled={!admin||busy} className={'ae-default-toggle '+(data.static_sections.includes(s.id)?'selected':'')} onClick={()=>setData(prev=>prev?{...prev,static_sections:prev.static_sections.includes(s.id)?prev.static_sections.filter(x=>x!==s.id):[...prev.static_sections,s.id]}:prev)}>{data.static_sections.includes(s.id)?'Static':'Editable'}<span/></button></div>):data.shared_fields.map(f=><label className="ae-shared-row" key={f.key}><span><strong>{f.label}</strong><small>{data.sections.find(s=>s.id===f.section)?.title||f.section}</small></span><input maxLength={120} value={data.shared_copy[f.key]||''} disabled={!admin||busy} placeholder="Use template default" onChange={e=>setData(prev=>prev?{...prev,shared_copy:{...prev.shared_copy,[f.key]:e.target.value}}:prev)}/></label>)}</div>{admin&&<button type="button" className="primary" onClick={save} disabled={busy}>Save changes</button>}</>}</section>
}

type SeoMeta={title:string;description:string;canonical:string;robots:string;issues:string[]}
type SeoRow={id:number;kind:'property'|'editorial';name:string;path:string;state:string;pending_changes:boolean;draft:SeoMeta;live:SeoMeta|null;in_sitemap:boolean}
type SeoRule={id:number;source:string;destination:string;status_code:301|302;active:boolean;version:number;source_live:boolean;destination_live:boolean}
function SeoManagementPanel({admin,openPage}:{admin:boolean;openPage:(kind:'property'|'editorial',id:number)=>void}){
 const [tab,setTab]=useState<'Pages'|'Redirects'>('Pages'),[state,setState]=useState<{pages:SeoRow[];sitemap_url:string;robots_url:string;indexable_count:number;city_count:number}|null>(null),[rules,setRules]=useState<SeoRule[]>([]),[query,setQuery]=useState(''),[filter,setFilter]=useState('all'),[view,setView]=useState<'draft'|'live'>('draft'),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('')
 const blank={id:0,source:'',destination:'',status_code:301 as 301|302,active:true,version:0}
 const [form,setForm]=useState(blank)
 const load=async()=>{try{setError('');const [s,r]=await Promise.all([api<NonNullable<typeof state>>('/api/admin/seo/status'),api<SeoRule[]>('/api/admin/seo/redirects')]);setState(s);setRules(r)}catch(e){setError((e as Error).message)}}
 useEffect(()=>{void load()},[])
 const save=async(e:React.FormEvent)=>{e.preventDefault();setBusy(true);setError('');try{await api('/api/admin/seo/redirects'+(form.id?'/'+form.id:''),{method:form.id?'PATCH':'POST',body:JSON.stringify({source:form.source.trim(),destination:form.destination.trim(),status_code:form.status_code,active:form.active,...(form.id?{version:form.version}:{})})});setForm(blank);setNotice('Redirect saved');await load()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 const rows=(state?.pages||[]).filter(p=>(p.name+' '+p.path).toLowerCase().includes(query.toLowerCase())&&(filter==='all'||filter==='issues'&&!!p[view]?.issues.length||filter==='pending'&&p.pending_changes||filter==='indexed'&&p.in_sitemap))
 return <section className="ae-admin-panel ae-seo-panel"><div className="ae-defaults-heading"><div><h2>SEO management</h2><p>Review draft metadata, published metadata and public URL redirects.</p></div><button className="outline tiny" onClick={()=>void load()}>Reload</button></div><div className="ae-seo-tabs">{(['Pages','Redirects'] as const).map(t=><button key={t} className={'outline tiny '+(tab===t?'selected':'')} aria-pressed={tab===t} onClick={()=>setTab(t)}>{t}</button>)}</div>{error&&<p className="error" role="alert">{error}</p>}{notice&&<p className="notice" role="status">{notice}</p>}
 {tab==='Pages'?<><div className="ae-seo-summary"><strong>{state?.indexable_count??'—'} sitemap URLs</strong><span>{state?.city_count??'—'} indexable city pages</span><a href="/sitemap.xml" target="_blank" rel="noopener noreferrer">Sitemap ↗</a><a href="/robots.txt" target="_blank" rel="noopener noreferrer">Robots.txt ↗</a></div><div className="ae-seo-filters"><input type="search" placeholder="Search pages" aria-label="Search SEO pages" value={query} onChange={e=>setQuery(e.target.value)}/><select aria-label="SEO status filter" value={filter} onChange={e=>setFilter(e.target.value)}><option value="all">All pages</option><option value="issues">Metadata issues</option><option value="pending">Unpublished changes</option><option value="indexed">In sitemap</option></select><select aria-label="Metadata version" value={view} onChange={e=>setView(e.target.value as 'draft'|'live')}><option value="draft">Draft metadata</option><option value="live">Published metadata</option></select></div><div className="ae-seo-rows">{rows.map(p=>{const m=p[view];return <article key={p.kind+'-'+p.id}><div><strong>{p.name}</strong><small>{p.path} · {p.state}{p.pending_changes?' · Pending changes':''}</small><small>{p.in_sitemap?'In sitemap':'Not in sitemap'}</small></div><div><strong>{m?.title||'No SEO title'}</strong><small>{m?.description||'No meta description'}</small><small>{m?.canonical}</small><small>{m?.robots}</small></div><div>{m?m.issues.length?m.issues.map(i=><small key={i}>{i}</small>):<small>Metadata complete</small>:<small>No published version</small>}{p.state!=='archived'&&(admin||p.state!=='published')&&<button className="outline tiny" onClick={()=>openPage(p.kind,p.id)}>Edit page</button>}</div></article>})}{!rows.length&&<p>No matching pages.</p>}</div></>:<>{admin&&<form className="ae-redirect-form" onSubmit={save}><label>Old URL<input required placeholder="/property/old-slug" value={form.source} onChange={e=>setForm({...form,source:e.target.value})}/></label><label>New URL<input required placeholder="/property/new-slug" value={form.destination} onChange={e=>setForm({...form,destination:e.target.value})}/></label><label>Redirect type<select value={form.status_code} onChange={e=>setForm({...form,status_code:Number(e.target.value) as 301|302})}><option value={301}>301 Permanent</option><option value={302}>302 Temporary</option></select></label><label><input type="checkbox" checked={form.active} onChange={e=>setForm({...form,active:e.target.checked})}/> Active</label><button className="primary" disabled={busy}>{form.id?'Save redirect':'Add redirect'}</button>{!!form.id&&<button type="button" className="outline" onClick={()=>setForm(blank)}>Cancel</button>}</form>}<div className="ae-seo-rows">{rules.map(r=><article key={r.id}><div><strong>{r.source}</strong><small>→ {r.destination}</small></div><div><strong>{r.status_code} · {r.active?'Active':'Disabled'}</strong><small>{r.source_live?'Source is live; redirect bypassed':!r.destination_live?'Destination unavailable; redirect bypassed':'Destination published'}</small></div>{admin&&<div><button className="outline tiny" onClick={()=>setForm(r)}>Edit</button><button className="outline tiny" onClick={async()=>{if(!window.confirm('Delete this redirect?'))return;try{await api('/api/admin/seo/redirects/'+r.id,{method:'DELETE'});await load()}catch(e){setError((e as Error).message)}}}>Delete</button></div>}</article>)}{!rules.length&&<p>No redirects configured.</p>}</div></>}
 </section>
}

function SharedUsagePanel({admin}:{admin:boolean}){
 const [records,setRecords]=useState<{id:number;name:string;edit_version:number;published:boolean;keys:string[]}[]>([])
 const [config,setConfig]=useState<CmsDefaultsData|null>(null),[selected,setSelected]=useState(0),[keys,setKeys]=useState<string[]>([]),[error,setError]=useState(''),[notice,setNotice]=useState(''),[busy,setBusy]=useState(false)
 const load=async()=>{try{setError('');const [rows,d]=await Promise.all([api<typeof records>('/api/admin/cms/shared-usage'),api<CmsDefaultsData>('/api/admin/cms/defaults')]);setRecords(rows);setConfig(d);setKeys(rows.find(p=>p.id===selected)?.keys||[])}catch(e){setError((e as Error).message)}}
 useEffect(()=>{void load()},[])
 const save=async()=>{const p=records.find(x=>x.id===selected);if(!p||!config)return;setBusy(true);setError('');try{const updated=await api<typeof p>('/api/admin/cms/shared-usage/'+p.id,{method:'PATCH',body:JSON.stringify({edit_version:p.edit_version,defaults_version:config.version,keys})});setRecords(prev=>prev.map(x=>x.id===updated.id?updated:x));setNotice('Links saved. Publish the property to update public content.')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <section className="ae-admin-panel ae-defaults-panel"><div className="ae-defaults-heading"><div><h2>Linked properties</h2><p>Link configured shared labels to selected properties. Unlinking keeps the last saved value.</p></div><button className="outline tiny" onClick={()=>void load()}>Reload</button></div>{error&&<p className="error" role="alert">{error}</p>}{notice&&<p className="notice" role="status">{notice}</p>}<label>Property<select value={selected} onChange={e=>{const id=Number(e.target.value);setSelected(id);setKeys(records.find(p=>p.id===id)?.keys||[])}}><option value={0}>Select property</option>{records.map(p=><option value={p.id} key={p.id}>{p.name} · {p.keys.length} linked</option>)}</select></label>{selected>0&&config&&<><div className="ae-shared-link-list">{config.shared_fields.filter(f=>config.shared_copy[f.key]).map(f=><label key={f.key}><input type="checkbox" disabled={!admin||busy} checked={keys.includes(f.key)} onChange={e=>setKeys(prev=>e.target.checked?[...prev,f.key]:prev.filter(k=>k!==f.key))}/><span><strong>{f.label}</strong><small>{config.shared_copy[f.key]} · {records.filter(p=>p.keys.includes(f.key)).length} linked</small></span></label>)}</div>{admin&&<button className="primary" disabled={busy} onClick={save}>Save links</button>}</>}</section>
}

function EditorialEditor({page,templates,close,onSaved}:{page:Editorial;templates:AccomTemplate[];close:()=>void;onSaved:()=>void}){
 const [form,setForm]=useState(page),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const template=templates.find(t=>t.id===page.template_id)
 const update=(key:string,value:string)=>setForm(f=>({...f,values:{...f.values,[key]:value}}))
 const save=async(e:React.FormEvent)=>{e.preventDefault();setBusy(true);setError('');try{await api('/api/admin/pages/'+page.id,{method:'PATCH',body:JSON.stringify(form)});onSaved()}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <div className="drawer-shade"><div className="drawer"><div className="drawer-header"><div><span className="eyebrow">EDITORIAL PAGE</span><h2>{page.title}</h2></div><button onClick={close} aria-label="Close editor"><X/></button></div><form onSubmit={save} className="drawer-form"><label>Title<input value={form.title} onChange={e=>setForm(f=>({...f,title:e.target.value}))}/></label>{template?.sections.map(section=><details open key={section.id} className="category-map-section"><summary>{section.name}</summary>{template.fields.filter(f=>f.section_id===section.id&&f.mode==='page').map(f=><label key={f.key}>{f.label}<textarea rows={f.kind==='text'?2:1} value={form.values[f.key]??f.default} onChange={e=>update(f.key,e.target.value)}/></label>)}</details>)}<label>SEO title<input value={form.seo_title} onChange={e=>setForm(f=>({...f,seo_title:e.target.value}))}/></label><label>Meta description<textarea rows={2} value={form.meta_description} onChange={e=>setForm(f=>({...f,meta_description:e.target.value}))}/></label><label className="checkline"><input type="checkbox" checked={form.noindex} onChange={e=>setForm(f=>({...f,noindex:e.target.checked}))}/> Noindex</label>{error&&<p className="error">{error}</p>}<div className="drawer-footer"><button type="button" className="outline" onClick={close}>Cancel</button><button className="primary" disabled={busy}>Save draft</button></div></form></div></div>
}

const MASTER_PREVIEW_SELECTOR:Record<string,string> = {
 top:'#property-identity', gallery:'#weGal', overview:'#overview', about:'#about', tours:'#tours',
 amenities:'#amenities', rooms:'#rooms', rules:'#rules', payments:'#payments', ambassadors:'#ambassadors',
 floorplan:'#floorplan', neighbourhood:'#neighbourhood', faqs:'#faqs',
 location:'#location', reviews:'#reviews', enquiry:'.booking-card', offers:'#offers', 'similar-properties':'#similar-properties',
}

type FactValue=string|number|null
type FactMap=Record<string,FactValue>
const readFacts=(raw?:string):FactMap=>{try{const v=JSON.parse(raw||'{}');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch{return {}}}
type FactField={key:string;label:string;options?:string[];number?:boolean;time?:boolean;max?:number;min?:number;step?:number;toggle?:boolean}
const propertyFields:FactField[]=[{key:'year',label:'Built in',number:true,min:1600,max:2100},{key:'highest_floor',label:'Highest floor',number:true,max:300},{key:'total_rooms',label:'Total rooms',number:true,max:100000},{key:'entrances',label:'Entrances'},{key:'non_students',label:'Non-students allowed',options:['Yes','No']},{key:'pets',label:'Pets',toggle:true}]
const securityFields:FactField[]=[{key:'check_in',label:'Check-in time',time:true},{key:'check_out',label:'Check-out time',time:true},{key:'cctv',label:'CCTV'},{key:'staff',label:'Guard / staff'}]
const paymentFields:FactField[]=[{key:'key_charge',label:'Replacement access key charge'},{key:'lockout_charge',label:'Locked-out charge'},{key:'laundry_charge',label:'Laundry charge'},{key:'insurance',label:'Insurance',options:['Included','Not included','Optional']},{key:'bills',label:'Bills',options:['All included','Some included','Not included']},{key:'deposit',label:'Booking deposit'},{key:'instalments',label:'Pay in instalments'},{key:'payment_methods',label:'Mode of payment'},{key:'additional_fees',label:'Additional fees'}]
function FactFields({fields,value,onChange}:{fields:FactField[];value:FactMap;onChange:(key:string,value:FactValue)=>void}){return <div className="form-grid ae-fact-fields">{fields.map(f=><label key={f.key}>{f.label}{f.toggle?<div className="ae-inline-visibility"><span>{value[f.key]==='Yes'?'Allowed':value[f.key]==='No'?'Not allowed':'Not set'}</span><button type="button" role="switch" aria-label={f.label} aria-checked={value[f.key]==='Yes'} className={'ae-gallery-toggle'+(value[f.key]==='Yes'?' on':'')} onClick={()=>onChange(f.key,value[f.key]==='Yes'?'No':'Yes')}><span/></button><button type="button" className="outline tiny" onClick={()=>onChange(f.key,'')}>Clear</button></div>:f.options?<select value={String(value[f.key]??'')} onChange={e=>onChange(f.key,e.target.value)}><option value="">Select</option>{f.options.map(o=><option key={o}>{o}</option>)}</select>:f.time?<><input type="time" aria-label={f.label} step={60} value={typeof value[f.key]==='string'&&/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(String(value[f.key]))?String(value[f.key]):''} onChange={e=>onChange(f.key,e.target.value)}/>{value[f.key]&&!/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(String(value[f.key]))&&<small>Previously saved: {String(value[f.key])}. Choose a time or <button type="button" className="outline tiny" onClick={()=>onChange(f.key,'')}>Clear</button>.</small>}</>:<input type={f.number?'number':'text'} min={f.number?(f.min??0):undefined} max={f.max} step={f.step??1} maxLength={120} value={value[f.key]??''} onChange={e=>onChange(f.key,f.number?(e.target.value===''?null:Number(e.target.value)):e.target.value)}/>}</label>)}</div>}
const roomProfile=(p:Property,id?:number):FactMap=>{try{return JSON.parse(p.content_overrides?.['rooms.facts']||'{}')[String(id)]||{}}catch{return {}}}
const roomProfileFields:FactField[]=[{key:'floor',label:'Floor'},{key:'bed',label:'Bed type',options:['Single','Small double','Double','King','Twin','Bunk']},{key:'desk',label:'Study desk',options:['Yes','No']},{key:'dual_occupancy',label:'Dual occupancy',options:['Yes','No']},{key:'deposit',label:'Deposit (£)',number:true,step:.01,max:100000},{key:'cashback',label:'Room cashback (£)',number:true,step:.01,max:100000}]
function NearbyUniversities({value,landmarks,onChange}:{value:string;landmarks:Landmark[];onChange:(value:string)=>void}){
 const split=(s:string)=>s.split(';').map(n=>n.trim()).filter(Boolean)
 const join=(rows:string[])=>rows.map(n=>n.trim()).filter(Boolean).join('; ')
 const [rows,setRows]=useState<string[]>(()=>{const names=split(value);return names.length?names:['']})
 useEffect(()=>{if(join(rows)!==value){const names=split(value);setRows(names.length?names:[''])}},[value])
 const update=(next:string[])=>{const cleaned=join(next);if(cleaned.length>180)return;setRows(next.length?next:['']);onChange(cleaned)}
 const options=[...new Set(landmarks.filter(l=>/universit|education|college/i.test(l.category||'')).map(l=>l.name.trim()).filter(Boolean))]
 return <div className="ae-nearby-universities" role="group" aria-label="Nearby universities">
  <div className="ae-university-heading"><strong>Nearby universities</strong><button type="button" className="outline ae-add-plus" aria-label="Add nearby university" title="Add nearby university" disabled={rows.some(n=>!n.trim())||join(rows).length>=177} onClick={()=>setRows([...rows,''])}><Plus size={18}/></button></div>
  <datalist id="ae-nearby-university-options">{options.map(name=><option key={name} value={name}/>)}</datalist>
  {rows.map((name,i)=><div className="ae-university-row" key={i}><input aria-label={'Nearby university '+(i+1)} list="ae-nearby-university-options" placeholder="University name" value={name} maxLength={Math.max(name.length,180-join(rows.filter((_,j)=>j!==i)).length-(rows.some((n,j)=>j!==i&&n.trim())?2:0))} onChange={e=>update(rows.map((n,j)=>j===i?e.target.value.replaceAll(';',''):n))}/>{rows.length>1&&<button type="button" className="outline" aria-label={'Remove nearby university '+(i+1)} onClick={()=>update(rows.filter((_,j)=>j!==i))}><Trash2 size={16}/></button>}</div>)}
 </div>
}

function savedAmenityRows(raw?:string):AmenityRecord[]{try{const rows=JSON.parse(raw||'[]');return Array.isArray(rows)?rows.filter((r):r is AmenityRecord=>r&&typeof r.name==='string'&&typeof r.group==='string'&&['special','bills','common'].includes(r.category)&&typeof r.icon==='string'&&typeof r.popup_only==='boolean'):[]}catch{return []}}
const amenityKey=(name:string)=>name.trim().toLowerCase()
const PROPERTY_CURRENCIES:Record<string,string>={GBP:'£',EUR:'€',USD:'$',INR:'₹',AUD:'A$',CAD:'C$',NZD:'NZ$',AED:'AED',SGD:'S$'}
const currencySymbol=(code:FactValue|undefined)=>PROPERTY_CURRENCIES[String(code||'GBP')]||String(code||'GBP')
const BILL_KEYS:Record<string,string>={'wi-fi':'bill_wifi','electricity':'bill_electricity','heating':'bill_heating','water':'bill_water','contents insurance':'bill_insurance'}
const CANCELLATION_POLICIES=['Cooling-off period','No Visa No Pay','Delayed arrivals & travel restrictions','Deferring studies','University course cancellation/modification','Early termination by students','Replacement tenant','No Place No Pay','Other cancellation policies']
const HOUSE_RULES=['Room allocation','Check-in guide','Renewal policy','Early check-in policy','Smoking','Guest policy','Minimum age','Student eligibility']
const policyKey=(s:string)=>s.toLowerCase().replace(/[^a-z0-9]/g,'')
function PresetPolicies({title,labels,items,onChange}:{title:string;labels:string[];items:Pair[];onChange:(items:Pair[])=>void}){
 const update=(label:string,answer:string)=>{const index=items.findIndex(p=>policyKey(p.question)===policyKey(label));const next=[...items];if(index>=0){if(answer.trim())next[index]={...next[index],answer};else next.splice(index,1)}else if(answer.trim())next.push({question:label,answer,popup:''});onChange(next)}
 return <section className="accom-fields-group" aria-label={title}><h3>{title}</h3>{labels.map(label=><label key={label}>{label}<textarea rows={2} maxLength={3500} value={items.find(p=>policyKey(p.question)===policyKey(label))?.answer||''} onChange={e=>update(label,e.target.value)}/></label>)}</section>
}
function AmenityTextList({title,value,onChange}:{title:string;value:FactValue|undefined;onChange:(value:string)=>void}){
 let rows:string[]=[];if(typeof value==='string'&&value){try{const parsed=JSON.parse(value);if(Array.isArray(parsed))rows=parsed.filter(v=>typeof v==='string')}catch{rows=value.split('\n')}}
 return <RepeatableField<string> title={title} items={rows} create={()=>''} onChange={v=>onChange(JSON.stringify(v))} describe={(v,i)=>v||('Game '+(i+1))} render={(v,change)=><label>Game name<input maxLength={120} value={v} onChange={e=>change(e.target.value.replace(/[\r\n]/g,''))}/></label>}/>
}
function AmenityCatalogue({selected,reference,remembered,onChange,facts,onFactChange}:{selected:AmenityRecord[];reference:AmenityRecord[];remembered:AmenityRecord[];onChange:(rows:AmenityRecord[],meta:AmenityRecord[])=>void;facts:FactMap;onFactChange:(key:string,value:FactValue)=>void}){
 const [search,setSearch]=useState(''),[adding,setAdding]=useState(''),[name,setName]=useState(''),[group,setGroup]=useState(''),[error,setError]=useState('')
 const catalogue=new Map<string,AmenityRecord>(),active=new Map(selected.map(r=>[amenityKey(r.name),r]))
 for(const r of [...reference,...remembered,...selected])catalogue.set(amenityKey(r.name),r)
 for(const [category,groups] of Object.entries(AMENITY_CATALOG))for(const [subcategory,names] of Object.entries(groups))for(const label of names){if(!catalogue.has(amenityKey(label)))catalogue.set(amenityKey(label),{...amenityDefaults(label),category,group:subcategory})}
 for(const [label,group] of [['Gym','Fitness & recreation'],['Courtyard','Outdoor spaces'],['Study area','Study & internet']]){const key=amenityKey(label),entry=catalogue.get(key);if(entry&&!active.has(key))catalogue.set(key,{...entry,category:'common',group})}
 const save=(rows:AmenityRecord[],newRows:AmenityRecord[])=>{const meta=new Map([...remembered,...newRows,...rows].map(r=>[amenityKey(r.name),r]));if(meta.size>80){setError('Maximum 80 saved amenities. Remove unused custom amenities to add more.');return false}setError('');onChange(rows,[...meta.values()]);return true}
 const toggle=(r:AmenityRecord)=>{const key=amenityKey(r.name);if(active.has(key)){save(selected.filter(x=>amenityKey(x.name)!==key),[r]);return}const existing=[...remembered,...reference].find(x=>amenityKey(x.name)===key);const row=existing||{...r,popup_only:selected.filter(x=>x.category===r.category&&!x.popup_only).length>=4};save([...selected,row],[row])}
 const add=(category:string)=>{const label=name.trim();if(!label||catalogue.has(amenityKey(label))){setError('Use a unique name or enable the existing amenity.');return}const r={...amenityDefaults(label),category,group,popup_only:selected.filter(x=>x.category===category&&!x.popup_only).length>=4};if(save([...selected,r],[r]))setAdding('')}
 const preset=(r:AmenityRecord)=>reference.some(x=>amenityKey(x.name)===amenityKey(r.name))||Object.values(AMENITY_CATALOG).some(g=>Object.values(g).flat().some(n=>amenityKey(n)===amenityKey(r.name)))
 return <div className="accom-fields-group ae-compact-entries"><label>Search amenities<input type="search" placeholder="Search amenities…" value={search} onChange={e=>setSearch(e.target.value)}/></label>{error&&<p className="error" role="alert">{error}</p>}
 {(['special','bills','common'] as const).map(category=>{const title=category==='special'?'Special Amenities':category==='bills'?'Bills Included':'Common Amenities';const records=[...catalogue.values()].filter(r=>r.category===category);const groups=[...new Set([...records.map(r=>r.group),...Object.keys(AMENITY_CATALOG[category])])];return <section className="ae-amenity-editor" key={category} aria-label={title}>
 <div className="repeater-heading"><span><strong>{title}</strong> <small>({selected.filter(r=>r.category===category).length} selected)</small></span><button className="outline ae-add-plus" type="button" aria-label={'Add '+title.toLowerCase()+' amenity'} onClick={()=>{setAdding(adding===category?'':category);setName('');setGroup(groups[0]);setError('')}}><Plus size={18}/></button></div>
 {adding===category&&<div style={{display:'grid',gap:10,padding:'12px 0'}}><div className="form-grid"><label>Amenity name<input maxLength={350} value={name} onChange={e=>setName(e.target.value)}/></label><label>Subcategory<select value={group} onChange={e=>setGroup(e.target.value)}>{groups.map(g=><option key={g}>{g}</option>)}</select></label></div><div style={{display:'flex',gap:8,justifyContent:'flex-end'}}><button type="button" className="outline" onClick={()=>setAdding('')}>Cancel</button><button type="button" className="primary" disabled={!name.trim()} onClick={()=>add(category)}>Add amenity</button></div></div>}
 {groups.map(g=>{const items=records.filter(r=>r.group===g&&(r.name+' '+g+' '+title).toLowerCase().includes(search.trim().toLowerCase()));return items.length?<div key={g} style={{marginTop:16}}><strong style={{display:'block',marginBottom:8,fontSize:13}}>{g}</strong><div className="form-grid" style={{gap:'8px 20px'}}>{items.map(r=>{const key=amenityKey(r.name),row=active.get(key);return <div key={key} style={{padding:'7px 0',borderBottom:'1px solid #efebe8',minWidth:0}}><div style={{display:'flex',alignItems:'center',justifyContent:'space-between',gap:8}}><span style={{fontSize:14,overflowWrap:'anywhere'}}>{r.name}</span><div style={{display:'flex',alignItems:'center',gap:6}}>{!row&&!preset(r)&&<button type="button" className="outline tiny" aria-label={'Forget '+r.name} onClick={()=>{setError('');onChange(selected,remembered.filter(x=>amenityKey(x.name)!==key))}}><Trash2 size={14}/></button>}<button type="button" role="switch" aria-label={'Include '+r.name} aria-checked={!!row} className={'ae-gallery-toggle'+(row?' on':'')} onClick={()=>toggle(r)}><span/></button></div></div>{category==='bills'&&BILL_KEYS[key]&&<label style={{fontSize:12,marginTop:6}}>Value<input type="number" min={0} max={100000000} step="any" aria-label={r.name+' value'} disabled={!row} value={facts[BILL_KEYS[key]]??''} onChange={e=>onFactChange(BILL_KEYS[key],e.target.value===''?null:Number(e.target.value))}/></label>}{row&&<label style={{fontSize:12,marginTop:6}}>Placement<select aria-label={'Placement for '+r.name} value={row.popup_only?'drawer':'listing'} onChange={e=>{const next={...row,popup_only:e.target.value==='drawer'};save(selected.map(x=>amenityKey(x.name)===key?next:x),[next])}}><option value="listing">Main listing</option><option value="drawer">View more only</option></select></label>}</div>})}</div></div>:null})}
 {category==='special'&&<div className="accom-fields-group"><FactFields fields={[{key:'car_parking',label:'Car parking',options:['Not Available','Paid','Included']},{key:'other_special',label:'Other special amenity'}]} value={facts} onChange={onFactChange}/><AmenityTextList title="Outdoor games" value={facts.outdoor_games} onChange={v=>onFactChange('outdoor_games',v)}/></div>}
 {category==='common'&&<div className="accom-fields-group"><FactFields fields={[{key:'laundry_details',label:'Laundry'},{key:'other_common',label:'Other common amenity'}]} value={facts} onChange={onFactChange}/><AmenityTextList title="Indoor games" value={facts.indoor_games} onChange={v=>onFactChange('indoor_games',v)}/></div>}
 </section>})}</div>
}
type PropertyPill={name:string;detail:string;icon:string}
function readPillIcons(raw?:string):Record<string,string>{try{const items=JSON.parse(raw||'[]');return Array.isArray(items)?Object.fromEntries(items.filter(x=>x&&typeof x.name==='string'&&typeof x.icon==='string').map(x=>[x.name,x.icon])):{}}catch{return {}}}
function PropertyPills({items,onChange}:{items:PropertyPill[];onChange:(rows:PropertyPill[])=>void}){
 const [adding,setAdding]=useState(false),[label,setLabel]=useState(''),[icon,setIcon]=useState('')
 const move=(i:number,to:number)=>{if(to<0||to>=items.length)return;const next=[...items];[next[i],next[to]]=[next[to],next[i]];onChange(next)}
 return <section aria-label="Property highlight pills" style={{display:'grid',gap:10,marginTop:18}}><div className="repeater-heading"><span><strong>Property highlight pills</strong> <small>({items.length}/10)</small></span><button type="button" className="outline ae-add-plus" aria-label="Add highlight pill" disabled={items.length>=10} onClick={()=>{setAdding(!adding);setLabel('');setIcon('')}}><Plus size={18}/></button></div>
 {items.map((item,i)=><div key={i} style={{display:'grid',gap:7,padding:'8px 0',borderBottom:'1px solid #efebe8'}}><div style={{display:'flex',gap:8,alignItems:'center'}}><div style={{flex:1,minWidth:0}}><input aria-label={'Highlight pill '+(i+1)} maxLength={150} value={item.name} onChange={e=>onChange(items.map((r,j)=>j===i?{...r,name:e.target.value}:r))}/></div><button type="button" className="outline tiny" aria-label={'Move highlight '+(i+1)+' up'} disabled={!i} onClick={()=>move(i,i-1)}><ArrowUp size={15}/></button><button type="button" className="outline tiny" aria-label={'Move highlight '+(i+1)+' down'} disabled={i===items.length-1} onClick={()=>move(i,i+1)}><ArrowDown size={15}/></button><button type="button" className="outline tiny" aria-label={'Remove highlight '+(i+1)} onClick={()=>onChange(items.filter((_,j)=>j!==i))}><Trash2 size={15}/></button></div><IconPicker value={item.icon} onChange={v=>onChange(items.map((r,j)=>j===i?{...r,icon:v}:r))}/></div>)}
 {adding&&items.length<10&&<div style={{display:'grid',gap:8}}><label>Pill text<input maxLength={150} value={label} onChange={e=>setLabel(e.target.value)} placeholder="e.g. All bills included"/></label><IconPicker value={icon||undefined} fallback={highlightIcon(label)} onChange={setIcon}/><div style={{display:'flex',gap:8,justifyContent:'flex-end'}}><button type="button" className="outline" onClick={()=>setAdding(false)}>Cancel</button><button type="button" className="primary" disabled={!label.trim()||items.some(r=>amenityKey(r.name)===amenityKey(label))} onClick={()=>{onChange([...items,{name:label.trim(),detail:'',icon:icon||highlightIcon(label)}]);setAdding(false)}}>Add pill</button></div></div>}
 </section>
}

const STANDARD_OFFERS=[{key:'accom_cashback',label:'Accom by Emlen cashback',unit:'£'},{key:'property_cashback',label:'Property cashback',unit:'£'},{key:'group_discount',label:'Group discount',unit:'£'},{key:'internship_amount',label:'Student internship opportunities',unit:'£/month'}] as const
const standardKeys=STANDARD_OFFERS.map(o=>o.key)
type StandardOfferKey=typeof standardKeys[number]
function standardOrder(value:FactValue|undefined):StandardOfferKey[]{const keys=typeof value==='string'?value.split(','):[];return keys.length===4&&new Set(keys).size===4&&keys.every(k=>standardKeys.includes(k as StandardOfferKey))?keys as StandardOfferKey[]:[...standardKeys]}
function legacyStandardOffer(offer:Offer):{key:StandardOfferKey;amount:number}|null{
 const title=offer.title.trim()
 const key:StandardOfferKey|null=/^accomm? by emlen cashback(?:\s*\(|\s*£|$)/i.test(title)?'accom_cashback':/^property cashback(?:\s*\(|\s*£|$)/i.test(title)?'property_cashback':/^group discount(?:\s*\(|\s*£|$)/i.test(title)?'group_discount':/^(?:ae )?student internship(?:s| opportunities)?(?:\s*\(|\s*£|$)/i.test(title)?'internship_amount':null
 const m=(title+' '+offer.description).match(/£\s*([\d,]+(?:\.\d{1,2})?)/)
 if(!key||!m)return null
 const amount=Number(m[1].replaceAll(',',''));return Number.isFinite(amount)&&amount>=0&&amount<=100000?{key,amount}:null
}
function offerFacts(facts:FactMap,offers:Offer[]):FactMap{const next={...facts};if(!facts.offer_order)for(const offer of offers){const legacy=legacyStandardOffer(offer);if(legacy&&next[legacy.key]==null)next[legacy.key]=legacy.amount}return next}
function customOffers(facts:FactMap,offers:Offer[]):Offer[]{return facts.offer_order?offers:offers.filter(v=>!legacyStandardOffer(v))}
function StandardOfferRows({value,onChange}:{value:FactMap;onChange:(patch:FactMap)=>void}){
 const order=standardOrder(value.offer_order)
 return <section aria-label="Standard offers" style={{display:'grid',gap:12}}><div className="repeater-heading"><strong>Offers</strong></div>
 {order.map((key,i)=>{const option=STANDARD_OFFERS.find(o=>o.key===key)!;return <div key={i} style={{display:'grid',gridTemplateColumns:'auto minmax(0,2fr) minmax(0,1fr)',gap:12,alignItems:'end'}}><span style={{alignSelf:'center',fontWeight:600,color:'#777'}}>{String(i+1).padStart(2,'0')}</span><label>Offer type<select aria-label={'Offer type '+(i+1)} value={key} onChange={e=>{const next=[...order],chosen=e.target.value as StandardOfferKey,at=next.indexOf(chosen);if(at<0)return;[next[i],next[at]]=[next[at],next[i]];onChange({offer_order:next.join(',')})}}>{STANDARD_OFFERS.map(o=><option key={o.key} value={o.key}>{o.label}</option>)}</select></label><label>Amount ({currencySymbol(value.currency)}{key==='internship_amount'?'/month':''})<input aria-label={'Amount for '+option.label} type="number" min={0} max={100000} step=".01" value={value[key]??''} onChange={e=>onChange({[key]:e.target.value===''?null:Number(e.target.value),offer_order:order.join(',')})}/></label></div>})}
 </section>
}
function PropertyEditor({source,close,saved,editRoom,cities}:{cities:string[];source:Property|null;close:(next?:'Solution'|'Property'|'Category')=>void;saved:()=>void;editRoom:(room:Room|null,property:Property)=>void}){
 const originalTemplateName=source?.is_demo&&!source.published&&/^page\s+\d+$/i.test(source.name)&&source.gallery.some(p=>p.url.startsWith('/api/template-assets/listing2/'))?'iQ Kingston':source?.name||''
 const [form,setForm]=useState({...defaults,...(source||{}),name:originalTemplateName,gallery:singleHighlight(source?.gallery||[])})
 const roomRefreshVersion=useRef(source?.edit_version)
 useEffect(()=>{if(source&&roomRefreshVersion.current!==source.edit_version){roomRefreshVersion.current=source.edit_version;setForm({...defaults,...source,name:originalTemplateName,gallery:singleHighlight(source.gallery||[]),room_price_updates:[]})}},[source?.id,source?.edit_version])
 const [busy,setBusy]=useState(false),[error,setError]=useState('')
 const [activeSection,setActiveSection]=useState('top')
 const [galleryUploading,setGalleryUploading]=useState(false)
 const [toolsOpen,setToolsOpen]=useState(false)
 const [editorNavOpen,setEditorNavOpen]=useState(false)
 const [frameLoaded,setFrameLoaded]=useState('')
 const closeTools=()=>{setToolsOpen(false);setPopupChoice('');setFrameLoaded('')}
 useEffect(()=>{if(!toolsOpen)return;const handle=(e:KeyboardEvent)=>{if(e.key==='Escape'){setToolsOpen(false);setPopupChoice('');setFrameLoaded('')}};window.addEventListener('keydown',handle);return()=>window.removeEventListener('keydown',handle)},[toolsOpen])
 const [popupChoice,setPopupChoice]=useState('')
 const popupTarget=useRef<{index:number;roomId?:number}>({index:0})
 const [previewRenderedSignature,setPreviewRenderedSignature]=useState('')
 const [contentSections,setContentSections]=useState<MasterSection[]>([])
 const [referenceAmenities,setReferenceAmenities]=useState<AmenityRecord[]>([])
 const [contentError,setContentError]=useState('')
 const [previewHtml,setPreviewHtml]=useState('')
 const [previewLoading,setPreviewLoading]=useState(false)
 const [previewError,setPreviewError]=useState('')
 const [previewMode,setPreviewMode]=useState<'desktop'|'tablet'|'mobile'>('desktop')
 const formRef=useRef(form);formRef.current=form
 const commitForm=(next:typeof form)=>{if(JSON.stringify(formRef.current)===JSON.stringify(next))return;formRef.current=next;setForm(next)}
 const [sourceReference,setSourceReference]=useState(false)
 const [originalHtml,setOriginalHtml]=useState('')
 useEffect(()=>{let alive=true;apiText('/api/admin/cms/reference-layouts/property').then(html=>{if(alive)setOriginalHtml(html)}).catch(()=>{});return()=>{alive=false}},[])
 const [sourceSection,setSourceSection]=useState('top')
 const [previewScale,setPreviewScale]=useState(.4)
 const [previewHeight,setPreviewHeight]=useState(700)
 const previewContainerRef=useRef<HTMLDivElement|null>(null)
 const previewFrameRef=useRef<HTMLIFrameElement|null>(null)
 const original=JSON.stringify({...defaults,...(source||{})})
 const [saveNotice,setSaveNotice]=useState('')
 const dirty=JSON.stringify({...defaults,...(source||{}),...form})!==original
 const safeClose=()=>{if(!dirty||window.confirm('Discard your unsaved changes?'))close()}
 const leaveEditor=(next:'Solution'|'Property'|'Category')=>{if(!dirty||window.confirm('Discard your unsaved changes?'))close(next)}
 const signOutEditor=()=>{if(dirty&&!window.confirm('Discard your unsaved changes and sign out?'))return;token='';sessionStorage.removeItem('accom_token');window.location.href='/login'}
 function set<K extends keyof typeof defaults>(key:K,value:(typeof defaults)[K]){commitForm({...formRef.current,[key]:value});setSaveNotice('')}
 const extraCopy=(key:string,value:string)=>set('content_overrides',{...formRef.current.content_overrides,[key]:value})
 const structured=readFacts(form.content_overrides['property.facts'])
 const setFact=(key:string,value:FactValue)=>extraCopy('property.facts',JSON.stringify({...readFacts(formRef.current.content_overrides['property.facts']),[key]:value}))
 const amenityItems=amenityRows(form.amenities,form.content_overrides['amenities.meta'])
 const changeAmenities=(rows:AmenityRecord[],meta:AmenityRecord[])=>{commitForm({...formRef.current,amenities:rows.map(r=>r.name),content_overrides:{...formRef.current.content_overrides,'amenities.meta':JSON.stringify(meta)}});setSaveNotice('')}
 const pillIcons=readPillIcons(form.content_overrides['overview.highlight_icons'])
 const pillItems=form.highlights.map((name,i)=>({name,detail:form.highlight_descriptions[i]||'',icon:pillIcons[name.trim()]||highlightIcon(name)}))
 const changePills=(rows:PropertyPill[])=>{commitForm({...formRef.current,highlights:rows.map(r=>r.name),highlight_descriptions:rows.map(r=>r.detail),content_overrides:{...formRef.current.content_overrides,'overview.highlight_icons':JSON.stringify(rows.map(r=>({name:r.name.trim(),icon:r.icon})))}});setSaveNotice('')}
 const switchMore=(label:string,checked:boolean,onChange:()=>void)=><div className="ae-inline-visibility"><span>{label}</span><button type="button" role="switch" aria-label={label} aria-checked={checked} className={'ae-gallery-toggle'+(checked?' on':'')} onClick={onChange}><span/></button></div>
 const standardOfferFacts=offerFacts(structured,form.offers)
 const otherOffers=customOffers(structured,form.offers)
 const changeStandardOffers=(patch:FactMap,other?:Offer[])=>{const current=formRef.current;const previous=readFacts(current.content_overrides['property.facts']);const next={...offerFacts(previous,current.offers),...patch};commitForm({...current,offers:other??customOffers(previous,current.offers),content_overrides:{...current.content_overrides,'property.facts':JSON.stringify(next)}});setSaveNotice('')}
 const changeOfferRows=(rows:Offer[])=>changeStandardOffers({offer_order:standardOrder(standardOfferFacts.offer_order).join(',')},rows)


 const uploadGallery=async(files:File[],replaceIndex?:number)=>{
  if(!files.length||galleryUploading)return;
  setGalleryUploading(true);setError('');
  try{
   for(const file of files){
    try{
     const url=await uploadPhoto(file);
     const current=formRef.current;
     commitForm({...current,gallery:replaceIndex===undefined?[...current.gallery,{url,alt:'',category:'En suites',layout:'regular'}]:current.gallery.map((photo,i)=>i===replaceIndex?{...photo,url,alt:''}:photo)});
    }catch(err){setError('Could not upload '+file.name+': '+(err as Error).message)}
   }
  }finally{setGalleryUploading(false)}
 }
 const updateGalleryPhoto=(index:number,patch:Partial<Media>)=>{
  const current=formRef.current;
  set('gallery',current.gallery.map((p,i)=>i===index?{...p,...patch}:patch.layout==='large'?{...p,layout:'regular'}:p))
 }
 const media=(item:Media,change:(v:Media)=>void,group:string)=> <div className="repeater-photo-fields">
   <label>Image URL<input placeholder="https://example.com/photo.webp or upload below" value={item.url} onChange={e=>change({...item,url:e.target.value})}/></label><label>Or upload a photo (JPG, PNG, WebP)<input type="file" accept="image/jpeg,image/png,image/webp" onChange={async e=>{const f=e.target.files?.[0];if(!f)return;try{const url=await uploadPhoto(f);change({...item,url})}catch(err){setError((err as Error).message)}}}/></label>
   <label>Alt text<input placeholder="Describe the actual image" value={item.alt||''} onChange={e=>change({...item,alt:e.target.value})}/></label>
   <label>Category<input placeholder="Rooms / Exterior / Shared spaces" value={item.category||''} onChange={e=>change({...item,category:e.target.value})}/></label>
   <fieldset className="image-layout-switch"><legend>Picture size on the listing</legend><div className="layout-switch" role="group" aria-label={`${group} picture layout`}>
    {(['regular','large'] as const).map(v=><button key={v} type="button" aria-pressed={(item.layout||'regular')===v} className={(item.layout||'regular')===v?'selected':''} onClick={()=>change({...item,layout:v})}>{v==='regular'?'Regular':'Large'}</button>)}
   </div><small>Regular: one grid cell. Large: a prominent two-by-two tile.</small></fieldset>
   <div className={'image-live-preview '+(item.layout==='large'?'large':'regular')}>{absolute(item.url)?<img src={item.url} alt={item.alt||'Image layout preview'} loading="lazy"/>:<span>Enter a valid image URL to preview</span>}</div>
 </div>
 const omitEmptyRows=(value:typeof form)=>({...value,
  offers:value.offers.filter(v=>v.title.trim()||v.description.trim()),
  landmarks:value.landmarks.filter(v=>v.name.trim()||v.detail.trim()||v.directions_url?.trim()),
  amenities:value.amenities.filter(v=>v.trim()&&v!=='Other amenity'),
  faq:value.faq.filter(v=>v.question.trim()||v.answer.trim()),
  policies:value.policies.filter(v=>v.question.trim()||v.answer.trim()),
  payment_policies:value.payment_policies.filter(v=>v.question.trim()||v.answer.trim()),
  ambassadors:value.ambassadors.filter(v=>v.title.trim()||v.description.trim()),
  reviews:value.reviews.filter(v=>v.name.trim()||v.quote.trim()),
  gallery:value.gallery.filter(v=>v.url.trim()),
  floorplans:value.floorplans.filter(v=>v.url.trim())
 })
 const persist=async():Promise<Property|null>=>{
  if(form.name.trim().length<3){
   setActiveSection('top')
   document.getElementById('accom-section-top')?.scrollIntoView({block:'start',behavior:'smooth'})
   setError('Enter a property name of at least 3 characters before saving.')
   return null
  }
  setBusy(true);setError('');setSaveNotice('');
  const trimmed=(s:string)=>s.trim()
  const highlights=form.highlights.map((title,i)=>({title:trimmed(title),detail:trimmed(form.highlight_descriptions[i]||'')})).filter(v=>v.title)
  const data={...form,
   highlights:highlights.map(v=>v.title),highlight_descriptions:highlights.map(v=>v.detail),amenities:form.amenities.map(trimmed).filter(n=>n&&n!=='Other amenity'),
   gallery:singleHighlight(form.gallery.filter(p=>p.url.trim()).map(p=>({...p,url:p.url.trim(),alt:p.alt?.trim()||form.name+' – '+(p.category||'property photo')}))),
   floorplans:form.floorplans.filter(p=>p.url.trim()).map(p=>({...p,url:p.url.trim(),alt:p.alt?.trim()||'Floor plan',layout:p.layout||'regular'})),
   faq:form.faq.filter(p=>p.question.trim()||p.answer.trim()),policies:form.policies.filter(p=>p.question.trim()||p.answer.trim()),payment_policies:form.payment_policies.filter(p=>p.question.trim()||p.answer.trim()),ambassadors:form.ambassadors.filter(p=>p.title.trim()||p.description.trim()),
   landmarks:form.landmarks.filter(p=>p.name.trim()||p.detail.trim()||p.directions_url?.trim()),offers:form.offers.filter(p=>p.title.trim()||p.description.trim()).map(({valid_until,...p})=>p),
   reviews:form.reviews.filter(p=>p.name.trim()||p.quote.trim())}
  try{return await api<Property>(source?'/api/admin/properties/'+source.id:'/api/admin/properties',{method:source?'PATCH':'POST',body:JSON.stringify(data)})}
  catch(err){setError((err as Error).message);return null}finally{setBusy(false)}
 }
 const submit=async(e:React.FormEvent)=>{e.preventDefault();if(await persist())saved()}
 const openRoomManager=async(chosen:Room|null)=>{if(!source||busy||form.static_sections.includes('rooms'))return;const property=dirty?await persist():source;if(property)editRoom(chosen,property)}

 useEffect(()=>{
  const query=window.matchMedia('(max-width:620px)')
  const update=()=>{if(query.matches)setPreviewMode('mobile')}
  update()
  query.addEventListener('change',update)
  return()=>query.removeEventListener('change',update)
 },[])
 const sourceSections=[
  {id:'gallery',name:'Photo gallery'},{id:'top',name:'Property identity'},
  {id:'overview',name:'Residence overview'},
  {id:'offers',name:'Offers'},
  {id:'amenities',name:'Amenities & bills'},
  {id:'rooms',name:'Rooms & price choices'},
  {id:'rules',name:'House rules'},
  {id:'payments',name:'Payments & fees'},
  {id:'ambassadors',name:'Ambassadors'},
  {id:'faqs',name:'FAQs'},
  {id:'location',name:'Landmarks & location'},
  {id:'reviews',name:'Student reviews'},{id:'similar-properties',name:'Similar properties'},{id:'enquiry',name:'Enquiry sidebar'}
 ]
 const jumpSource=(id:string)=>{
  setSourceSection(id)
  try{previewFrameRef.current?.contentDocument?.querySelector(MASTER_PREVIEW_SELECTOR[id])?.scrollIntoView({block:'start'})}catch{}
 }
 const allSections=[
  {id:'gallery',title:'Photo gallery',desc:'Gallery images and categories',icon:ImageIcon},
  {id:'top',title:'Property details',desc:'Name, address and university',icon:Home},
  {id:'overview',title:'About property',desc:'Description and property highlights',icon:LayoutDashboard},
  {id:'offers',title:'Offers',desc:'Cashback, discounts and promotions',icon:Wallet},
  {id:'amenities',title:'Amenities & bills',desc:'Included facilities',icon:Check},
  {id:'location',title:'Location & landmarks',desc:'Shared address, map and nearby places',icon:Compass},
  {id:'rooms',title:'Rooms & tenancy plans',desc:'Room types, rates and availability',icon:LayoutDashboard},
  {id:'rules',title:'House rules',desc:'Policies and cancellation conditions',icon:ShieldCheck},
  {id:'payments',title:'Payments & fees',desc:'Payment information and terms',icon:Wallet},
  {id:'faqs',title:'FAQs',desc:'Questions and answers',icon:Search},
  {id:'reviews',title:'Student reviews',desc:'Reviews and attribution',icon:Heart},
  {id:'similar-properties',title:'Similar properties',desc:'Linked published listings',icon:LayoutDashboard},
  {id:'enquiry',title:'Booking card',desc:'Automatically filled from property details, rooms and landmarks',icon:ArrowRight},
 ]
 const ordered=['gallery','top',...(form.section_order.length?form.section_order:NATIVE_ORDER),'enquiry']
 const sections=[...new Set(ordered)].flatMap(id=>{const section=allSections.find(x=>x.id===id);return section?[section]:[]}).map((section,i)=>({...section,index:String(i+1).padStart(2,'0')}))
 const propertyCopyKeys=new Set(['hero.eyebrow','rooms.description','location.description','reviews.subheading'])
 const copyFields=contentSections.filter(section=>section.id===activeSection).flatMap(section=>section.fields).filter(field=>propertyCopyKeys.has(field.key))
 const copyGroups=[...new Set(copyFields.map(field=>field.group))].map(name=>({name,fields:copyFields.filter(field=>field.group===name)}))
 const applyTemplateSample=(sample:Record<string,unknown>)=>{
  setForm(previous=>{
   const updated={...previous}
   for(const key of ['city','country','postcode','university','address','description','gallery','highlights','highlight_descriptions','amenities','policies','payment_policies','offers','faq','landmarks'] as const){
    const current=updated[key]
    const next=sample[key]
    if((typeof current==='string'&&!current.trim()&&typeof next==='string'&&next.trim()) ||
       (Array.isArray(current)&&current.length===0&&Array.isArray(next)&&next.length>0)){
     ;(updated as Record<string,unknown>)[key]=next
    }
   }
   return {...updated,gallery:singleHighlight(updated.gallery),content_overrides:{...(sample.content_overrides as Record<string,string>||{}),...updated.content_overrides},is_demo:true,noindex:true}
  })
  setSaveNotice('')
 }
 useEffect(()=>{
  if(!source?.id)return
  let alive=true
  setContentError('')
  api<{sections:MasterSection[];template_sample:Record<string,unknown>|null;auto_prefill_template:boolean;listing2_sample:Record<string,unknown>|null;auto_prefill_listing2:boolean}>('/api/admin/properties/'+source.id+'/content-map?layout=listing2')
   .then(data=>{
    if(!alive)return
    setContentSections(data.sections)
     const sample=data.listing2_sample
     if(sample&&Array.isArray(sample.amenities)){const overrides=sample.content_overrides as Record<string,string>|undefined;setReferenceAmenities(amenityRows(sample.amenities as string[],overrides?.['amenities.meta']))}
    if(data.auto_prefill_listing2 && data.listing2_sample)applyTemplateSample(data.listing2_sample)
   }).catch(e=>{if(alive)setContentError((e as Error).message)})
  return()=>{alive=false}
 },[source?.id])
 const updateCopy=(key:string,value:string)=>{const field=contentSections.flatMap(s=>s.fields).find(f=>f.key===key);if(field&&formRef.current.static_sections.includes(field.section))return;commitForm({...formRef.current,content_overrides:{...formRef.current.content_overrides,[key]:value}})}
 const copyEditor=(<>
       {copyFields.length>0&&<div className="accom-copy-panel">
        {copyGroups.map(group=><section key={group.name} className="accom-field-frame" aria-label={group.name}>
          <div className="accom-field-frame-title"><strong>Additional property details</strong></div>
          <div className="accom-field-frame-content">
            {group.fields.map(field=>{
              const value=form.content_overrides?.[field.key]??field.value
              return <label key={field.key} className={'accom-copy-field accom-copy-'+field.kind}>
                <span>{field.label}</span>
                {field.kind==='textarea'?
                  <textarea rows={3} value={value} onChange={e=>updateCopy(field.key,e.target.value)}/>:
                  <input type="text" value={value} onChange={e=>updateCopy(field.key,e.target.value)}
                    placeholder={field.kind==='image'?'https://… or upload a photo':field.kind==='cta_link'?'#rooms, /page or https://…':''}/>}
                {field.kind==='image'&&<>
                  {value&&<img className="accom-copy-photo" src={value} alt="Section image preview" loading="lazy"/>}
                  <input type="file" accept="image/jpeg,image/png,image/webp" aria-label="Upload section image" onChange={async e=>{const file=e.target.files?.[0];if(!file)return;try{updateCopy(field.key,await uploadPhoto(file))}catch(err){setError((err as Error).message)}}}/>
                </>}
                {field.kind==='cta_link'&&<small>Only CTA destinations are editable. Leave navigation links managed by the template.</small>}
                {field.kind==='cta_label'&&<small>Changes the button label; the original click behaviour is retained.</small>}
              </label>
            })}
          </div>
        </section>)}
       </div>}
       {contentError&&<p className="error" role="alert">{contentError}</p>}

 </>)
 const linkedAddress=[form.address,form.city,form.postcode,form.country].filter(Boolean).join(', ')
 const editedRooms=(source?.rooms||[]).map(r=>{const change=form.room_price_updates.find(p=>p.id===r.id);return change?{...r,price:change.price}:r})
 const currentRooms=editedRooms.filter(r=>r.active&&r.availability!=='unavailable')
 const changeRoomPrice=(room:Room,value:string)=>{const price=value===''?null:Number(value);if(price!==null&&(!Number.isFinite(price)||price<0||price>10000000))return;const originalRoom=source?.rooms?.find(r=>r.id===room.id);if(!originalRoom)return;const rest=formRef.current.room_price_updates.filter(r=>r.id!==room.id);set('room_price_updates',price===originalRoom.price?rest:[...rest,{id:room.id,edit_version:originalRoom.edit_version,price}])}
 const usableRates=currentRooms.filter(r=>r.price!==null&&((form.is_demo&&r.tenancies?.some(t=>t.illustrative))||(r.availability==='available'&&(!r.rate_checked_at||Date.parse(r.rate_checked_at)>=Date.now()-30*86400000))))
 const rateGroups=new Set(usableRates.map(r=>r.currency+'/'+r.price_period))
 const cheapest=rateGroups.size===1?[...usableRates].sort((a,b)=>Number(a.price)-Number(b.price))[0]:undefined
 const linkedPrice=cheapest?money(cheapest.price,cheapest.currency,cheapest.price_period):'Price on request'
 const popupControls=[{id:'about',label:'About / View more',selector:'#aboutViewMore',section:'overview'},{id:'gallery',label:'Photo gallery',selector:'#weGalGrid [data-photo]',section:'gallery'},{id:'amenities',label:'Special amenities',selector:'[data-amenity-category="special"]',section:'amenities'},{id:'amenities-bills',label:'Bills included',selector:'[data-amenity-category="bills"]',section:'amenities'},{id:'amenities-common',label:'Common amenities',selector:'[data-amenity-category="common"]',section:'amenities'},{id:'offer',label:'Offer enquiry',selector:'#offers .ae-ticket-offer',section:'offers'},{id:'rules',label:'House rules / View more',selector:'#rules .policy-more',section:'rules'},{id:'payments',label:'Payment / View more',selector:'#payments .policy-more',section:'payments'},{id:'landmarks',label:'Nearby landmarks',selector:'#aeLocationViewAll',section:'location'},{id:'room',label:'Room details',selector:'[data-room-details]',section:'rooms'},{id:'compare',label:'Compare rooms',selector:'[data-compare-open]',section:'rooms'},{id:'faq',label:'All FAQs',selector:'[data-open-dialog="aeV2Faqs"]',section:'faqs'},{id:'enquiry',label:'Enquiry / unlock offer',selector:'[data-enquire]',section:'offers'}]
 const inspectPopup=(id:string,index=0,roomId?:number)=>{const entry=popupControls.find(x=>x.id===id);if(!entry){setPopupChoice('');return}popupTarget.current={index,roomId};setPreviewError('');setPopupChoice(id);setActiveSection(entry.section);setSourceReference(false);setToolsOpen(true)}
 const openSectionPreview=()=>{setPopupChoice('');setSourceReference(false);setToolsOpen(true)}
 const previewSignature=JSON.stringify(omitEmptyRows(form))
 useEffect(()=>{if(!toolsOpen||!popupChoice||sourceReference||previewLoading||previewRenderedSignature!==previewSignature||frameLoaded!==previewSignature)return;const entry=popupControls.find(x=>x.id===popupChoice);if(!entry)return;const open=()=>{try{const doc=previewFrameRef.current?.contentDocument;const target=popupTarget.current;const trigger=target.roomId!==undefined?doc?.querySelector<HTMLElement>('[data-room-details="'+target.roomId+'"]'):doc?.querySelectorAll<HTMLElement>(entry.selector)[target.index];if(!trigger){setPreviewError('This popup requires content in its linked section.');return}if(popupChoice==='compare')doc?.querySelectorAll<HTMLElement>('[data-compare]').forEach((b,i)=>{if(i<2&&b.getAttribute('aria-pressed')!=='true')b.click()});trigger.click()}catch{}};const timer=window.setTimeout(()=>{open();setPopupChoice('')},150);return()=>window.clearTimeout(timer)},[toolsOpen,popupChoice,sourceReference,previewLoading,previewHtml,previewRenderedSignature,previewSignature,frameLoaded])
 useEffect(()=>{
  if(!source?.id){setPreviewHtml('');return}
  let cancelled=false
  const timer=window.setTimeout(async()=>{
   setPreviewLoading(true);setPreviewError('')
   try{
    const response=await fetch('/api/admin/properties/'+source.id+'/latest-preview',{
     method:'POST',
     headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},
     body:previewSignature
    })
    if(!response.ok)throw new Error('Could not render preview ('+response.status+').')
    const html=await response.text()
    if(!cancelled){setPreviewHtml(html);setPreviewRenderedSignature(previewSignature)}
   }catch(err){if(!cancelled)setPreviewError((err as Error).message)}
   finally{if(!cancelled)setPreviewLoading(false)}
  },480)
  return()=>{cancelled=true;window.clearTimeout(timer)}
 },[source?.id,previewSignature])
 useEffect(()=>{
  const node=previewContainerRef.current
  if(!node)return
  const resize=()=>{
   const width=previewMode==='desktop'?1280:previewMode==='tablet'?768:390
   const scale=Math.max(.1,Math.min(1,(node.clientWidth-20)/width))
   setPreviewScale(scale)
   setPreviewHeight(Math.max(240,Math.floor((node.clientHeight-20)/scale)))
  }
  resize()
  const obs=new ResizeObserver(resize)
  obs.observe(node)
  return()=>obs.disconnect()
 },[previewMode,toolsOpen])
 useEffect(()=>{
  if(!previewHtml)return
  const frame=previewFrameRef.current
  if(!frame)return
  try{
   const selector=MASTER_PREVIEW_SELECTOR[activeSection]
   frame.contentDocument?.querySelector(selector)?.scrollIntoView({block:'start',behavior:'instant'})
  }catch{ /* A browser can restrict frame access; the preview still renders. */ }
 },[activeSection,previewHtml])
 const openFullPreview=()=>{
  if(sourceReference){
   window.open('https://skillsalazar.com/listing-page-2.html','_blank','noopener')
   return
  }
  if(!previewHtml){setPreviewError('Complete a saved draft to enable the full preview.');return}
  const tab=window.open('about:blank','_blank')
  if(!tab){setPreviewError('Allow pop-ups to open the preview.');return}
  tab.document.open();tab.document.write(previewHtml);tab.document.close()
 }
 const [latestPreviewOpen,setLatestPreviewOpen]=useState(false),[latestPreviewHtml,setLatestPreviewHtml]=useState('')
 const openLatestPreview=async()=>{if(!source?.id)return;setLatestPreviewOpen(true);setLatestPreviewHtml('');try{const response=await fetch('/api/admin/properties/'+source.id+'/latest-preview',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},body:JSON.stringify(omitEmptyRows(formRef.current))});if(!response.ok)throw new Error('Could not render Property Page ('+response.status+')');setLatestPreviewHtml(await response.text())}catch(e){setLatestPreviewOpen(false);setPreviewError((e as Error).message)}}
 const [exportingDraft,setExportingDraft]=useState(false)
 const downloadDraft=async()=>{if(!source?.id||exportingDraft)return;setExportingDraft(true);setPreviewError('');try{const response=await fetch('/api/admin/properties/'+source.id+'/latest-preview?standalone=true',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},body:JSON.stringify(omitEmptyRows(formRef.current))});if(!response.ok)throw new Error('Could not export listing HTML ('+response.status+')');const html=await response.text();const url=URL.createObjectURL(new Blob([html],{type:"text/html;charset=utf-8"}));const link=document.createElement("a");link.href=url;link.download=(formRef.current.slug||"property-draft")+".html";document.body.appendChild(link);link.click();link.remove();window.setTimeout(()=>URL.revokeObjectURL(url),1000)}catch(e){setPreviewError((e as Error).message)}finally{setExportingDraft(false)}}
 const seoPreviewTitle=form.seo_title.trim()||form.name.trim()||'Accommodation listing'
 const seoPreviewDescription=form.meta_description.trim()||form.description.trim().slice(0,155)||'Add a meta description to preview this result.'
 const seoPreviewUrl=form.canonical_override.trim()||window.location.origin+'/property/'+encodeURIComponent(form.slug||'new-page')
 const previewWidth=previewMode==='desktop'?1280:previewMode==='tablet'?768:390
 
 return <div className="drawer-shade accom-editor-overlay" role="presentation">
  {latestPreviewOpen&&<div className="category-preview-overlay" role="dialog" aria-label="Property Page database preview"><div className="category-preview-bar"><div><strong>Property Page</strong></div><button type="button" className="outline tiny" onClick={()=>setLatestPreviewOpen(false)}>Close <X size={15}/></button></div>{latestPreviewHtml?<iframe className="category-preview-full" title="Database-connected Property Page" sandbox="allow-scripts allow-same-origin" srcDoc={latestPreviewHtml}/>:<p>Rendering property preview…</p>}</div>}
  <div className="accom-editor-shell" role="region" aria-label="Accom Listing page editor">
   <aside className={"category-sidebar accom-editor-site-sidebar"+(editorNavOpen?" ae-sidebar-open":"")} aria-label="Content manager navigation">
 <div className="category-sidebar-brand"><Logo/></div>
 <nav aria-label="Editor navigation" className="ae-admin-nav"><button className="category-sidebar-item active" type="button" aria-current="page" onClick={()=>leaveEditor('Property')}><Building2 size={17}/> Property <ChevronRight size={15} className="ae-nav-chevron"/></button><button className="category-sidebar-item" type="button" onClick={()=>leaveEditor('Category')}><Layers size={17}/> Archive Listing <ChevronRight size={15} className="ae-nav-chevron"/></button></nav>
 <div className="category-sidebar-spacer"/><button type="button" className="category-exit" onClick={signOutEditor}><LogOut size={16}/> Sign out</button>
 </aside>
   <div className="accom-editor-main">
    <div className="accom-editor-topbar"><div><button type="button" className="ae-editor-menu-toggle" aria-label="Toggle editor navigation" aria-expanded={editorNavOpen} onClick={()=>setEditorNavOpen(v=>!v)}><Menu size={21}/></button>Property <ChevronRight size={13}/> <strong>Property Editor</strong></div></div>
    <div className="accom-editor-content">
    <div className="drawer accom-page-editor">
   <header className="accom-editor-header">
    <div className="accom-editor-title">
     <button type="button" className="accom-editor-back" onClick={safeClose}><ChevronLeft size={15}/> Back to properties</button>
     <div className="accom-editor-title-line"><h1>{form.name||'Untitled accommodation'}</h1><span className="accom-editor-status">{source?.published?(source.has_unpublished_changes?'Published · Draft changes':'Published'):'Draft'}</span></div>

    </div>
    <div className="accom-editor-head-actions">
      <span className={'accom-editor-saving-state '+(dirty?'unsaved':'')}>{busy?'Saving…':dirty?'Unsaved changes':'Saved'}</span>

      <button type="button" className="outline" onClick={source?.id?openLatestPreview:openFullPreview} disabled={!source?.id&&!previewHtml}> <ImageIcon size={15}/> Preview</button><button type="button" className="outline" disabled={!source?.id||exportingDraft} onClick={downloadDraft}><Download size={15}/> {exportingDraft?"Exporting…":"HTML"}</button>
      <button type="submit" form="accom-property-edit-form" className="primary" disabled={busy||galleryUploading}><Check size={15}/>{busy?'Saving…':'Save draft'}</button>
    </div>
   </header>
   {error&&<p className="error accom-editor-inline-error" role="alert">{error}</p>}
   <form id="accom-property-edit-form" onSubmit={submit} className="drawer-form accom-editor-form">
    <div className="accom-editor-workspace">
     <div className="accom-editor-content-grid">
     <div className="accom-stacked-sections" aria-label="Page content sections">
       {sections.map(item=>{
        const expanded=activeSection===item.id
        return <div className="ae-section-group-item" key={item.id}><section className={'accom-stack-section '+(expanded?'expanded':'')} id={'accom-section-'+item.id} key={item.id} aria-label={item.title}>
         <button type="button" className="accom-stack-toggle" aria-expanded={expanded} aria-controls={'accom-section-panel-'+item.id} onClick={()=>{setActiveSection(expanded?'':item.id);if(!expanded)requestAnimationFrame(()=>document.querySelector('#accom-section-'+item.id+' > .accom-stack-toggle')?.scrollIntoView({block:'nearest',inline:'nearest'}))}}>
          <span className="accom-stack-index">{item.index}</span>
          <span className="accom-stack-heading"><strong>{item.title}</strong></span>
          <ChevronDown className="accom-stack-chevron" size={17}/>
         </button>
         {expanded&&<div className="accom-stack-expanded" id={'accom-section-panel-'+item.id}>
 <div className="ae-section-preview-action"><button type="button" className="outline tiny" onClick={openSectionPreview}><Eye size={15}/> Preview section</button></div>
           {form.static_sections.includes(item.id)&&<p className="accom-section-static-note">This section is locked by the template. Ask an administrator if it needs changing.</p>}
           <fieldset className="accom-section-lock-fieldset" disabled={form.static_sections.includes(item.id)}><div className="accom-editor-fields-body">
       
       {activeSection==='top'&&<div className="accom-fields-group">
        <div className="form-grid">
          <label>Property name<input required minLength={3} value={form.name} onChange={e=>set('name',e.target.value)}/></label>
          <label>Address<input value={form.address} onChange={e=>set('address',e.target.value)}/></label>
          <label>City<input list="ae-existing-cities" value={form.city} onChange={e=>set('city',e.target.value)}/><datalist id="ae-existing-cities">{cities.map(city=><option key={city} value={city}/>)}</datalist></label>
          <label>Postcode<input value={form.postcode} onChange={e=>set('postcode',e.target.value)}/></label>
          <label>Country<input value={form.country} onChange={e=>set('country',e.target.value)}/></label><label>Currency<select value={String(structured.currency||'')} onChange={e=>setFact('currency',e.target.value)}><option value="">Use room currency (GBP by default)</option>{Object.entries(PROPERTY_CURRENCIES).map(([code,symbol])=><option key={code} value={code}>{symbol} ({code})</option>)}</select></label><label>Distance unit<select value={String(structured.distance_unit||'')} onChange={e=>setFact('distance_unit',e.target.value)}><option value="">Select unit</option><option value="mile">mile</option><option value="km">km</option></select></label>
        </div>
        <NearbyUniversities value={form.university} landmarks={form.landmarks} onChange={v=>set('university',v)}/>
        <section className="accom-edit-card ae-facts-wide" aria-label="Property statistics"><header className="accom-edit-card-heading"><strong>Property statistics</strong></header><div className="accom-edit-card-body"><FactFields fields={propertyFields} value={structured} onChange={setFact}/></div></section>
       </div>}
       {activeSection==='gallery'&&<div className="ae-simple-gallery">
 <div className="ae-gallery-toolbar"><div><strong>Property photos</strong></div><label className={'ae-gallery-upload outline'+(galleryUploading?' uploading':'')}><Upload size={17}/>{galleryUploading?'Uploading…':'Upload photos'}<input aria-label="Upload photos" type="file" accept="image/jpeg,image/png,image/webp" multiple disabled={galleryUploading||busy} onChange={e=>{const files=Array.from(e.currentTarget.files||[]);e.currentTarget.value='';void uploadGallery(files)}}/></label><button type="button" className="outline" disabled={galleryUploading||busy} onClick={()=>set('gallery',[...formRef.current.gallery,{url:'',alt:'',category:'En suites',layout:'regular'}])}><Plus size={16}/> Add image link</button></div>
 {form.gallery.length?<div className="ae-gallery-editor-grid">{form.gallery.map((photo,i)=><article key={i} className={'ae-gallery-photo'+(photo.layout==='large'?' is-highlight':'')}>
 <div className="ae-gallery-thumbnail">{absolute(photo.url)?<img src={photo.url} alt={photo.alt||form.name+' '+(photo.category||'photo')} loading="lazy"/>:<span>Photo unavailable</span>}<span className="ae-gallery-photo-number">{String(i+1).padStart(2,'0')}</span><button type="button" className="ae-gallery-remove" title="Remove photo" aria-label={'Remove photo '+(i+1)} disabled={galleryUploading} onClick={()=>set('gallery',formRef.current.gallery.filter((_,j)=>j!==i))}><Trash2 size={16}/></button></div>
 <div className="ae-gallery-photo-controls"><label className="ae-gallery-card-upload outline"><Upload size={15}/>{photo.url?'Replace photo':'Upload photo'}<input type="file" accept="image/jpeg,image/png,image/webp" aria-label={'Upload photo '+(i+1)} disabled={galleryUploading||busy} onChange={e=>{const files=Array.from(e.currentTarget.files||[]).slice(0,1);e.currentTarget.value='';void uploadGallery(files,i)}}/></label><label>Image link (optional)<input aria-label={'Photo '+(i+1)+' image link'} type="text" inputMode="url" placeholder="https://…" value={photo.url.startsWith('https://')||(!photo.url.startsWith('/')&&photo.url)?photo.url:''} disabled={galleryUploading||busy} onChange={e=>updateGalleryPhoto(i,{url:e.target.value.trim(),alt:''})}/></label><label>Category<select aria-label={'Photo '+(i+1)+' category'} value={photo.category||'Other'} onChange={e=>updateGalleryPhoto(i,{category:e.target.value})}>{[...new Set([...GALLERY_CATEGORIES,photo.category||'Other'])].map(category=><option key={category}>{category}</option>)}</select></label>
 <div className="ae-gallery-highlight-row"><span>{photo.layout==='large'?'Featured image':'Regular'}</span><button type="button" role="switch" title="Featured image" aria-label={'Highlight photo '+(i+1)} aria-checked={photo.layout==='large'} className={'ae-gallery-toggle'+(photo.layout==='large'?' on':'')} onClick={()=>updateGalleryPhoto(i,{layout:photo.layout==='large'?'regular':'large'})}><span/></button></div></div>
 </article>)}</div>:<div className="ae-gallery-empty"><ImageIcon size={32}/><strong>No photos uploaded</strong></div>}
 </div>}
       {activeSection==='overview'&&<div className="accom-fields-group ae-about-single">
 <label>Property description<textarea rows={10} value={form.description} placeholder="Write a description of the property…" onChange={e=>{const current=formRef.current;const overrides={...current.content_overrides};delete overrides['overview.popup_body'];delete overrides['overview.popup_sections'];commitForm({...current,description:e.target.value,content_overrides:overrides});setSaveNotice('')}}/></label>
 <PropertyPills items={pillItems} onChange={changePills}/>
</div>}
       {activeSection==='tours'&&<div className="accom-fields-group">
        <label>Virtual tour link<input type="url" value={form.tour_url||''} onChange={e=>set('tour_url',e.target.value)}/></label>
        <p className="accom-fields-help">Main photos are managed in Photo gallery. This section includes the original photo-category and tour copy below.</p>
       </div>}
       {activeSection==='amenities'&&<AmenityCatalogue selected={amenityItems} reference={referenceAmenities} remembered={savedAmenityRows(form.content_overrides['amenities.meta'])} onChange={changeAmenities} facts={structured} onFactChange={setFact}/>}
 {activeSection==='rooms'&&<div className="accom-fields-group">
        {cheapest&&<div className="ae-derived-value"><span>Starting price</span><strong>{linkedPrice}</strong></div>}<div className="accom-room-editor-heading ae-repeat-heading"><div><strong>Room types</strong></div><button type="button" className="outline ae-add-plus" title="Add room type" aria-label="Add room type" disabled={!source||busy} onClick={()=>void openRoomManager(null)}><Plus size={18}/></button></div>
        {editedRooms.length?editedRooms.map(room=><div className="accom-room-editor-row" key={room.id}>
          <div><strong>{room.name}{room.image_layout==='large'&&<span className="ae-room-highlight-tag">Highlight</span>}</strong><small>{room.room_type} · {room.availability}{room.price!==null?' · '+money(room.price,room.currency,room.price_period):''}</small></div>
          <div className="ae-room-row-actions"><label className="ae-room-rate-input">Room price ({room.currency} / {room.price_period})<input aria-label={room.name+' price'} type="number" min={0} max={10000000} step=".01" value={room.price??''} onChange={e=>changeRoomPrice(room,e.target.value)}/></label><button type="button" className="outline tiny" onClick={()=>inspectPopup('room',0,room.id)}>Preview popup</button><button type="button" className="outline tiny" disabled={busy} onClick={()=>void openRoomManager(room)}>Edit room</button></div>
        </div>):<p className="accom-fields-help">No room types have been entered for this property yet.</p>}
       </div>}
       {activeSection==='rules'&&<div className="accom-fields-group"><h3>Check-in & security</h3><FactFields fields={securityFields} value={structured} onChange={setFact}/>
        <PresetPolicies title="Cancellation policy" labels={CANCELLATION_POLICIES} items={form.policies} onChange={v=>set('policies',v)}/><PresetPolicies title="House rules" labels={HOUSE_RULES} items={form.policies} onChange={v=>set('policies',v)}/><RepeatableField<Pair> autoFirst title="House rules and policies" items={form.policies.filter(p=>![...CANCELLATION_POLICIES,...HOUSE_RULES].some(label=>policyKey(label)===policyKey(p.question)))} create={()=>({question:'',answer:'',popup:''})} onChange={v=>set('policies',[...formRef.current.policies.filter(p=>[...CANCELLATION_POLICIES,...HOUSE_RULES].some(label=>policyKey(label)===policyKey(p.question))),...v])} describe={v=>v.question||'New policy'} render={(v,change)=><><label>Policy name<input list="ae-rule-presets" value={v.question} onChange={e=>change({...v,question:e.target.value})}/><datalist id="ae-rule-presets"><option>Cooling-off period</option><option>No Visa No Pay</option><option>Tenant Replacement Policy</option></datalist></label><label>Policy details<textarea rows={2} value={v.answer} onChange={e=>change({...v,answer:e.target.value})}/></label><label>Additional details (View more)<textarea rows={4} value={v.popup??''} onChange={e=>change({...v,popup:e.target.value})}/></label></>}/>
       </div>}
       {activeSection==='payments'&&<div className="accom-fields-group"><h3>Payment information</h3><FactFields fields={paymentFields} value={structured} onChange={setFact}/>
        <RepeatableField<Pair> autoFirst title="Payment policies and fees" items={form.payment_policies} create={()=>({question:'',answer:'',popup:''})} onChange={v=>set('payment_policies',v)} describe={v=>v.question||'New payment policy'} render={(v,change)=><><label>Policy name<input value={v.question} onChange={e=>change({...v,question:e.target.value})}/></label><label>Policy details<textarea rows={3} value={v.answer} onChange={e=>change({...v,answer:e.target.value})}/></label><label>Additional details (View more)<textarea rows={4} value={v.popup??''} onChange={e=>change({...v,popup:e.target.value})}/></label></>}/>
       </div>}
       {activeSection==='offers'&&<div className="accom-fields-group ae-compact-entries"><StandardOfferRows value={standardOfferFacts} onChange={changeStandardOffers}/>
 <RepeatableField<Offer> title="Other offers" items={otherOffers} create={()=>({title:'',description:'',highlight:'',icon:'tag',more:true})} onChange={changeOfferRows} describe={v=>v.description||'New offer'} render={(v,change,i)=><><label>Offer text<input value={v.description} onChange={e=>change({...v,description:e.target.value,title:e.target.value.slice(0,200)})}/></label><label>Highlight<input value={v.highlight??''} onChange={e=>change({...v,highlight:e.target.value})}/></label>{switchMore('Show under View more offers',v.more??(STANDARD_OFFERS.filter(o=>standardOfferFacts[o.key]!=null).length+i>=4),()=>change({...v,more:!(v.more??(STANDARD_OFFERS.filter(o=>standardOfferFacts[o.key]!=null).length+i>=4))}))}</>}/>
 </div>}
 {activeSection==='floorplan'&&<div className="accom-fields-group">
        <RepeatableField autoFirst title="Floor-plan images" items={form.floorplans} create={()=>({url:'',alt:'',category:'Floor plan',layout:'regular' as const})} onChange={v=>set('floorplans',v)} describe={(v,i)=>v.alt||('Floor plan '+(i+1))} render={(v,change)=>media(v,change,'Floor plan')}/>
       </div>}
       {activeSection==='faqs'&&<div className="accom-fields-group">
        <PresetPolicies title="Guarantor requirement" labels={['Guarantor requirement']} items={form.faq} onChange={v=>set('faq',v)}/><RepeatableField autoFirst title="Frequently asked questions" items={form.faq.filter(p=>policyKey(p.question)!=='guarantorrequirement')} create={()=>({question:'',answer:''})} onChange={v=>set('faq',[...formRef.current.faq.filter(p=>policyKey(p.question)==='guarantorrequirement'),...v])} describe={v=>v.question||'New FAQ'} render={(v,change)=><><label>Question<input value={v.question} onChange={e=>change({...v,question:e.target.value})}/></label><label>Answer<textarea rows={2} value={v.answer} onChange={e=>change({...v,answer:e.target.value})}/></label></>}/>
       </div>}
       {activeSection==='location'&&<div className="accom-fields-group">
        <div className="ae-derived-value"><span>Property address</span><strong>{linkedAddress||"Enter the address in Property details"}</strong></div>
        {<RepeatableField<Landmark> autoFirst title="Nearby landmarks" items={form.landmarks} create={()=>({name:'',detail:'',category:'Universities & education',directions_url:''})} onChange={v=>set('landmarks',v)} describe={v=>v.name||'New landmark'} render={(v,change)=><><label>Category<select value={v.category||'Other'} onChange={e=>change({...v,category:e.target.value,icon:landmarkIcon(v.name,e.target.value)})}>{[...new Set([...LANDMARK_CATEGORIES,v.category||'Other'])].map(c=><option key={c}>{c}</option>)}</select></label><label>Name<input value={v.name} onChange={e=>change({...v,name:e.target.value,icon:landmarkIcon(e.target.value,v.category)})}/></label><label>Distance ({String(structured.distance_unit||'mile')})<input type="number" min={0} max={100000} step="any" value={v.distance??''} onChange={e=>change({...v,distance:e.target.value===''?null:Number(e.target.value)})}/></label><label>Time<input maxLength={240} placeholder="e.g. 5 min walk" value={v.detail} onChange={e=>change({...v,detail:e.target.value})}/></label><label>Directions link<input type="url" placeholder="https://maps.google.com/…" value={v.directions_url||''} onChange={e=>change({...v,directions_url:e.target.value,icon:landmarkIcon(v.name,v.category)})}/></label></>}/>}
       </div>}
       {activeSection==='reviews'&&<div className="accom-fields-group">
        <RepeatableField autoFirst title="Student reviews" items={form.reviews} create={()=>({name:'',quote:'',source_url:''})} onChange={v=>set('reviews',v)} describe={v=>v.name||'New review'} render={(v,change)=><><label>Reviewer<input value={v.name} onChange={e=>change({...v,name:e.target.value})}/></label><label>Review<textarea rows={2} value={v.quote} onChange={e=>change({...v,quote:e.target.value})}/></label><label>Source URL<input type="url" value={v.source_url} onChange={e=>change({...v,source_url:e.target.value})}/></label></>}/>
        <label>Review source URL<input type="url" value={form.review_source_url||''} onChange={e=>set('review_source_url',e.target.value)}/></label>
        <div className="form-grid"><label>Review score (0–5)<input type="number" min="0" max="5" step=".1" value={form.review_score??''} onChange={e=>set('review_score',e.target.value?Number(e.target.value):null)}/></label><label>Review count<input type="number" min="0" value={form.review_count??''} onChange={e=>set('review_count',e.target.value?Number(e.target.value):null)}/></label></div>
       </div>}
       {activeSection==='similar-properties'&&<p className="accom-fields-help">Listings are selected from published properties using city and comparable room prices.</p>}
       {activeSection==='enquiry'&&<div className="ae-derived-value"><span>Automatically filled booking card</span><strong>{form.name||'Property name'}{cheapest?' · '+linkedPrice:''}</strong><button type="button" className="outline tiny" onClick={()=>inspectPopup('enquiry')}>Preview enquiry popup</button></div>}
       {copyEditor}


           </div></fieldset>
         </div>}
        </section></div>
       })}
     </div>
     {toolsOpen&&<div className="ae-editor-tools-backdrop" onClick={e=>{if(e.target===e.currentTarget)closeTools()}}><aside className="accom-editor-right-panel ae-editor-tools-dialog" role="dialog" aria-modal="true" aria-label="Property page tools"><div className="ae-editor-tools-title"><strong>Property page preview</strong><button type="button" className="outline tiny" aria-label="Close page tools" onClick={closeTools}><X size={18}/></button></div>
      <section className="accom-editor-preview" aria-label="Complete Accom property preview">
      <div className="accom-editor-preview-head">
        <div className="accom-editor-preview-label"><h3>Section preview</h3><small>{sections.find(item=>item.id===activeSection)?.title||'Choose a section'}</small></div>
        <div className="accom-editor-preview-controls">
         <div className="accom-preview-mode-switch" role="group" aria-label="Preview source">
          <button type="button" className={!sourceReference?'active':''} aria-pressed={!sourceReference} onClick={()=>setSourceReference(false)}>Draft</button>
          <button type="button" className={sourceReference?'active':''} aria-pressed={sourceReference} onClick={()=>setSourceReference(true)}>Original</button>
         </div>
         <div className="accom-editor-device-toggle" aria-label="Preview viewport"><button type="button" aria-pressed={previewMode==='desktop'} className={previewMode==='desktop'?'active':''} onClick={()=>setPreviewMode('desktop')}>Desktop</button><button type="button" aria-pressed={previewMode==='tablet'} className={previewMode==='tablet'?'active':''} onClick={()=>setPreviewMode('tablet')}>Tablet</button><button type="button" aria-pressed={previewMode==='mobile'} className={previewMode==='mobile'?'active':''} onClick={()=>setPreviewMode('mobile')}>Mobile</button></div>
         <button type="button" className="accom-editor-expand-preview" onClick={openFullPreview} disabled={!sourceReference&&!previewHtml} aria-label="Expand full preview" title="Open full page"><ArrowRight size={15}/></button>
        </div>
       </div>
       {sourceReference&&<div className="accom-original-section-picker"><label>Jump to section <select value={sourceSection} aria-label="Jump to page section" onChange={e=>jumpSource(e.target.value)}>{sourceSections.map(section=><option key={section.id} value={section.id}>{section.name}</option>)}</select></label></div>}
      <div className="ae-popup-inspector"><label>Preview popup<select aria-label="Preview popup" value={popupChoice} onChange={e=>inspectPopup(e.target.value)}><option value="">Select popup</option>{popupControls.map(p=><option key={p.id} value={p.id}>{p.label}</option>)}</select></label></div>
      <div className="accom-editor-preview-viewport" ref={previewContainerRef}>
       {(sourceReference||previewHtml)?<div className={'accom-editor-preview-paper '+(previewMode==='mobile'?'mobile':'desktop')} style={{width:previewWidth*previewScale,height:previewHeight*previewScale}}>
         <iframe key={sourceReference?'source':'draft'} ref={previewFrameRef} title={sourceReference?'Complete original Accom source page':'Live property page visual preview'} sandbox={sourceReference?'allow-same-origin':'allow-scripts allow-same-origin'} srcDoc={sourceReference?originalHtml:previewHtml} className={sourceReference?'accom-source-frame':''} style={{width:previewWidth,height:previewHeight,transform:'scale('+previewScale+')',transformOrigin:'top left'}} onLoad={e=>{if(!sourceReference)setFrameLoaded(previewRenderedSignature);if(sourceReference){try{e.currentTarget.contentDocument?.querySelector(MASTER_PREVIEW_SELECTOR[sourceSection])?.scrollIntoView({block:'start'})}catch{}return}try{const target=MASTER_PREVIEW_SELECTOR[activeSection];e.currentTarget.contentDocument?.querySelector(target)?.scrollIntoView({block:'start',behavior:'instant'})}catch{}}}/>
        </div>:<div className="accom-editor-preview-empty"><ImageIcon size={30}/><strong>{source?'Preparing draft preview':'Save a draft to preview its data'}</strong></div>}
      </div>
      {previewLoading&&<div className="accom-editor-preview-foot" role="status">Updating draft preview…</div>}{previewError&&<div className="accom-editor-preview-foot" role="alert">{previewError}</div>}
     </section></aside></div>}
     </div>
      <section className="accom-editor-seo-section accom-right-seo" id="accom-seo-settings" aria-label="SEO Settings">
       <header className="ae-seo-heading"><small>02 / SEARCH</small><h2>SEO Settings</h2><p>Manage search appearance and indexing for this page.</p></header>
       <div className="ae-seo-layout"><div className="ae-seo-inputs"><div className="ae-seo-card">
        <small className="ae-seo-kicker">PAGE METADATA</small><h3>Search appearance</h3>
        <label className="accom-right-label">SEO title <small>{form.seo_title.length}/250</small>
         <input value={form.seo_title} maxLength={250} onChange={e=>set('seo_title',e.target.value)} placeholder="Search result title"/>
        </label>
        <label className="accom-right-label">Meta description <small>{form.meta_description.length}/400</small>
         <textarea rows={3} value={form.meta_description} maxLength={400} onChange={e=>set('meta_description',e.target.value)} placeholder="Short description for search results"/>
        </label>
        </div><div className="ae-seo-card"><small className="ae-seo-kicker">ROBOTS META</small><h3>Indexing &amp; visibility</h3><div className="accom-robots-panel" aria-label="Robots Meta">
         <strong>Robots meta</strong>
         <div className="accom-robots-options">
          <label><input type="checkbox" checked={!form.noindex} onChange={()=>set('noindex',false)}/> Index</label>
          <label><input type="checkbox" checked={form.noindex} onChange={()=>set('noindex',true)}/> No Index</label>
          <label><input type="checkbox" checked={form.nofollow} onChange={e=>set('nofollow',e.target.checked)}/> Nofollow</label>
          <label title="Noarchive is ignored by Google Search but may be used by other engines."><input type="checkbox" checked={form.noarchive} onChange={e=>set('noarchive',e.target.checked)}/> No Archive</label>
          <label><input type="checkbox" checked={form.noimageindex} onChange={e=>set('noimageindex',e.target.checked)}/> No Image Index</label>
          <label><input type="checkbox" checked={form.nosnippet} onChange={e=>set('nosnippet',e.target.checked)}/> No Snippet</label>
         </div>

        </div>
        </div><div className="ae-seo-card"><label className="accom-right-label">Canonical URL (optional)
         <input type="url" value={form.canonical_override} onChange={e=>set('canonical_override',e.target.value)} placeholder="https://example.com/page"/>
         <small>Leave blank for the automatic canonical URL.</small>
        </label>
        </div></div><div className="ae-seo-card ae-seo-preview"><small className="ae-seo-kicker">03 / LIVE PREVIEW</small><h3>How your page appears</h3><div className="accom-right-search-preview" aria-label="Search result preview">
         <span>Accom by Emlen</span>
         <small>{seoPreviewUrl}</small>
         <strong>{seoPreviewTitle}</strong>
         <p>{form.nosnippet?'Text snippet disabled by the No Snippet rule.':seoPreviewDescription}</p>
        </div>
       </div></div>
      </section>

    </div>
   </form>
  </div>
  </div>
  </div>
  </div>
 </div>
}

function RoomManager({p,close,saved,current,setCurrent}:{p:Property;close:()=>void;saved:()=>void;current:Room|null;setCurrent:(r:Room|null)=>void}){const [profile,setProfile]=useState<FactMap>(()=>roomProfile(p,current?.id));const [form,setForm]=useState({...blankRoom,currency:String(readFacts(p.content_overrides?.['property.facts']).currency||p.currency||'GBP'),...(current||{}),...roomFacilities(current?.room_type||blankRoom.room_type)}),[error,setError]=useState(''),[busy,setBusy]=useState(false);const set=(k:string,v:unknown)=>setForm(f=>({...f,[k]:v,...(k==='room_type'?roomFacilities(String(v)):{})}));const submit=async(e:React.FormEvent)=>{e.preventDefault();setBusy(true);setError('');try{await api(current?'/api/admin/rooms/'+current.id:'/api/admin/properties/'+p.id+'/rooms',{method:current?'PATCH':'POST',body:JSON.stringify({...form,profile,edit_version:current?.edit_version??null,parent_edit_version:p.edit_version})});saved()}catch(e){setError((e as Error).message)}finally{setBusy(false)}};return <div className="drawer-shade ae-room-editor-overlay"><div className="drawer" role="dialog" aria-modal="true" aria-label="Room editor"><div className="drawer-header"><div><h2>{current?'Edit room':'Add room'}</h2></div><button type="button" aria-label="Close room editor" onClick={close}><X/></button></div><form className="drawer-form" onSubmit={submit}>{current&&<button type="button" className="outline" onClick={()=>{setCurrent(null);setForm({...blankRoom,name:(form.name+' copy').slice(0,180),room_type:form.room_type,details:form.details,size_sqm:form.size_sqm,kitchen:form.kitchen,bathroom:form.bathroom,currency:form.currency,price_period:form.price_period,image_url:form.image_url,image_alt:form.image_alt,image_layout:'regular'})}}><Copy size={15}/> Duplicate room details</button>}<label>Room name<input required minLength={2} value={form.name} onChange={e=>set('name',e.target.value)}/></label><div className="form-grid"><label>Room category<select aria-label="Room category" value={form.room_type} onChange={e=>set('room_type',e.target.value)}><option value="En suite">En suite</option><option value="Studio">Studio</option><option value="Shared">Non ensuite</option><option value="Apartment">Flat</option></select></label><label>Availability<select value={form.availability} onChange={e=>set('availability',e.target.value)}><option value="enquire">Confirm on enquiry</option><option value="available">Available</option><option value="unavailable">Unavailable</option></select></label><label>Price<input type="number" min="0" step=".01" value={form.price??''} onChange={e=>set('price',e.target.value?Number(e.target.value):null)}/></label><label>Currency<select value={form.currency} onChange={e=>set('currency',e.target.value)}>{[...new Set([...Object.keys(PROPERTY_CURRENCIES),form.currency])].map(code=><option key={code} value={code}>{currencySymbol(code)} ({code})</option>)}</select></label><label>Rate period<select value={form.price_period} onChange={e=>set('price_period',e.target.value)}><option value="week">Per week</option><option value="month">Per month</option></select></label><label>Rate checked on<input type="date" value={form.rate_checked_at||''} onChange={e=>set('rate_checked_at',e.target.value||null)}/></label><label>Available from<input type="date" value={form.available_from||''} onChange={e=>set('available_from',e.target.value||null)}/></label><label>Size in m²<input type="number" min="0" step=".01" value={form.size_sqm??''} onChange={e=>set('size_sqm',e.target.value?Number(e.target.value):null)}/></label><label>Bathroom<input value={form.bathroom} readOnly aria-readonly="true"/></label><label>Kitchen<input value={form.kitchen} readOnly aria-readonly="true"/></label></div><FactFields fields={[...roomProfileFields,...(form.room_type==='Studio'||form.room_type==='Apartment'?[{key:'kitchen_features',label:'Private kitchen facilities'}]:[{key:'kitchen_features',label:'Shared kitchen facilities'}])]} value={profile} onChange={(key,value)=>setProfile(v=>({...v,[key]:value}))}/><label>Room details<textarea rows={3} value={form.details} onChange={e=>set('details',e.target.value)}/></label><div className="ae-contract-summary"><h3>Booking dates & contract</h3><div className="form-grid"><label>Contract duration (weeks)<input type="number" min={0} max={104} value={form.tenancies?.[0]?.weeks||''} onChange={e=>set('tenancies',[{...(form.tenancies?.[0]??{weeks:0,start:'',end:'',weekly:null,availability:'Confirm availability',illustrative:false}),weeks:Number(e.target.value)||0},...(form.tenancies||[]).slice(1)])}/></label><label>Move in<input type="date" value={form.tenancies?.[0]?.start||''} onChange={e=>set('tenancies',[{...(form.tenancies?.[0]??{weeks:0,start:'',end:'',weekly:null,availability:'Confirm availability',illustrative:false}),start:e.target.value},...(form.tenancies||[]).slice(1)])}/></label><label>Move out<input type="date" value={form.tenancies?.[0]?.end||''} onChange={e=>set('tenancies',[{...(form.tenancies?.[0]??{weeks:0,start:'',end:'',weekly:null,availability:'Confirm availability',illustrative:false}),end:e.target.value},...(form.tenancies||[]).slice(1)])}/></label></div>{form.price_period==='week'&&form.price!==null&&!!form.tenancies?.[0]?.weeks&&<div className="ae-derived-value"><span>Contract rent total</span><strong>{money((form.tenancies[0].weekly??form.price)*form.tenancies[0].weeks,form.currency,'contract')}</strong></div>}</div><TenancyEditor value={form.tenancies||[]} onChange={v=>set('tenancies',v)} roomPrice={form.price} currency={form.currency} period={form.price_period}/><label>Room image URL<input value={form.image_url} onChange={e=>set('image_url',e.target.value)}/></label><label>Or upload a room photo<input type="file" accept="image/jpeg,image/png,image/webp" onChange={async e=>{const f=e.target.files?.[0];if(!f)return;try{set('image_url',await uploadPhoto(f))}catch(err){setError((err as Error).message)}}}/></label><label>Image description (alt text)<input value={form.image_alt||''} onChange={e=>set('image_alt',e.target.value)}/></label><div className="ae-room-highlight-control"><span>Highlight room</span><button type="button" role="switch" aria-label="Highlight room" aria-checked={form.image_layout==='large'} className={'ae-gallery-toggle'+(form.image_layout==='large'?' on':'')} onClick={()=>set('image_layout',form.image_layout==='large'?'regular':'large')}><span/></button></div>{error&&<p className="error">{error}</p>}<div className="drawer-footer editor-sticky-footer"><button type="button" className="outline" onClick={close}>Close</button><button className="primary" disabled={busy}>{busy?'Saving…':'Save room'}</button></div></form></div></div>}
function Support({go}:{go:(s:string)=>void}){return <main className="wrap support-page"><span className="eyebrow">STUDENT SUPPORT</span><h1>Need help finding your accommodation?</h1><p>Open a property to send your enquiry directly to the Accom team. If you have an account, you can track its progress in your student portal.</p><div className="quick-actions"><button className="primary" onClick={()=>go('/')}>Explore accommodation</button><button className="outline" onClick={()=>go('/student')}>My student portal</button></div></main>}
function VerifyEmailPage({go}:{go:(s:string)=>void}){const [text,setText]=useState('Checking verification…');useEffect(()=>{const code=new URLSearchParams(window.location.search).get('token');if(!code){setText('Verification token missing.');return}api('/api/auth/verify-email',{method:'POST',body:JSON.stringify({token:code})}).then(()=>setText('Your email is verified. You can now sign in.')).catch(e=>setText(e.message))},[]);return <main className="wrap support-page"><h1>Email verification</h1><p>{text}</p><button className="primary" onClick={()=>go('/login')}>Go to sign in</button></main>}
export default function App(){const [path,setPath]=useState(readPath),[user,setUser]=useState<User|null>(null),[ready,setReady]=useState(false);const go=(next:string)=>{if(next.startsWith('/property/')||next==='/listings'||next.startsWith('/listings/')){window.location.assign(next);return}history.pushState({},'',next);setPath(next);window.scrollTo({top:0,behavior:'instant'})};const logout=()=>{token='';sessionStorage.removeItem('accom_token');setUser(null);go('/login')};useEffect(()=>{const pop=()=>setPath(readPath());window.addEventListener('popstate',pop);if(token)api<User>('/api/me').then(setUser).catch(()=>{token='';sessionStorage.removeItem('accom_token')}).finally(()=>setReady(true));else setReady(true);return()=>window.removeEventListener('popstate',pop)},[]);useEffect(()=>{
  if(!ready)return
  if(path==='/admin'&&(!user||user.role==='student')){
    history.replaceState({},'', '/login')
    setPath('/login')
  }
},[ready,path,user?.role])
useEffect(()=>{
  if(!ready || !user || path!=='/login')return;
  const destination=user.role==='student'?'/student':'/admin';
  history.replaceState({},'',destination);
  setPath(destination);
},[ready,path,user?.role]);
if(!ready)return <div className="loading">Opening Accom…</div>;
const routedPath=path==='/admin'&&(!user||user.role==='student')?'/login':path;
const inAdmin=routedPath==='/admin';return <>{!inAdmin&&<Header go={go} user={user} logout={logout} hideExplore={routedPath==='/login'||routedPath==='/register'}/>}<>{routedPath.startsWith('/property/')?<Listing slug={decodeURIComponent(routedPath.split('/')[2]||'')} go={go} user={user}/>:(routedPath==='/login'||routedPath==='/register')?<Auth key={path} go={go} setUser={setUser} registration={routedPath==='/register'}/>:routedPath==='/student'?<Student go={go} user={user}/>:inAdmin?<Admin go={go} user={user}/>:routedPath==='/help'?<Support go={go}/>:routedPath==='/verify-email'?<VerifyEmailPage go={go}/>:<Directory go={go} user={user}/>}</>{!inAdmin&&<footer className="site-footer"><div className="wrap"><Logo/><span>Student accommodation, made simpler.</span><span>© {new Date().getFullYear()} Accom by Emlen</span></div></footer>}</>}

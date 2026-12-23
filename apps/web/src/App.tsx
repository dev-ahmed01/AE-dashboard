import {useEffect,useMemo,useRef,useState} from 'react'
import {ArrowRight,ArrowUpRight,Plus,Check,ChevronDown,ChevronLeft,ChevronRight,Compass,Heart,Home,Image as ImageIcon,LayoutDashboard,MapPin,Menu,Search,ShieldCheck,SlidersHorizontal,Sparkles,Users,Wallet,Upload,X} from 'lucide-react'
import {Archive,Building2,FileText,Globe,LayoutTemplate,LogOut,Eye,EyeOff,Layers,Download,GripVertical,ArrowUp,ArrowDown,Copy,Trash2} from 'lucide-react'
import RepeatableField from './RepeatableField'
import StudentDashboard from './StudentDashboard'
import IconPicker,{amenityRows,amenityDefaults,highlightIcon,landmarkIcon,type AmenityRecord} from './listing-icons'
import AddPageWorkspace from './AddPageWorkspace'
import BulkListingWorkspace from './BulkListingWorkspace'
import LegalWorkspace,{PublicLegal} from './LegalWorkspace'
import GeneralEnquiriesPanel from './GeneralEnquiries'
import {type VisualStyles} from './VisualLayerPanel'
import {type CustomLayer} from './CustomCanvasPanel'
import TenancyEditor,{type Tenancy} from './TenancyEditor'

type Room={id:number;property_id:number;name:string;room_type:string;details:string;size_sqm:number|null;kitchen:string;bathroom:string;price:number|null;currency:string;price_period:string;available_from:string|null;availability:string;rate_checked_at:string|null;source_url:string;image_url:string;image_alt?:string;image_layout?:'regular'|'large';edit_version:number;active:boolean;tenancies?:Tenancy[]}
type Pair={question:string;answer:string;popup?:string}
type Landmark={name:string;detail:string;category?:string;icon?:string;directions_url?:string;distance?:number|null;commute_mode?:string;commute_minutes?:number|null;commute_checked_at?:string|null;commute_source_url?:string}
type Media={url:string;alt:string;category?:string;layout?:'regular'|'large'}
const AMENITY_CATALOG:Record<string,Record<string,string[]>>={
 special:{'Study & productivity':['Study spaces','Study rooms','Private study rooms','Coworking space','Meeting rooms'],'Fitness & recreation':['On-site gym','Gym','Fitness studio','Sauna','Ice baths','Yoga & movement classes','Sports courts','Outdoor table tennis','Wild spa'],'Entertainment & social life':['Cinema room','Games & social spaces','Games room','TV lounge','Resident events','Social events','Music room'],'Outdoor spaces':['Outdoor games','Terrace / Sky lounge','Roof terrace','Terrace courtyard','Courtyard','Garden','Outdoor seating','Car parking'],'Food & shared facilities':['Kitchen cleaning','Common kitchen','Breakfast']},
 bills:{'Internet':['Wi-Fi','High-speed internet'],'Utilities':['Electricity','Heating','Water','Gas'],'Insurance':['Contents insurance'],'Bills included':['Council tax','Room maintenance','24/7 concierge','All utility bills']},
 common:{'Everyday facilities':['On-site laundry','Secure bike storage','Laundry','Bike storage','Cycle storage','Lift','Parking','Vending machine','Vending machines'],'Safety & security':['CCTV','Secure entry','24/7 security','Fob access'],'Resident services':['Courier handling','Reception & parcels','Residents’ app','Wellbeing support','On-site management','On-site maintenance','Reception','Parcel collection','Maintenance','On-site team'],'Shared community':['Communal kitchen','Common room / Lounge','Common room','On-site cafe','Coworking space','Event spaces','Meeting rooms','Regular events','Laundry facilities (paid)'],'Fitness & recreation':['Gym','Indoor games','Recording & podcast studio','Artist-in-residence programme'],'Study & internet':['Wi-Fi','Study area'],'Outdoor spaces':['Courtyard'],'Security':['CCTV','Fob access','24/7 security'],'House rules':['Pets not allowed']}
}
const LANDMARK_CATEGORIES=['Universities & education','Universities & colleges','Stations & transport','Shopping & groceries','Health & wellbeing','Supermarkets & shopping','Restaurants & cafes','Healthcare & pharmacies','Parks & recreation','Entertainment & leisure','Banks & ATMs','Other']
const roomFacilities=(category:string):{bathroom:string;kitchen:string}=>category==='Shared'?{bathroom:'Shared',kitchen:'Shared'}:category==='Studio'||category==='Apartment'?{bathroom:'Private',kitchen:'Private'}:{bathroom:'Private',kitchen:'Shared'}
const GALLERY_CATEGORIES=['Amenities','En suites','Studios','Flat','Exterior','Videos']
const galleryCategory=(category?:string)=>GALLERY_CATEGORIES.includes(category||'')?category!:['Rooms','Private rooms','Bathrooms','Kitchen'].includes(category||'')?'En suites':'Amenities'
function singleHighlight(photos:Media[]):Media[]{let found=false;return photos.map(photo=>{const large=photo.layout==='large'&&!found;if(large)found=true;return {...photo,layout:large?'large':'regular'}})}
type MasterField={key:string;section:string;kind:'text'|'textarea'|'cta_label'|'cta_link'|'image'|'image_alt';label:string;group:string;value:string}
type MasterSection={id:string;title:string;fields:MasterField[]}
type Property={id:number;name:string;slug:string;city:string;country:string;address:string;postcode:string;university:string;description:string;gallery:Media[];content_overrides?:Record<string,string>;visual_styles?:VisualStyles;custom_layers?:CustomLayer[];published_version?:number|null;has_unpublished_changes?:boolean;published:boolean;archived:boolean;is_demo?:boolean;edit_version:number;price_note?:string;verified_at:string|null;from_price:number|null;currency:string;price_period:string;highlights?:string[];highlight_descriptions?:string[];amenities?:string[];policies?:Pair[];payment_policies?:Pair[];ambassadors?:Ambassador[];section_order?:string[];faq?:Pair[];landmarks?:Landmark[];floorplans?:Media[];tour_url?:string;offers?:Offer[];reviews?:{name:string;quote:string;source_url:string}[];review_source_url?:string;review_score?:number|null;review_count?:number|null;seo_title?:string;meta_description?:string;noindex?:boolean;nofollow?:boolean;noarchive?:boolean;noimageindex?:boolean;nosnippet?:boolean;static_sections?:string[];canonical_override?:string;rooms?:Room[]}
type User={id:number;name:string;email:string;role:string}
type LoginResult={token:string;user:User}
type Enquiry={id:number;property:string;property_id:number;room_id:number|null;name:string;email:string;phone:string;university:string;move_in_date:string|null;message:string;status:string;assigned_to_id:number|null;created_at:string}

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
function Auth({go,setUser,registration=false,embedded=false}:{go:(s:string)=>void;setUser:(u:User)=>void;registration?:boolean;embedded?:boolean}){
 const [register,setRegister]=useState(registration),[showPassword,setShowPassword]=useState(false),[forgot,setForgot]=useState(false)
 const [identifier,setIdentifier]=useState(''),[name,setName]=useState(''),[email,setEmail]=useState(''),[info,setInfo]=useState(''),[password,setPassword]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const parentOrigin='https://skillsalazar.com'
 useEffect(()=>{
  if(!embedded)return
  const card=document.querySelector('.ac-modal-card')
  if(!card)return
  const size=()=>window.parent.postMessage({type:'accom-account-height',height:Math.ceil(card.getBoundingClientRect().height)},parentOrigin)
  let active=true
  const observer=new ResizeObserver(size)
  // Measure after font layout, avoiding a second visible opening size.
  card.getBoundingClientRect()
  void document.fonts.ready.then(()=>{if(active){observer.observe(card);size()}})
  const escape=(event:KeyboardEvent)=>{if(event.key==='Escape')window.parent.postMessage({type:'accom-account-close'},parentOrigin)}
  window.addEventListener('keydown',escape)
  return()=>{active=false;observer.disconnect();window.removeEventListener('keydown',escape)}
 },[embedded])
 const switchMode=(next:boolean)=>{setError('');setInfo('');setPassword('');setShowPassword(false);setForgot(false);setRegister(next);if(!embedded)go(next?'/register':'/login')}
 const close=()=>{if(embedded){window.parent.postMessage({type:'accom-account-close'},parentOrigin)}else window.location.assign(parentOrigin+'/')}
 const submit=async(e:React.FormEvent)=>{e.preventDefault();if(forgot||busy)return;if(!register&&/^\+?[\d\s()-]{7,}$/.test(identifier.trim())){setError('Phone sign-in is not available yet. Use your email or username.');return}setBusy(true);setError('');setInfo('');try{
  const result=await api<LoginResult&{verification_required?:boolean;message?:string}>(register?'/api/auth/register':'/api/auth/login',{method:'POST',body:JSON.stringify(register?{name:name.trim(),email:email.trim(),password}:{identifier:identifier.trim(),password})})
  if(result.verification_required){setInfo(result.message||'Check your email to verify your account.');setPassword('');return}
  token=result.token;sessionStorage.setItem('accom_token',token);setUser(result.user)
  const destination=result.user.role==='student'?'/student':'/admin'
  if(embedded){window.parent.postMessage({type:'accom-account-signed-in',destination},parentOrigin)}else go(destination)
 }catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <main className={'ac-modal-page'+(embedded?' ac-modal-embedded':'')}><section className={'ac-modal-card'+(register?' ac-modal-register':'')} aria-labelledby="ac-modal-title">
 <header className="ac-modal-header"><h1 id="ac-modal-title">{forgot?'Reset password':register?'Create your account':'Log in or sign up'}</h1><button type="button" className="ac-modal-close" aria-label="Close account dialog" onClick={close}><X size={20}/></button></header>
 {forgot?<div className="ac-modal-recovery"><p>Password recovery is not available yet. Contact Accom support for assistance with your existing account.</p><button type="button" className="ac-modal-link" onClick={()=>setForgot(false)}>Back to login</button></div>:register?<form className="auth-form ac-modal-form ac-modal-signup" onSubmit={submit} aria-busy={busy}><label><span className="ac-modal-sr">Full name</span><input required minLength={2} maxLength={150} autoComplete="name" value={name} onChange={e=>setName(e.target.value)} placeholder="Enter full name"/></label><label><span className="ac-modal-sr">Email address</span><input required type="email" maxLength={250} autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)} placeholder="Enter email address"/></label><label><span className="ac-modal-sr">Password</span><div className="ac-modal-password"><input required minLength={8} maxLength={128} type={showPassword?'text':'password'} autoComplete="new-password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Create password" aria-describedby={password.length>0&&password.length<8?"ac-signup-password-help":undefined} aria-invalid={password.length>0&&password.length<8}/><button type="button" aria-label={showPassword?'Hide password':'Show password'} aria-pressed={showPassword} onClick={()=>setShowPassword(v=>!v)}>{showPassword?<EyeOff size={18}/>:<Eye size={18}/>}</button></div>{password.length>0&&password.length<8&&<small id="ac-signup-password-help" role="status">At least 8 characters</small>}</label>{error&&<p className="ac-modal-error" role="alert">{error}</p>}{info&&<p className="ac-modal-info" role="status">{info}</p>}<button type="submit" className="primary ac-modal-primary" disabled={busy}>{busy?'Creating account…':'Create account'}</button></form>:<form className="auth-form ac-modal-form" onSubmit={submit} aria-busy={busy}><label><span className="ac-modal-sr">Email or phone number</span><input required type="text" autoComplete="username" value={identifier} onChange={e=>setIdentifier(e.target.value)} placeholder="Enter email or phone number" aria-describedby="ac-login-method"/></label><span id="ac-login-method" className="ac-modal-sr">Use your existing email or username. Phone sign-in is not available yet.</span><label><span className="ac-modal-sr">Password</span><div className="ac-modal-password"><input required type={showPassword?'text':'password'} autoComplete="current-password" value={password} onChange={e=>setPassword(e.target.value)} placeholder="Enter password"/><button type="button" aria-label={showPassword?'Hide password':'Show password'} aria-pressed={showPassword} onClick={()=>setShowPassword(v=>!v)}>{showPassword?<EyeOff size={19}/>:<Eye size={19}/>}</button></div></label><div className="ac-modal-forgot"><button type="button" onClick={()=>{setForgot(true);setPassword('');setError('')}}>Forgot password?</button></div>{error&&<p className="ac-modal-error" role="alert">{error}</p>}<button type="submit" className="primary ac-modal-primary" disabled={busy}>{busy?'Logging in…':'Log in'}</button></form>}
 {!forgot&&<><p className="ac-modal-switch">{register?'Already have an account?':"Don't have an account?"} <button type="button" onClick={()=>switchMode(!register)}>{register?'Log in':'Sign up'}</button></p>{register&&<><div className="ac-modal-divider"><span>or</span></div><div className="ac-modal-social"><button type="button" disabled title="Google sign-in is not available yet"><svg viewBox="0 0 48 48" width="20" height="20" aria-hidden="true"><path fill="#4285F4" d="M43.6 24.5c0-1.4-.1-2.8-.4-4.1H24v7.8h11a9.4 9.4 0 0 1-4.1 6.2v5h6.6c3.9-3.6 6.1-8.9 6.1-14.9Z"/><path fill="#34A853" d="M24 44c5.5 0 10.1-1.8 13.5-4.6l-6.6-5c-1.8 1.2-4.2 1.9-6.9 1.9-5.3 0-9.9-3.6-11.5-8.4H5.7v5.2A20.4 20.4 0 0 0 24 44Z"/><path fill="#FBBC05" d="M12.5 27.9a12 12 0 0 1 0-7.8v-5.2H5.7a20 20 0 0 0 0 18.2Z"/><path fill="#EA4335" d="M24 11.7c3 0 5.7 1 7.8 3.1l5.8-5.8A19.4 19.4 0 0 0 24 4 20.4 20.4 0 0 0 5.7 14.9l6.8 5.2c1.6-4.8 6.2-8.4 11.5-8.4Z"/></svg>Continue with Google</button><button type="button" disabled title="Apple sign-in is not available yet"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M16.4 5.2c.8-1 1.2-2.1 1.1-3.2-1.1.1-2.4.7-3.2 1.6-.7.8-1.2 1.9-1.1 3 .9.1 2.3-.5 3.2-1.4ZM19.4 13.1c0-2.5 2-3.7 2.1-3.8-1.1-1.7-3-1.9-3.7-1.9-1.6-.2-3.1.9-3.9.9-.8 0-2-.9-3.4-.9-1.7 0-3.3 1-4.2 2.5-1.8 3.1-.5 7.7 1.3 10.2.9 1.2 1.9 2.5 3.2 2.4 1.3-.1 1.8-.9 3.4-.9 1.5 0 2 .9 3.4.8 1.4 0 2.3-1.2 3.2-2.4 1-1.4 1.4-2.7 1.5-2.8-.1 0-2.9-1.1-2.9-4.1Z"/></svg>Continue with Apple</button></div></>}</>}
 </section></main>
}
function Student({go,user,logout}:{go:(s:string)=>void;user:User|null;logout:()=>void}){if(!user)return <div className="wrap empty-state"><h2>Your student journey starts here.</h2><button className="primary" onClick={()=>go('/login')}>Sign in or register</button></div>;if(user.role!=='student')return <div className="wrap empty-state"><h2>Student-only area</h2><button onClick={()=>go('/admin')} className="outline">Go to dashboard</button></div>;return <StudentDashboard key={user.id} user={user} request={api} logout={logout}/>}
type ProjectPage={file:string;route:string;type:string;headings:string[];cta_labels:string[];image_references:string[];fields:{kind:string;tag?:string;value:string}[];renderable_html:boolean;requires_build:boolean}
type ProjectInspection={filename:string;framework:string;pages:ProjectPage[];source_files:number;total_fields:number;renderable_pages:number;recommended_build_command:string;message:string}
type AccomTemplate={id:number;name:string;approved:boolean;retired?:boolean;revision:string;sections:{id:string;name:string;order:number}[];fields:{key:string;section_id:string;label:string;kind:string;tag?:string;default:string;mode:'page'|'static'}[]}
type Editorial={id:number;kind:'editorial';page_module:'category'|'solution';template_id:number;title:string;slug:string;values:Record<string,string>;seo_title:string;meta_description:string;noindex:boolean;published:boolean;archived:boolean;edit_version:number;published_version?:number|null;has_unpublished_changes?:boolean}
function Admin({go,user}:{go:(s:string)=>void;user:User|null}){
 const [tab,setTab]=useState<'All Pages'|'Add Page'|'Edit Template'>('All Pages')
 const [module,setModule]=useState<'Category'|'Solution'|'Property'|'Templates'|'Saved Drafts'|'Published'|'Archived'|'SEO'|'Media Library'|'Shared Content'|'Legal'>('Property')
 const moduleTitle=module==='Property'?'Property':module==='Solution'?'Home':module==='Category'?'Archive Listing':module
 const [sidebarOpen,setSidebarOpen]=useState(false)
 const [legalDirty,setLegalDirty]=useState(false)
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
 const [bulkMode,setBulkMode]=useState(false)
 const [cityFilter,setCityFilter]=useState('')
 useEffect(()=>{if(module==='Property'&&tab==='Add Page')setPageTemplate('native-property')},[module,tab])
 useEffect(()=>{
  setAddTemplatePreview('');if(!pageTemplate||pageTemplate==='native-property')return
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
 const navigateModule=(next:typeof module)=>{if(module==='Legal'&&next!=='Legal'&&legalDirty&&!window.confirm('Discard unsaved policy changes?'))return;setBulkMode(false);setCityFilter('');setSelectedRows([]);setModule(next);setSidebarOpen(false);setError('');setNotice('');setSearch('');setSelectedTemplate(null);setPreviewHTML('');setFilter(next==='Saved Drafts'?'Draft':next==='Published'?'Published':next==='Archived'?'Archived':'All');setTab(next==='Templates'?'Edit Template':'All Pages');setPageTitle('');setPageTemplate('')}
 const startEdit=(p:Property)=>{setEditing(p);setCreating(false)}
 const finishRoomManager=async(saved:boolean)=>{const id=roomParent?.id;if(saved)setNotice('Room changes saved');if(returnToEditor&&id&&saved){try{const fresh=await api<Property[]>('/api/admin/properties');setProperties(fresh);const property=fresh.find(p=>p.id===id);if(property)setEditing(property)}catch(e){report(e)}}else if(saved)await refresh();setRoomParent(null);setReturnToEditor(false)}
 const create=async()=>{
  if(pageTitle.trim().length<3){setError('Enter a page name of at least 3 characters.');return}
  if(module!=='Property'&&(!pageTemplate||pageTemplate==='native-property')){setError('Choose an approved template.');return}
  if(module==='Property'){
   await action(async()=>{
    const created=await api<Property>('/api/admin/properties/draft',{method:'POST',body:JSON.stringify({name:pageTitle.trim(),use_listing2_template:false,clean_start:true})})
    setEditing(created);setCreating(false);setTab('All Pages');setPageTitle('')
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
  <aside inert={!!(editing||creating)} className={"category-sidebar"+(sidebarOpen?" ae-sidebar-open":"")}><div className="category-sidebar-brand"><Logo/></div><nav aria-label="Admin navigation" className="ae-admin-nav">{([{name:"Property",icon:Building2},{name:"Category",icon:Layers},{name:"Legal",icon:FileText}] as {name:typeof module;icon:typeof Layers}[]).map(item=><button type="button" key={item.name} className={"category-sidebar-item"+(module===item.name?" active":"")} aria-current={module===item.name?"page":undefined} onClick={()=>navigateModule(item.name)}><item.icon size={17}/>{item.name==="Property"?"Property":item.name==="Legal"?"Legal":"Archive Listing"}<ChevronRight size={15} className="ae-nav-chevron"/></button>)}</nav><div className="category-sidebar-spacer"/><button className="category-exit" onClick={()=>{token='';sessionStorage.removeItem('accom_token');window.location.href='/login'}}><LogOut size={16}/> Sign out</button></aside>
  <div className="category-content" inert={!!(editing||creating)}><div className="category-heading"><div className="ae-heading-title"><button type="button" className="ae-menu-toggle" aria-label="Toggle navigation" aria-expanded={sidebarOpen} onClick={()=>setSidebarOpen(v=>!v)}><Menu size={22}/></button><h1 className="ae-module-title">{moduleTitle}</h1></div><div className="category-heading-actions"><button className="ae-password-link" onClick={()=>{setPasswordError('');setCurrentPassword('');setNewPassword('');setConfirmPassword('');setPasswordOpen(true)}}>Change password</button><span className="signed-user">{user.role}</span><span className="ae-user-avatar" aria-label={user.name}>{user.email[0].toUpperCase()}</span></div></div>
  {module==='Category'&&<div className="ae-catalogue-shortcut"><a className="outline" href="/listings" target="_blank" rel="noopener noreferrer">View published listings <ArrowUpRight size={15}/></a></div>}
  {(module==='Category'||module==='Solution'||module==='Property')&&<nav className="category-tabs" role="tablist" aria-label={moduleTitle+' tabs'}>{(['All Pages','Add Page',...(user.role==='admin'?['Edit Template' as const]:[])] as typeof tab[]).map(t=><button key={t} type="button" className={tab===t?'active':''} aria-selected={tab===t} role="tab" onClick={()=>{setTab(t);setError('');setNotice('')}}>{module==='Property'?(t==='All Pages'?'All Properties':t==='Add Page'?'Add Property':t):t}</button>)}</nav>}
    {error&&<div className="error admin-message" role="alert">{error}<button onClick={()=>setError('')} aria-label="Dismiss error">×</button></div>}
  {notice&&<div className="notice admin-message" role="status">{notice}<button onClick={()=>setNotice('')} aria-label="Dismiss message">×</button></div>}
  {module==='Legal'&&<LegalWorkspace request={api} isAdmin={user.role==='admin'} onDirtyChange={setLegalDirty}/>}
  {tab==='All Pages'&&module!=='Legal'&&module!=='Media Library'&&module!=='Shared Content'&&module!=='SEO'&&<>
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
  {tab==='Add Page'&&module==='Property'&&bulkMode&&<BulkListingWorkspace sources={properties.filter(p=>!p.archived).map(p=>({id:p.id,name:p.name,city:p.city}))} request={(payload)=>api('/api/admin/properties/bulk-draft',{method:'POST',body:JSON.stringify(payload)})} canRollback={user.role==='admin'} inventoryProviders={()=>api('/api/admin/inventory-updates/providers')} inventoryTemplate={async(provider,offset,limit)=>{const res=await fetch('/api/admin/inventory-updates/template?provider_id='+encodeURIComponent(provider)+'&offset='+offset+'&limit='+limit,{headers:{Authorization:'Bearer '+token}});if(!res.ok)throw new Error((await res.json().catch(()=>({detail:'Could not export inventory'}))).detail||'Could not export inventory');return res.blob()}} inventoryRequest={payload=>api('/api/admin/inventory-updates/workbook',{method:'POST',body:payload})} inventoryHistory={()=>api('/api/admin/inventory-updates')} inventoryReceipt={id=>api('/api/admin/inventory-updates/'+encodeURIComponent(id))} onInventoryComplete={async count=>{await refresh();setBulkMode(false);setTab('All Pages');setFilter('All');setSearch('');setCityFilter('');setNotice(count+' properties updated. Review and publish approved inventory changes.')}} workbookRollback={id=>api('/api/admin/listing-imports/'+encodeURIComponent(id)+'/rollback',{method:'POST'})} workbookRequest={payload=>api('/api/admin/listing-imports/workbook',{method:'POST',body:payload})} workbookTemplate={async()=>{const res=await fetch('/api/admin/listing-imports/template',{headers:{Authorization:'Bearer '+token}});if(!res.ok)throw new Error('Could not download workbook template');return res.blob()}} workbookHistory={()=>api('/api/admin/listing-imports')} workbookReceipt={id=>api('/api/admin/listing-imports/'+encodeURIComponent(id))} onComplete={async count=>{await refresh();setBulkMode(false);setTab('All Pages');setFilter('Draft');setSearch('');setCityFilter('');setNotice(count+' independent listing drafts created.')}}/>}
  {tab==='Add Page'&&!(module==='Property'&&bulkMode)&&(()=>{const choices=module==='Property'?[{id:-1,name:'Property Page',category:'Property Page',sections:[{id:'gallery',name:'Photo gallery'},{id:'top',name:'Property details'},{id:'overview',name:'About property'},{id:'offers',name:'Offers'},{id:'amenities',name:'Amenities & bills'},{id:'location',name:'Location & landmarks'},{id:'rooms',name:'Rooms & tenancy plans'},{id:'rules',name:'House rules'},{id:'payments',name:'Payments & fees'},{id:'faqs',name:'FAQs'}]}]:templates.filter(t=>t.approved&&!t.retired).map(t=>({...t,category:moduleTitle}));const selectedId=module==='Property'?-1:pageTemplate==='native-property'?-1:pageTemplate?Number(pageTemplate):null;return <AddPageWorkspace propertyMode={module==='Property'} name={pageTitle} selectedId={selectedId} templates={choices} selected={choices.find(t=>t.id===selectedId)||null} previewHtml={addTemplatePreview} busy={busy} isAdmin={user.role==='admin'} onNameChange={setPageTitle} onSelect={id=>setPageTemplate(id===-1?'native-property':id===null?'':String(id))} onSubmit={()=>void create()} onCancel={()=>{setPageTitle('');setPageTemplate('');setTab('All Pages')}} onUpload={()=>setTab('Edit Template')}/>})()}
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
  {module==='Category'&&tab==='All Pages'&&<GeneralEnquiriesPanel request={api}/>}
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
type FactField={key:string;label:string;options?:string[];number?:boolean;time?:boolean;max?:number;min?:number;step?:number;toggle?:boolean;digits?:number;year?:boolean}
const propertyFields:FactField[]=[{key:'year',label:'Built in',digits:4,year:true},{key:'highest_floor',label:'Highest floor',digits:3},{key:'total_rooms',label:'Total rooms',digits:3},{key:'pets',label:'Pets',toggle:true}]
const LEGACY_POLICY_FIELDS={rules:[['check_out','Check-out time'],['cctv','CCTV'],['staff','Guard / staff']],payments:[['key_charge','Replacement access key'],['lockout_charge','Lockout charge'],['laundry_charge','Laundry charge'],['insurance','Insurance'],['bills','Bills'],['deposit','Security deposit'],['instalments','Instalments'],['payment_methods','Mode of payment'],['additional_fees','Additional fees']]} as const
function policyRows(kind:keyof typeof LEGACY_POLICY_FIELDS,facts:FactMap,items:Pair[]):Pair[]{
 return [...LEGACY_POLICY_FIELDS[kind].filter(([key])=>Boolean(facts[key])).map(([key,label])=>({question:label,answer:String(facts[key]),popup:''})),...items]
}
function YearInput({label,value,onChange}:{label:string;value:FactValue|undefined;onChange:(value:FactValue)=>void}){
 const [draft,setDraft]=useState(String(value??''))
 useEffect(()=>setDraft(String(value??'')),[value])
 const valid=(raw:string)=>/^(?:1[6-9][0-9]{2}|20[0-9]{2}|2100)$/.test(raw)
 const invalid=draft!==''&&!valid(draft)
 return <><input type="text" inputMode="numeric" aria-label={label} maxLength={4} placeholder="YYYY" value={draft} aria-invalid={invalid} onChange={e=>{const raw=e.target.value.replace(/[^0-9]/g,'').slice(0,4);setDraft(raw);if(!raw||valid(raw))onChange(raw?Number(raw):null)}} onBlur={()=>{if(invalid)setDraft(String(value??''))}}/></>
}
function ThreeDigitInput({label,value,onChange,padded=false}:{label:string;value:number|null;onChange:(value:number|null)=>void;padded?:boolean}){
 const [focused,setFocused]=useState(false)
 const [raw,setRaw]=useState(String(value??''))
 const display=value===null?'':padded?String(value).padStart(3,'0'):String(value)
 return <input type="text" inputMode="numeric" aria-label={label} maxLength={3} placeholder={padded?'000':undefined} value={focused?raw:display} onFocus={()=>{setRaw(display);setFocused(true)}} onBlur={()=>setFocused(false)} onChange={e=>{const digits=e.target.value.replace(/[^0-9]/g,'').slice(0,3);setRaw(digits);onChange(digits===''?null:Number(digits))}}/>
}
function FactFields({fields,value,onChange}:{fields:FactField[];value:FactMap;onChange:(key:string,value:FactValue)=>void}){return <div className="form-grid ae-fact-fields">{fields.map(f=><label key={f.key}>{f.label}{f.toggle?<div className="ae-inline-visibility"><span>{value[f.key]==='Yes'?'Allowed':'Not allowed'}</span><button type="button" role="switch" aria-label={f.label} aria-checked={value[f.key]==='Yes'} className={'ae-gallery-toggle'+(value[f.key]==='Yes'?' on':'')} onClick={()=>onChange(f.key,value[f.key]==='Yes'?'No':'Yes')}><span/></button></div>:f.options?<select value={String(value[f.key]??'')} onChange={e=>onChange(f.key,e.target.value)}><option value="">Select</option>{f.options.map(o=><option key={o}>{o}</option>)}</select>:f.time?<><input type="time" aria-label={f.label} step={60} value={typeof value[f.key]==='string'&&/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(String(value[f.key]))?String(value[f.key]):''} onChange={e=>onChange(f.key,e.target.value)}/>{value[f.key]&&!/^(?:[01]\d|2[0-3]):[0-5]\d$/.test(String(value[f.key]))&&<small>Previously saved: {String(value[f.key])}. Choose a time or <button type="button" className="outline tiny" onClick={()=>onChange(f.key,'')}>Clear</button>.</small>}</>:f.year?<YearInput label={f.label} value={value[f.key]} onChange={v=>onChange(f.key,v)}/>:f.digits?<ThreeDigitInput label={f.label} value={typeof value[f.key]==='number'?value[f.key] as number:null} onChange={v=>onChange(f.key,v)} padded/>:<input type={f.number?'number':'text'} min={f.number?(f.min??0):undefined} max={f.max} step={f.step??1} maxLength={120} value={value[f.key]??''} onChange={e=>onChange(f.key,f.number?(e.target.value===''?null:Number(e.target.value)):e.target.value)}/>}</label>)}</div>}
const roomProfile=(p:Property,id?:number):FactMap=>{try{return JSON.parse(p.content_overrides?.['rooms.facts']||'{}')[String(id)]||{}}catch{return {}}}
function savedAmenityRows(raw?:string):AmenityRecord[]{try{const rows=JSON.parse(raw||'[]');return Array.isArray(rows)?rows.filter((r):r is AmenityRecord=>r&&typeof r.name==='string'&&typeof r.group==='string'&&['special','bills','common'].includes(r.category)&&typeof r.icon==='string'&&typeof r.popup_only==='boolean'):[]}catch{return []}}
const amenityKey=(name:string)=>name.trim().toLowerCase()
const PROPERTY_CURRENCIES:Record<string,string>={GBP:'£',EUR:'€',USD:'$',INR:'₹',AUD:'A$',CAD:'C$',NZD:'NZ$',AED:'AED',SGD:'S$'}
const currencySymbol=(code:FactValue|undefined)=>PROPERTY_CURRENCIES[String(code||'GBP')]||String(code||'GBP')
const BILL_KEYS:Record<string,string>={'wi-fi':'bill_wifi','electricity':'bill_electricity','heating':'bill_heating','water':'bill_water','contents insurance':'bill_insurance'}
function CustomPolicyList({title,items,onChange}:{title:string;items:Pair[];onChange:(items:Pair[])=>void}){
 return <RepeatableField<Pair> title={title} items={items} create={()=>({question:'',answer:'',popup:''})} onChange={onChange} describe={v=>v.question||'New policy'} render={(v,change)=><><label>Statement<input maxLength={240} value={v.question} onChange={e=>change({...v,question:e.target.value})}/></label><label>Solution<textarea rows={2} maxLength={3500} value={v.answer} onChange={e=>change({...v,answer:e.target.value})}/></label>{v.popup&&<label>Existing additional details (View more)<textarea rows={3} maxLength={3500} value={v.popup} onChange={e=>change({...v,popup:e.target.value})}/></label>}</>}/>
}
function AmenityTextList({title,value,onChange,itemLabel='Game name'}:{title:string;value:FactValue|undefined;onChange:(value:string)=>void;itemLabel?:string}){
 let rows:string[]=[];if(typeof value==='string'&&value){try{const parsed=JSON.parse(value);if(Array.isArray(parsed))rows=parsed.filter(v=>typeof v==='string');else rows=[value]}catch{rows=value.split('\n')}}
 return <RepeatableField<string> title={title} items={rows} create={()=>''} onChange={v=>onChange(JSON.stringify(v))} describe={(v,i)=>v||('Item '+(i+1))} render={(v,change)=><label>{itemLabel}<input maxLength={120} value={v} onChange={e=>change(e.target.value.replace(/[\r\n]/g,''))}/></label>}/>
}
const WORKBOOK_AMENITIES=[
 {category:'special',title:'Special Amenities',items:[['Terrace / Sky lounge','Outdoor spaces',['Terrace/Sky Lounge','Roof terrace']],['Kitchen cleaning','Food & shared facilities',[]],['Common kitchen','Food & shared facilities',['Communal kitchen']],['Cinema room','Entertainment & social life',[]],['Social events','Entertainment & social life',['Resident events']],['Breakfast','Food & shared facilities',[]]]},
 {category:'common',title:'Common Amenities',items:[['Study area','Study & internet',['Study spaces','Study rooms']],['Courier handling','Resident services',[]],['Cycle storage','Everyday facilities',['Bike storage','Secure bike storage']],['Vending machine','Everyday facilities',['Vending machines']],['Gym','Fitness & recreation',['On-site gym']],['Courtyard','Outdoor spaces',['Terrace courtyard']],['Common room','Shared community',['Common room / Lounge']]]}
] as const
type ExtraBill={name:string;amount:number|null}
function extraBills(raw:FactValue|undefined):ExtraBill[]{try{const rows=JSON.parse(String(raw||'[]'));return Array.isArray(rows)?rows.filter(v=>v&&typeof v.name==='string'&&(v.amount===null||typeof v.amount==='number')):[]}catch{return []}}
function MonthlyBillInput({label,currency,value,onChange}:{label:string;currency:string;value:number|null;onChange:(value:number|null)=>void}){
 return <div className="ae-monthly-bill"><ThreeDigitInput label={label} value={value} onChange={onChange}/><span className="ae-monthly-bill-unit" aria-label={currency+' per month'}>{currencySymbol(currency)} / month</span></div>
}
const WORKBOOK_BILLS=[['Wi-Fi','bill_wifi','Internet'],['Electricity','bill_electricity','Utilities'],['Heating','bill_heating','Utilities'],['Water','bill_water','Utilities'],['Contents insurance','bill_insurance','Insurance']] as const
function AmenityCatalogue({selected,remembered,onChange,facts,onFactChange,currency}:{selected:AmenityRecord[];remembered:AmenityRecord[];onChange:(rows:AmenityRecord[],meta:AmenityRecord[])=>void;facts:FactMap;onFactChange:(key:string,value:FactValue)=>void;currency:string}){
 const change=(name:string,category:string,group:string,aliases:readonly string[],enabled:boolean)=>{
  const keys=[name,...aliases].map(amenityKey)
  const next=selected.filter(r=>!keys.includes(amenityKey(r.name)))
  const prior=selected.find(r=>keys.includes(amenityKey(r.name)))||remembered.find(r=>keys.includes(amenityKey(r.name)))
  if(enabled)next.push({...amenityDefaults(name),...prior,name,category,group,popup_only:prior?.popup_only??false})
  const meta=new Map([...remembered,...next].map(r=>[amenityKey(r.name),r]))
  onChange(next,[...meta.values()])
 }
 return <div className="accom-fields-group">
 {WORKBOOK_AMENITIES.map(({category,title,items})=><section className="ae-amenity-editor" aria-label={title} key={category}><div className="repeater-heading"><strong>{title}</strong></div><div className="form-grid ae-amenity-switch-grid">{items.map(([name,group,aliases])=>{const keys=[name,...aliases].map(amenityKey),enabled=selected.some(r=>keys.includes(amenityKey(r.name)));return <div className="ae-amenity-switch-row" key={name}><span>{name}</span><button type="button" role="switch" aria-label={'Include '+name} aria-checked={enabled} className={'ae-gallery-toggle'+(enabled?' on':'')} onClick={()=>change(name,category,group,aliases,!enabled)}><span/></button></div>})}</div>
 {category==='special'?<><FactFields fields={[{key:'car_parking',label:'Car parking',options:['Not Available','Paid','Included']}]} value={facts} onChange={onFactChange}/><AmenityTextList title="Other special" itemLabel="Amenity name" value={facts.other_special} onChange={v=>onFactChange('other_special',v)}/><AmenityTextList title="Outdoor games" value={facts.outdoor_games} onChange={v=>onFactChange('outdoor_games',v)}/></>:<><div className="form-grid"><label>Laundry<MonthlyBillInput label="Laundry" currency={currency} value={typeof facts.laundry_monthly==='number'?facts.laundry_monthly:typeof facts.laundry_details==='string'&&/^\d{1,3}$/.test(facts.laundry_details)?Number(facts.laundry_details):null} onChange={v=>{onFactChange('laundry_details','');onFactChange('laundry_monthly',v)}}/></label></div><AmenityTextList title="Other common" itemLabel="Amenity name" value={facts.other_common} onChange={v=>onFactChange('other_common',v)}/><AmenityTextList title="Indoor games" value={facts.indoor_games} onChange={v=>onFactChange('indoor_games',v)}/></>}
 </section>)}
 <section className="ae-amenity-editor" aria-label="Bills Included"><div className="repeater-heading"><strong>Bills Included</strong></div><div className="form-grid ae-bills-grid">{WORKBOOK_BILLS.map(([name,key,group])=><label key={key}>{name}<MonthlyBillInput label={name+' value'} currency={currency} value={typeof facts[key]==='number'?facts[key]:null} onChange={v=>{change(name,'bills',group,name==='Wi-Fi'?['WiFi','High-speed internet']:[],v!==null);onFactChange(key,v)}}/></label>)}</div>
 <RepeatableField<ExtraBill> title="Other bills" items={extraBills(facts.additional_bills)} create={()=>({name:'',amount:null})} onChange={rows=>onFactChange('additional_bills',JSON.stringify(rows))} describe={v=>v.name||'New bill'} render={(v,update)=><div className="form-grid"><label>Bill name<input maxLength={120} value={v.name} onChange={e=>update({...v,name:e.target.value})}/></label><label>Monthly amount<MonthlyBillInput label="Monthly amount" currency={currency} value={v.amount} onChange={amount=>update({...v,amount})}/></label></div>}/></section>
 </div>
}
const STANDARD_OFFERS=[{key:'accom_cashback',label:'Accom by Emlen cashback',unit:'£'},{key:'property_cashback',label:'Property cashback',unit:'£'},{key:'group_discount',label:'Group discount',unit:'£'},{key:'internship_amount',label:'Student internship opportunities',unit:'£/month'}] as const
const standardKeys=STANDARD_OFFERS.map(o=>o.key)
type StandardOfferKey=typeof standardKeys[number]
function standardOrder(value:FactValue|undefined):StandardOfferKey[]{const keys=typeof value==='string'?value.split(','):[];return keys.length===4&&new Set(keys).size===4&&keys.every(k=>standardKeys.includes(k as StandardOfferKey))?keys as StandardOfferKey[]:[...standardKeys]}
function legacyStandardOffer(offer:Offer):{key:StandardOfferKey;amount:number}|null{
 const title=offer.title.trim()
 const key:StandardOfferKey|null=/^accomm? by emlen cashback(?:\s*\(|\s*£|$)/i.test(title)?'accom_cashback':/^property cashback(?:\s*\(|\s*£|$)/i.test(title)?'property_cashback':/^group discount(?:\s*\(|\s*£|$)/i.test(title)?'group_discount':/^(?:ae )?student internship(?:s| opportunities)?(?:\s*\(|\s*£|$)/i.test(title)?'internship_amount':null
 const m=(title+' '+offer.description).match(/(?:£|€|(?:A|C|NZ|S)?\$|₹|AED\s*)\s*([\d,]+(?:\.\d{1,2})?)/)
 if(!key||!m)return null
 const amount=Number(m[1].replaceAll(',',''));return Number.isFinite(amount)&&amount>=0&&amount<=100000?{key,amount}:null
}
function workbookOffers(facts:FactMap,offers:Offer[]):Offer[]{
 if(facts.offers_as_repeater==='Yes')return offers
 const standard=standardOrder(facts.offer_order).flatMap(key=>{const amount=facts[key];if(typeof amount!=='number')return [];const label=STANDARD_OFFERS.find(o=>o.key===key)!.label,highlight=currencySymbol(facts.currency)+amount+(key==='internship_amount'?'/month':'');return [{title:label,description:label+' '+highlight,highlight,icon:'tag'}]})
 return [...standard,...offers]
}
type FilterReadiness={available:number;eligible_candidates:number;publication:'published'|'draft';filters:{key:string;label:string;source:string;status:'available'|'not_confirmed'|'needs_structured_field';note:string}[];unmapped_amenities:string[]}
function FilterReadinessPanel({propertyId,version,dirty}:{propertyId?:number;version?:number;dirty:boolean}){
 const [data,setData]=useState<FilterReadiness|null>(null),[error,setError]=useState(''),[refresh,setRefresh]=useState(0)
 useEffect(()=>{if(!propertyId)return;let alive=true;setData(null);setError('');api<FilterReadiness>('/api/admin/properties/'+propertyId+'/filter-readiness').then(value=>{if(alive)setData(value)}).catch(()=>{if(alive)setError('Could not load filter readiness.')});return()=>{alive=false}},[propertyId,version,refresh])
 return <section className="accom-edit-card ae-facts-wide" aria-label="Automatic filter readiness"><header className="accom-edit-card-heading"><strong>Filter readiness</strong></header><div className="accom-edit-card-body"><p>Filters are derived automatically from saved property, room and tenancy information. No separate tags are needed.</p>{dirty&&<p>Unsaved changes are not included. Save the draft to refresh.</p>}{!propertyId?<p>Save the property to view its filter readiness.</p>:error?<><p role="alert">{error}</p><button type="button" className="outline tiny" onClick={()=>setRefresh(v=>v+1)}>Retry</button></>:!data?<p role="status">Checking saved information…</p>:<><div className="ae-derived-value"><span>Filter groups with at least one usable value</span><strong>{data.available} / {data.filters.length}</strong></div><p>{data.eligible_candidates} confirmed room / tenancy / booking candidates · {data.publication==='published'?'Published information':'Saved draft — publish to update public search'}</p><details><summary>View filter coverage</summary><div className="form-grid">{data.filters.map(f=><div key={f.key}><strong>{f.label}</strong><p>{f.status==='available'?'Available':f.status==='needs_structured_field'?'Not yet supported':'Not confirmed'}</p><small>{f.status==='needs_structured_field'?f.note:f.source}</small></div>)}</div></details>{data.unmapped_amenities.length>0&&<details><summary>Unrecognised amenity labels ({data.unmapped_amenities.length})</summary><p>These labels are retained in property content but are not classified automatically.</p>{data.unmapped_amenities.map(v=><p key={v}>{v}</p>)}</details>}<button type="button" className="outline tiny" onClick={()=>setRefresh(v=>v+1)}>Refresh readiness</button></>}</div></section>
}

function PropertyEditor({source,close,saved,editRoom,cities}:{cities:string[];source:Property|null;close:(next?:'Solution'|'Property'|'Category'|'Legal')=>void;saved:()=>void;editRoom:(room:Room|null,property:Property)=>void}){
 const originalTemplateName=source?.is_demo&&!source.published&&/^page\s+\d+$/i.test(source.name)&&source.gallery.some(p=>p.url.startsWith('/api/template-assets/listing2/'))?'iQ Kingston':source?.name||''
 const [form,setForm]=useState({...defaults,...(source||{}),name:originalTemplateName,gallery:singleHighlight(source?.gallery||[])})
 const roomRefreshVersion=useRef(source?.edit_version)
 useEffect(()=>{if(source&&roomRefreshVersion.current!==source.edit_version){roomRefreshVersion.current=source.edit_version;setForm({...defaults,...source,name:originalTemplateName,gallery:singleHighlight(source.gallery||[]),room_price_updates:[]})}},[source?.id,source?.edit_version])
 const [busy,setBusy]=useState(false),[error,setError]=useState('')
 const [errorSection,setErrorSection]=useState('top')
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
 const leaveEditor=(next:'Solution'|'Property'|'Category'|'Legal')=>{if(!dirty||window.confirm('Discard your unsaved changes?'))close(next)}
 const signOutEditor=()=>{if(dirty&&!window.confirm('Discard your unsaved changes and sign out?'))return;token='';sessionStorage.removeItem('accom_token');window.location.href='/login'}
 function set<K extends keyof typeof defaults>(key:K,value:(typeof defaults)[K]){commitForm({...formRef.current,[key]:value});setSaveNotice('')}
 const extraCopy=(key:string,value:string)=>set('content_overrides',{...formRef.current.content_overrides,[key]:value})
 const structured=readFacts(form.content_overrides['property.facts'])
 const showSectionError=(message:string)=>{const target=/\b(bill_|additional_bills|laundry_|other_special|other_common|outdoor_games|indoor_games|car_parking|amenities)/i.test(message)?'amenities':/\b(year|highest_floor|total_rooms|property name|pets|currency|distance_unit)/i.test(message)?'top':/\b(check_in|check_out|policies|cctv|staff)/i.test(message)?'rules':/\b(deposit|instalments|payment_methods|additional_fees)/i.test(message)?'payments':/\blandmarks\b/i.test(message)?'location':/\b(rooms|room_price_updates)\b/i.test(message)?'rooms':/\b(offers)\b/i.test(message)?'offers':/\b(faq)\b/i.test(message)?'faqs':/\b(gallery|upload)\b/i.test(message)?'gallery':activeSection;setErrorSection(target);setActiveSection(target);setError(message.replace(/content_overrides\s*\/\s*/g,'').replace(/\bhighest_floor\b/g,'Highest floor').replace(/\btotal_rooms\b/g,'Total rooms').replace(/\byear\b/g,'Built in').replace(/\bbill_heating\b/g,'Heating').replace(/\bbill_wifi\b/g,'Wi-Fi').replace(/\bbill_electricity\b/g,'Electricity').replace(/\bbill_water\b/g,'Water').replace(/\bbill_insurance\b/g,'Contents insurance').replace(/\blaundry_monthly\b/g,'Laundry'));requestAnimationFrame(()=>document.querySelector('#accom-section-panel-'+target+' [role=alert]')?.scrollIntoView({block:'nearest'}))}
 const setFact=(key:string,value:FactValue)=>{setError('');extraCopy('property.facts',JSON.stringify({...readFacts(formRef.current.content_overrides['property.facts']),[key]:value}))}
 const changePolicies=(kind:keyof typeof LEGACY_POLICY_FIELDS,rows:Pair[])=>{
  const current=formRef.current;const facts=readFacts(current.content_overrides['property.facts'])
  for(const [key] of LEGACY_POLICY_FIELDS[kind])delete facts[key]
  commitForm({...current,[kind==='rules'?'policies':'payment_policies']:rows,content_overrides:{...current.content_overrides,'property.facts':JSON.stringify(facts)}});setError('');setSaveNotice('')
 }
 const amenityItems=amenityRows(form.amenities,form.content_overrides['amenities.meta'])
 const changeAmenities=(rows:AmenityRecord[],meta:AmenityRecord[])=>{commitForm({...formRef.current,amenities:rows.map(r=>r.name),content_overrides:{...formRef.current.content_overrides,'amenities.meta':JSON.stringify(meta)}});setSaveNotice('')}
 const uploadGallery=async(files:File[],replaceIndex?:number)=>{
  if(!files.length||galleryUploading)return;
  setGalleryUploading(true);setError('');
  try{
   for(const file of files){
    try{
     const url=await uploadPhoto(file);
     const current=formRef.current;
     commitForm({...current,gallery:replaceIndex===undefined?[...current.gallery,{url,alt:'',category:'En suites',layout:'regular'}]:current.gallery.map((photo,i)=>i===replaceIndex?{...photo,url,alt:''}:photo)});
    }catch(err){showSectionError('Could not upload '+file.name+': '+(err as Error).message)}
   }
  }finally{setGalleryUploading(false)}
 }
 const updateGalleryPhoto=(index:number,patch:Partial<Media>)=>{
  const current=formRef.current;
  set('gallery',current.gallery.map((p,i)=>i===index?{...p,...patch}:patch.layout==='large'?{...p,layout:'regular'}:p))
 }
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
   showSectionError('Enter a property name of at least 3 characters before saving.')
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
  catch(err){showSectionError((err as Error).message);return null}finally{setBusy(false)}
 }
 const submit=async(e:React.FormEvent)=>{e.preventDefault();if(await persist())saved()}
 const openRoomManager=async(chosen:Room|null)=>{if(!source||busy||form.static_sections.includes('rooms'))return;setError('');const property=dirty?await persist():source;if(property)editRoom(chosen,property)}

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
 
 ]
 const ordered=['gallery','top',...(form.section_order.length?form.section_order:NATIVE_ORDER),...allSections.map(s=>s.id)]
 const sections=[...new Set(ordered)].flatMap(id=>{const section=allSections.find(x=>x.id===id);return section?[section]:[]}).map((section,i)=>({...section,index:String(i+1).padStart(2,'0')}))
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
  api<{sections:MasterSection[];template_sample:Record<string,unknown>|null;auto_prefill_template:boolean;listing2_sample:Record<string,unknown>|null;auto_prefill_listing2:boolean}>('/api/admin/properties/'+source.id+'/content-map?layout=listing2')
   .then(data=>{
    if(!alive)return
    if(data.auto_prefill_listing2 && data.listing2_sample)applyTemplateSample(data.listing2_sample)
   }).catch(e=>{if(alive)setError((e as Error).message)})
  return()=>{alive=false}
 },[source?.id])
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
    if(!response.ok){const detail=await response.json().catch(()=>null);throw new Error(typeof detail?.detail==='string'?detail.detail:'Could not render preview ('+response.status+').')}
    const html=await response.text()
    if(!cancelled){setPreviewHtml(html);setPreviewRenderedSignature(previewSignature)}
   }catch(err){if(!cancelled){setPreviewHtml('');setPreviewRenderedSignature('');setPreviewError((err as Error).message)}}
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
 const openLatestPreview=async()=>{if(!source?.id)return;setLatestPreviewOpen(true);setLatestPreviewHtml('');try{const response=await fetch('/api/admin/properties/'+source.id+'/latest-preview',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},body:JSON.stringify(omitEmptyRows(formRef.current))});if(!response.ok){const detail=await response.json().catch(()=>null);throw new Error(typeof detail?.detail==='string'?detail.detail:'Could not render Property Page ('+response.status+')')}setLatestPreviewHtml(await response.text())}catch(e){setLatestPreviewOpen(false);showSectionError((e as Error).message)}}
 const [exportingDraft,setExportingDraft]=useState(false)
 const downloadDraft=async()=>{if(!source?.id||exportingDraft)return;setExportingDraft(true);setPreviewError('');try{const response=await fetch('/api/admin/properties/'+source.id+'/latest-preview?standalone=true',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+token},body:JSON.stringify(omitEmptyRows(formRef.current))});if(!response.ok){const detail=await response.json().catch(()=>null);throw new Error(typeof detail?.detail==='string'?detail.detail:'Could not export listing HTML ('+response.status+')')}const html=await response.text();const url=URL.createObjectURL(new Blob([html],{type:"text/html;charset=utf-8"}));const link=document.createElement("a");link.href=url;link.download=(formRef.current.slug||"property-draft")+".html";document.body.appendChild(link);link.click();link.remove();window.setTimeout(()=>URL.revokeObjectURL(url),1000)}catch(e){showSectionError((e as Error).message)}finally{setExportingDraft(false)}}
 const previewWidth=previewMode==='desktop'?1280:previewMode==='tablet'?768:390
 
 return <div className="drawer-shade accom-editor-overlay" role="presentation">
  {latestPreviewOpen&&<div className="category-preview-overlay" role="dialog" aria-label="Property Page database preview"><div className="category-preview-bar"><div><strong>Property Page</strong></div><button type="button" className="outline tiny" onClick={()=>setLatestPreviewOpen(false)}>Close <X size={15}/></button></div>{latestPreviewHtml?<iframe className="category-preview-full" title="Database-connected Property Page" sandbox="allow-scripts allow-same-origin" srcDoc={latestPreviewHtml}/>:<p>Rendering property preview…</p>}</div>}
  <div className="accom-editor-shell" role="region" aria-label="Accom Listing page editor">
   <aside className={"category-sidebar accom-editor-site-sidebar"+(editorNavOpen?" ae-sidebar-open":"")} aria-label="Content manager navigation">
 <div className="category-sidebar-brand"><Logo/></div>
 <nav aria-label="Editor navigation" className="ae-admin-nav"><button className="category-sidebar-item active" type="button" aria-current="page" onClick={()=>leaveEditor('Property')}><Building2 size={17}/> Property <ChevronRight size={15} className="ae-nav-chevron"/></button><button className="category-sidebar-item" type="button" onClick={()=>leaveEditor('Category')}><Layers size={17}/> Archive Listing <ChevronRight size={15} className="ae-nav-chevron"/></button><button className="category-sidebar-item" type="button" onClick={()=>leaveEditor('Legal')}><FileText size={17}/> Legal <ChevronRight size={15} className="ae-nav-chevron"/></button></nav>
 <div className="category-sidebar-spacer"/><button type="button" className="category-exit" onClick={signOutEditor}><LogOut size={16}/> Sign out</button>
 </aside>
   <div className="accom-editor-main">
    <div className="accom-editor-content">
    <div className="drawer accom-page-editor">
   <header className="accom-editor-header">
    <div className="accom-editor-title">
     <div className="ae-editor-back-row"><button type="button" className="ae-editor-menu-toggle" aria-label="Toggle editor navigation" aria-expanded={editorNavOpen} onClick={()=>setEditorNavOpen(v=>!v)}><Menu size={19}/></button><button type="button" className="accom-editor-back" onClick={safeClose}><ChevronLeft size={15}/> Back to properties</button></div>
     <div className="accom-editor-title-line"><h1>{form.name||'Untitled accommodation'}</h1><span className="accom-editor-status">{source?.published?(source.has_unpublished_changes?'Published · Draft changes':'Published'):'Draft'}</span></div>

    </div>
    <div className="accom-editor-head-actions">
      <span className={'accom-editor-saving-state '+(dirty?'unsaved':'')}>{busy?'Saving…':dirty?'Unsaved changes':'Saved'}</span>

      <button type="button" className="outline" onClick={source?.id?openLatestPreview:openFullPreview} disabled={!source?.id&&!previewHtml}> <ImageIcon size={15}/> Preview</button><button type="button" className="outline" disabled={!source?.id||exportingDraft} onClick={downloadDraft}><Download size={15}/> {exportingDraft?"Exporting…":"HTML"}</button>
      <button type="submit" form="accom-property-edit-form" className="primary" disabled={busy||galleryUploading}><Check size={15}/>{busy?'Saving…':'Save draft'}</button>
    </div>
   </header>

   <form id="accom-property-edit-form" onSubmit={submit} className="drawer-form accom-editor-form">
    <div className="accom-editor-workspace">
     <div className="accom-editor-content-grid">
     <div className="accom-stacked-sections ae-side-section-grid" aria-label="Page content sections">
       {sections.map(item=>{
        const expanded=activeSection===item.id
        return <div className="ae-section-group-item" key={item.id} style={{'--section-row':Number(item.index)} as React.CSSProperties}><section className={'accom-stack-section '+(expanded?'expanded':'')} id={'accom-section-'+item.id} key={item.id} aria-label={item.title}>
         <button type="button" className="accom-stack-toggle" aria-expanded={expanded} aria-controls={'accom-section-panel-'+item.id} onClick={()=>{setActiveSection(item.id);if(!expanded&&window.matchMedia('(max-width:1100px)').matches)requestAnimationFrame(()=>document.querySelector('#accom-section-'+item.id+' > .accom-stack-toggle')?.scrollIntoView({block:'nearest',inline:'nearest'}))}}>
          <span className="accom-stack-index">{item.index}</span>
          <span className="accom-stack-heading"><strong>{item.title}</strong></span>
          <ChevronDown className="accom-stack-chevron" size={17}/>
         </button>
         {expanded&&<div className="accom-stack-expanded ae-side-section-panel" id={'accom-section-panel-'+item.id}><h2 className="ae-side-panel-title">{item.title}</h2>{error&&errorSection===item.id&&<p className="error accom-editor-inline-error" role="alert">{error}</p>}
 <div className="ae-section-preview-action"><button type="button" className="outline tiny" onClick={openSectionPreview}><Eye size={15}/> Preview section</button></div>
           {form.static_sections.includes(item.id)&&<p className="accom-section-static-note">This section is locked by the template. Ask an administrator if it needs changing.</p>}
           <fieldset className="accom-section-lock-fieldset" disabled={form.static_sections.includes(item.id)}><div className="accom-editor-fields-body">
       
       {activeSection==='top'&&<div className="accom-fields-group">
        <div className="form-grid">
          <label>Property name<input required minLength={3} value={form.name} onChange={e=>set('name',e.target.value)}/></label>
          <label>Address<input value={form.address} onChange={e=>set('address',e.target.value)}/></label>
          <label>City<input list="ae-existing-cities" value={form.city} onChange={e=>set('city',e.target.value)}/><datalist id="ae-existing-cities">{cities.map(city=><option key={city} value={city}/>)}</datalist></label>
          <label>Postcode<input value={form.postcode} onChange={e=>set('postcode',e.target.value)}/></label><label>Locality<input maxLength={120} value={String(structured.locality||'')} onChange={e=>setFact('locality',e.target.value)}/></label>
          <label>Country<input value={form.country} onChange={e=>set('country',e.target.value)}/></label><label>Currency<select value={String(structured.currency||'')} onChange={e=>setFact('currency',e.target.value)}><option value="">Use room currency (GBP by default)</option>{Object.entries(PROPERTY_CURRENCIES).map(([code,symbol])=><option key={code} value={code}>{symbol} ({code})</option>)}</select></label><label>Distance unit<select value={String(structured.distance_unit||'')} onChange={e=>setFact('distance_unit',e.target.value)}><option value="">Select unit</option><option value="mile">mile</option><option value="km">km</option></select></label>
        </div>
        
        <section className="accom-edit-card ae-facts-wide" aria-label="Highlights"><header className="accom-edit-card-heading"><strong>Highlights</strong></header><div className="accom-edit-card-body"><FactFields fields={propertyFields} value={structured} onChange={setFact}/></div></section>
        <FilterReadinessPanel propertyId={source?.id} version={source?.edit_version} dirty={dirty}/>
       </div>}
       {activeSection==='gallery'&&<div className="ae-simple-gallery">
 <div className="ae-gallery-toolbar"><div><strong>Property photos</strong></div><label className={'ae-gallery-upload outline'+(galleryUploading?' uploading':'')}><Upload size={17}/>{galleryUploading?'Uploading…':'Upload photos'}<input aria-label="Upload photos" type="file" accept="image/jpeg,image/png,image/webp" multiple disabled={galleryUploading||busy} onChange={e=>{const files=Array.from(e.currentTarget.files||[]);e.currentTarget.value='';void uploadGallery(files)}}/></label></div>
 {form.gallery.length?<div className="ae-gallery-editor-grid">{form.gallery.map((photo,i)=><article key={i} className={'ae-gallery-photo'+(photo.layout==='large'?' is-highlight':'')}>
 <div className="ae-gallery-thumbnail">{absolute(photo.url)?<img src={photo.url} alt={photo.alt||form.name+' '+(photo.category||'photo')} loading="lazy"/>:<span>Photo unavailable</span>}<span className="ae-gallery-photo-number">{String(i+1).padStart(2,'0')}</span><button type="button" className="ae-gallery-remove" title="Remove photo" aria-label={'Remove photo '+(i+1)} disabled={galleryUploading} onClick={()=>set('gallery',formRef.current.gallery.filter((_,j)=>j!==i))}><Trash2 size={16}/></button></div>
 <div className="ae-gallery-photo-controls"><label className="ae-gallery-card-upload outline"><Upload size={15}/>{photo.url?'Replace photo':'Upload photo'}<input type="file" accept="image/jpeg,image/png,image/webp" aria-label={'Upload photo '+(i+1)} disabled={galleryUploading||busy} onChange={e=>{const files=Array.from(e.currentTarget.files||[]).slice(0,1);e.currentTarget.value='';void uploadGallery(files,i)}}/></label><label>Category<select aria-label={'Photo '+(i+1)+' category'} value={galleryCategory(photo.category)} onChange={e=>updateGalleryPhoto(i,{category:e.target.value})}>{GALLERY_CATEGORIES.map(category=><option key={category} value={category}>{category==='En suites'?'Ensuite':category==='Studios'?'Studio':category}</option>)}</select></label>
 <div className="ae-gallery-highlight-row"><span>{photo.layout==='large'?'Featured image':'Regular'}</span><button type="button" role="switch" title="Featured image" aria-label={'Highlight photo '+(i+1)} aria-checked={photo.layout==='large'} className={'ae-gallery-toggle'+(photo.layout==='large'?' on':'')} onClick={()=>updateGalleryPhoto(i,{layout:photo.layout==='large'?'regular':'large'})}><span/></button></div></div>
 </article>)}</div>:<div className="ae-gallery-empty"><ImageIcon size={32}/><strong>No photos uploaded</strong></div>}
 </div>}
       {activeSection==='overview'&&<div className="accom-fields-group ae-about-single">
 <label>Property description<textarea rows={10} value={form.description} placeholder="Write a description of the property…" onChange={e=>{const current=formRef.current;const overrides={...current.content_overrides};delete overrides['overview.popup_body'];delete overrides['overview.popup_sections'];commitForm({...current,description:e.target.value,content_overrides:overrides});setSaveNotice('')}}/></label>
 
</div>}
       {activeSection==='amenities'&&<AmenityCatalogue selected={amenityItems} remembered={savedAmenityRows(form.content_overrides['amenities.meta'])} onChange={changeAmenities} facts={structured} onFactChange={setFact} currency={String(structured.currency||source?.currency||'GBP')}/>}
 {activeSection==='rooms'&&<div className="accom-fields-group">
        {cheapest&&<div className="ae-derived-value"><span>Starting price</span><strong>{linkedPrice}</strong></div>}<div className="accom-room-editor-heading ae-repeat-heading"><div><strong>Room types</strong></div><button type="button" className="outline ae-add-plus" title="Add room type" aria-label="Add room type" disabled={!source||busy} onClick={()=>void openRoomManager(null)}><Plus size={18}/></button></div>
        {editedRooms.length?editedRooms.map(room=><div className="accom-room-editor-row" key={room.id}>
          <div><strong>{room.name}{room.image_layout==='large'&&<span className="ae-room-highlight-tag">Highlight</span>}</strong><small>{room.room_type} · {room.availability}{room.price!==null?' · '+money(room.price,room.currency,room.price_period):''}</small></div>
          <div className="ae-room-row-actions"><label className="ae-room-rate-input">Room price ({room.currency} / {room.price_period})<input aria-label={room.name+' price'} type="number" min={0} max={10000000} step=".01" value={room.price??''} onChange={e=>changeRoomPrice(room,e.target.value)}/></label><button type="button" className="outline tiny" onClick={()=>inspectPopup('room',0,room.id)}>Preview popup</button><button type="button" className="outline tiny" disabled={busy} onClick={()=>void openRoomManager(room)}>Edit room</button></div>
        </div>):<p className="accom-fields-help">No room types have been entered for this property yet.</p>}
       </div>}
       {activeSection==='rules'&&<div className="accom-fields-group"><FactFields fields={[{key:'guests',label:'Guests permitted',options:['Yes','No']}]} value={structured} onChange={setFact}/><CustomPolicyList title="House rules & cancellation policies" items={policyRows('rules',structured,form.policies)} onChange={v=>changePolicies('rules',v)}/>
       </div>}
       {activeSection==='payments'&&<div className="accom-fields-group"><p>Confirmed instalments and guarantor requirements are set per tenancy under Rooms &amp; tenancy plans.</p><CustomPolicyList title="Payments & fees" items={policyRows('payments',structured,form.payment_policies)} onChange={v=>changePolicies('payments',v)}/>
        
       </div>}
       {activeSection==='offers'&&<div className="accom-fields-group">
 <RepeatableField<Offer> title="Offers" items={workbookOffers(structured,form.offers)} create={()=>({title:'',description:'',highlight:'',icon:'tag'})} onChange={rows=>{const current=formRef.current;const facts=readFacts(current.content_overrides['property.facts']);const converted:FactMap={...facts,offer_order:'',accom_cashback:null,property_cashback:null,group_discount:null,internship_amount:null,offers_as_repeater:'Yes'};for(const row of rows){const match=legacyStandardOffer(row);if(match)converted[match.key]=match.amount}commitForm({...current,offers:rows,content_overrides:{...current.content_overrides,'property.facts':JSON.stringify(converted)}});setSaveNotice('')}} describe={v=>v.description||'New offer'} render={(v,change)=><><label>Statement<input value={v.description} onChange={e=>change({...v,description:e.target.value,title:e.target.value.slice(0,200)})}/></label><label>Highlight<input value={v.highlight??''} onChange={e=>change({...v,highlight:e.target.value})}/></label></>}/>
 </div>}
 {activeSection==='faqs'&&<div className="accom-fields-group">
        <RepeatableField title="Frequently asked questions" items={form.faq} create={()=>({question:'',answer:''})} onChange={v=>set('faq',v)} describe={v=>v.question||'New FAQ'} render={(v,change)=><><label>Question<input value={v.question} onChange={e=>change({...v,question:e.target.value})}/></label><label>Answer<textarea rows={2} value={v.answer} onChange={e=>change({...v,answer:e.target.value})}/></label></>}/>
       </div>}
       {activeSection==='location'&&<div className="accom-fields-group">
 {(['Universities & colleges','Stations & transport','Shopping & groceries','Health & wellbeing'] as const).map(category=>{
 const match=(r:Landmark)=>r.category===category||(category==='Universities & colleges'&&r.category==='Universities & education')||(category==='Shopping & groceries'&&r.category==='Supermarkets & shopping')||(category==='Health & wellbeing'&&r.category==='Healthcare & pharmacies')
 return <RepeatableField<Landmark> key={category} title={category} items={form.landmarks.filter(match)} create={()=>({name:'',detail:'',category,distance:null})} onChange={rows=>set('landmarks',[...formRef.current.landmarks.filter(r=>!match(r)),...rows])} describe={r=>r.name||'New landmark'} render={(v,change)=><div className="form-grid"><label>Name<input value={v.name} onChange={e=>change({...v,name:e.target.value,icon:landmarkIcon(e.target.value,category)})}/></label><label>Distance ({String(structured.distance_unit||'mile')})<input type="number" min={0} max={100000} step="any" value={v.distance??''} onChange={e=>change({...v,distance:e.target.value===''?null:Number(e.target.value)})}/></label><label>Time<input maxLength={240} value={v.detail} onChange={e=>change({...v,detail:e.target.value})}/></label><label>Commute mode<select value={v.commute_mode||''} onChange={e=>change({...v,commute_mode:e.target.value})}><option value="">Not confirmed</option><option value="walk">Walking</option><option value="cycle">Cycling</option><option value="transit">Public transport</option></select></label><label>Measured minutes<input type="number" min={1} max={600} value={v.commute_minutes??''} onChange={e=>change({...v,commute_minutes:e.target.value?Number(e.target.value):null})}/></label><label>Checked date<input type="date" value={v.commute_checked_at||''} onChange={e=>change({...v,commute_checked_at:e.target.value||null})}/></label><label>Route evidence URL<input type="url" value={v.commute_source_url||''} onChange={e=>change({...v,commute_source_url:e.target.value})}/></label></div>}/>
 })}
 </div>}
 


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


    </div>
   </form>
  </div>
  </div>
  </div>
  </div>
 </div>
}

const ROOM_FACILITY_GROUPS=[
 {key:'bedroom_features',title:'Bedroom',options:['Wardrobe','Under-bed storage','Storage drawers','Bedside table','Mirror','Curtains / blinds','Mattress','Lockable bedroom']},
 {key:'study_features',title:'Study & productivity',options:['Study desk','Study chair','Desk lamp','Bookshelves','Power sockets','USB charging','Ethernet connection','Wi-Fi access','Natural daylight']},
 {key:'bathroom_features',title:'Bathroom facilities',options:['Shower','Toilet','Washbasin','Mirror','Bathroom storage','Heated towel rail','Bathtub','Accessible wet room','Towel rail','Extractor fan','Shaver socket','Separate toilet']},
 {key:'kitchen_facilities',title:'Kitchen facilities',options:['Fridge','Freezer','Oven','Microwave','Hob','Extractor fan','Sink','Cupboards','Dishwasher','Washer-dryer']},
 {key:'living_features',title:'Living & other facilities',options:['Sofa','Dining table','Dining chairs','TV','Coffee table','Balcony']},
 {key:'comfort_features',title:'Comfort & connectivity',options:['Heating','Individual temperature control','Air conditioning','Openable windows','Ventilation system','Wi-Fi access','Ethernet connection','Double glazing','Sound insulation','Natural daylight','Blackout blinds']},
 {key:'accessibility_features',title:'Accessibility',options:['Wheelchair accessible','Step-free access','Wider doors','Roll-in shower','Grab rails','Lowered worktop','Adaptable furnishings']}
] as const
const ROOM_EXTRA_FEATURES:Record<string,Record<string,string[]>>={
 'Studio':{bedroom_features:['Double bed space','Under-bed storage'],kitchen_facilities:['Kitchenette','Private cooking area'],living_features:['Private dining area','Private lounge']},
 'En suite':{bedroom_features:['Lockable bedroom','Under-bed storage'],bathroom_features:['En-suite shower','En-suite toilet'],kitchen_facilities:['Shared kitchen storage','Shared cooking area'],living_features:['Communal lounge']},
 'Shared':{bedroom_features:['Lockable bedroom','Individual storage','Bunk bed space'],bathroom_features:['Shared shower','Shared toilet'],kitchen_facilities:['Shared kitchen storage','Shared cooking area'],living_features:['Communal lounge']},
 'Apartment':{bedroom_features:['Separate bedroom','Under-bed storage'],kitchen_facilities:['Full kitchen','Separate dining area'],living_features:['Separate living room','Private dining area','Communal lounge']}
}
function facilityOptions(group:typeof ROOM_FACILITY_GROUPS[number],type:string,bathroom:string,kitchen:string){
 const extras=(ROOM_EXTRA_FEATURES[type]?.[group.key]||[]).filter(name=>group.key==='bathroom_features'?bathroom==='Private'?!name.startsWith('Shared'):!name.startsWith('En-suite'):group.key==='kitchen_facilities'?kitchen==='Private'?!name.startsWith('Shared'):!name.startsWith('Private'):true)
 return [...new Set([...group.options,...extras])]
}
function roomFeatureValues(raw:FactValue|undefined):string[]{try{const v=JSON.parse(String(raw||'[]'));return Array.isArray(v)?v.filter(x=>typeof x==='string'):[]}catch{return []}}
function RoomFacilityGroup({group,value,onChange,type,bathroom,kitchen}:{group:typeof ROOM_FACILITY_GROUPS[number];value:FactValue|undefined;onChange:(value:string)=>void;type:string;bathroom:string;kitchen:string}){
 const selected=roomFeatureValues(value)
 const [custom,setCustom]=useState('')
 const options=[...new Set([...facilityOptions(group,type,bathroom,kitchen),...selected])]
 const heading=group.key==='bathroom_features'?bathroom+' bathroom facilities':group.key==='kitchen_facilities'?kitchen+' kitchen facilities':group.title
 const update=(name:string,enabled:boolean)=>onChange(JSON.stringify(enabled?[...new Set([...selected,name])]:selected.filter(x=>x!==name)))
 const add=()=>{const name=custom.trim();if(name&&selected.length<80){update(name,true);setCustom('')}}
 return <section className="ae-room-facility-group" aria-label={group.title}><h3>{heading}</h3><div className="ae-room-facility-grid">{options.map(name=><div className="ae-room-facility-row" key={name}><span>{name==='Wi-Fi access'?'Wi-Fi':name}</span><button type="button" role="switch" aria-label={'Include '+group.title+' '+name} aria-checked={selected.includes(name)} className={'ae-gallery-toggle'+(selected.includes(name)?' on':'')} onClick={()=>update(name,!selected.includes(name))}><span/></button></div>)}</div><div className="ae-room-custom-facility"><label>Other {group.title.toLowerCase()}<input maxLength={120} value={custom} onChange={e=>setCustom(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'){e.preventDefault();add()}}}/></label><button type="button" className="outline" disabled={!custom.trim()||selected.length>=80} onClick={add} aria-label={'Add '+group.title.toLowerCase()}><Plus size={16}/></button></div></section>
}

type RoomPhoto={url:string;alt:string}
type BedroomEntry={name:string;size:string;bed:string;bathroom:string;facilities:string[]}
const BEDS=['Single bed','Large single bed','Small double bed','Double bed','Queen bed','King bed','Super king bed','Twin beds','Bunk bed','Other']
function roomList<T>(raw:FactValue|undefined):T[]{try{const v=JSON.parse(String(raw||'[]'));return Array.isArray(v)?v:[]}catch{return []}}
function RoomSection({title,children,initial=false}:{title:string;children:React.ReactNode;initial?:boolean}){
 const [expanded,setExpanded]=useState(initial)
 return <section className="ae-room-section" aria-label={title}><button className="ae-room-section-heading" type="button" aria-expanded={expanded} onClick={()=>setExpanded(v=>!v)}><span>{title}</span><ChevronDown size={16} className={expanded?'is-expanded':''}/></button>{expanded&&<div className="ae-room-section-body">{children}</div>}</section>
}
function RoomSelect({label,value,options,onChange}:{label:string;value:FactValue|undefined;options:string[];onChange:(v:string)=>void}){
 const selected=String(value??'')
 return <label>{label}<select aria-label={label} value={selected} onChange={e=>onChange(e.target.value)}><option value="">Select</option>{[...new Set([...options,...(selected?[selected]:[])])].map(x=><option key={x}>{x}</option>)}</select></label>
}
function RoomDigits({label,value,onChange,decimal=false,max=3,suffix}:{label:string;value:FactValue|undefined;onChange:(v:string)=>void;decimal?:boolean;max?:number;suffix?:string}){
 const [raw,setRaw]=useState(String(value??''))
 useEffect(()=>{if(Number(raw)!==Number(value)||((raw==='')!==(value==null||value==='')))setRaw(String(value??''))},[value])
 return <label>{label}<span style={{display:'flex',alignItems:'center',gap:8}}><input aria-label={label} type="text" inputMode={decimal?'decimal':'numeric'} maxLength={max+(decimal?3:0)} value={raw} onChange={e=>{const input=e.target.value;const parts=input.split('.');const v=decimal?parts[0].replace(/\D/g,'').slice(0,max)+(parts.length>1?'.'+parts.slice(1).join('').replace(/\D/g,'').slice(0,2):''):input.replace(/\D/g,'').slice(0,max);setRaw(v);if(!v||/^\d+(?:\.\d*)?$/.test(v))onChange(v)}} onBlur={()=>{if(raw==='.')setRaw(String(value??''))}}/>{suffix&&<span style={{whiteSpace:'nowrap',flexShrink:0}}>{suffix}</span>}</span></label>
}
function RoomManager({p,close,saved,current,setCurrent}:{p:Property;close:()=>void;saved:()=>void;current:Room|null;setCurrent:(r:Room|null)=>void}){
 const [profile,setProfile]=useState<FactMap>(()=>current?roomProfile(p,current.id):{occupancy:'Private room',bathroom_arrangement:'Private ensuite',living_access:''});
 const [form,setForm]=useState({...blankRoom,currency:String(readFacts(p.content_overrides?.['property.facts']).currency||p.currency||'GBP'),...roomFacilities(current?.room_type||blankRoom.room_type),...(current||{})});
 const [error,setError]=useState(''),[busy,setBusy]=useState(false),[uploading,setUploading]=useState(false);
 const type=form.room_type,flat=type==='Apartment',studio=type==='Studio',non=type==='Shared';
 const setProfileField=(key:string,value:FactValue)=>setProfile(old=>({...old,[key]:value}));
 const set=(k:string,v:unknown)=>{
  setForm(f=>({...f,[k]:v,...(k==='room_type'?roomFacilities(String(v)):{})}));
  if(k==='room_type')setProfile(old=>({...old,occupancy:v==='Studio'||v==='Apartment'?'Entire place':'Private room',room_layout:'',bathroom_arrangement:'',living_access:'',cluster_size:'',kitchen_residents:'',bathroom_residents:'',bathroom_count:'',toilet_count:'',shower_count:'',bathroom_cleaning:'',bathroom_cleaning_frequency:'',kitchen_cleaning:'',cooking_stations:'',kitchen_type:'',kitchen_layout:'',hob_type:'',hob_zones:'',living_layout:'',bedroom_count:v==='Apartment'?old.bedroom_count||'':'',bedrooms:v==='Apartment'?old.bedrooms||'[]':'[]',booking_type:'',apartment_size:'',in_room_washbasin:'',...Object.fromEntries(ROOM_FACILITY_GROUPS.map(g=>{const access=roomFacilities(String(v));const allowed=facilityOptions(g,String(v),access.bathroom,access.kitchen);const known=new Set(Object.values(ROOM_EXTRA_FEATURES).flatMap(x=>x[g.key]||[]));return [g.key,JSON.stringify(roomFeatureValues(old[g.key]).filter(name=>!known.has(name)||allowed.includes(name)))]}))}));
 };
 const savedPhotos=roomList<RoomPhoto>(profile.room_photos);const photos=savedPhotos.length?savedPhotos:form.image_url?[{url:form.image_url,alt:form.image_alt||''}]:[];
 const bedrooms=roomList<BedroomEntry>(profile.bedrooms);
 const individual=flat&&profile.booking_type==='Individual bedroom';
 const bedRepeater=flat&&!individual;
 const select=(key:string,label:string,options:string[])=><RoomSelect label={label} value={profile[key]} options={options} onChange={v=>{if(key==='booking_type'){setProfile(old=>({...old,booking_type:v,occupancy:v==='Entire flat'?'Entire place':v==='Individual bedroom'?'Private room':old.occupancy||''}))}else setProfileField(key,v)}}/>;
 const digits=(key:string,label:string,max=3,decimal=false)=><RoomDigits label={label} value={profile[key]} max={max} decimal={decimal} onChange={v=>setProfileField(key,v)}/>;
 const yesno=(key:string,label:string)=>select(key,label,['Yes','No']);
 const primary=form.tenancies?.[0];
 const changePrimary=(patch:Partial<Tenancy>)=>setForm(prev=>{const [first,...rest]=prev.tenancies||[];return {...prev,tenancies:[{...(first??{weeks:0,start:'',end:'',weekly:null,monthly:null,availability:'Confirm availability',illustrative:false}),...patch},...rest]}});
 const facility=(key:string)=>{const group=ROOM_FACILITY_GROUPS.find(g=>g.key===key)!;return <RoomFacilityGroup group={group} type={type} bathroom={form.bathroom} kitchen={form.kitchen} value={profile[key]} onChange={value=>setProfileField(key,value)}/>};
 const setPhotos=(items:RoomPhoto[])=>{setProfileField('room_photos',JSON.stringify(items));setForm(f=>({...f,image_url:items[0]?.url||'',image_alt:items[0]?.alt||''}))};
 const upload=async(files:FileList|null,coverPlan=false)=>{if(!files?.length)return;setUploading(true);setError('');try{const next=photos.slice();for(const file of Array.from(files).slice(0,coverPlan?1:Math.max(0,20-next.length))){const body=new FormData();body.append('file',file);body.append('alt',form.name);const asset=await api<{url:string;alt:string}>('/api/admin/media',{method:'POST',body});if(coverPlan)setProfileField('floor_plan',asset.url);else{next.push({url:asset.url,alt:asset.alt||form.name});setPhotos([...next])}}}catch(e){setError((e as Error).message)}finally{setUploading(false)}};
 const submit=async(e:React.FormEvent)=>{e.preventDefault();setBusy(true);setError('');try{const clean={...profile};if(profile.dual_occupancy!=='Yes')delete clean.dual_surcharge;if(!flat){for(const k of ['booking_type','bedroom_count','apartment_size','bedrooms','ensuite_count','shared_bath_count'])delete clean[k]}if(studio){delete clean.cluster_size;delete clean.kitchen_residents;delete clean.bathroom_residents}if(form.bathroom!=='Shared'){for(const k of ['bathroom_residents','bathroom_cleaning','bathroom_cleaning_frequency',...(!flat?['bathroom_count','toilet_count','shower_count']:[])])delete clean[k]}if(form.kitchen!=='Shared'){for(const k of ['kitchen_residents','cooking_stations','kitchen_cleaning'])delete clean[k]}if(profile.living_access==='Not available'){delete clean.living_features;delete clean.living_layout}if(individual)delete clean.bedrooms;if(!non)delete clean.in_room_washbasin;
 await api(current?'/api/admin/rooms/'+current.id:'/api/admin/properties/'+p.id+'/rooms',{method:current?'PATCH':'POST',body:JSON.stringify({...form,profile:clean,edit_version:current?.edit_version??null,parent_edit_version:p.edit_version})});saved()}catch(e){setError((e as Error).message)}finally{setBusy(false)}};
 return <div className="drawer-shade ae-room-editor-overlay"><div className="drawer" role="dialog" aria-modal="true" aria-label="Room editor"><div className="drawer-header"><div><h2>{current?'Edit room':'Add room'}</h2></div><button type="button" aria-label="Close room editor" onClick={close}><X/></button></div>
 <form className="drawer-form" onSubmit={submit}>
 {current&&<button type="button" className="outline" onClick={()=>{setCurrent(null);setForm({...form,name:(form.name+' copy').slice(0,180),tenancies:[],price:null,rate_checked_at:null,availability:'enquire',image_layout:'regular'})}}><Copy size={15}/> Duplicate room details</button>}
 <RoomSection title="Room category" initial>
 <div className="form-grid"><label>Room name<input required minLength={2} maxLength={180} value={form.name} onChange={e=>set('name',e.target.value)}/></label><label>Room type<select aria-label="Room type" value={type} onChange={e=>set('room_type',e.target.value)}>{[['Studio','Studio'],['En suite','Ensuite'],['Shared','Non Ensuite'],['Apartment','Flats']].map(([value,label])=><option key={value} value={value}>{label}</option>)}</select></label>
 {flat&&select('booking_type','Booking type',['Entire flat','Individual bedroom'])}
 {select('occupancy','Occupancy',studio?['Entire place']:flat?['Entire place','Private room','Shared room']:['Private room','Shared room'])}
 <RoomDigits label={flat?'Individual bedroom size (m²)':'Room size (m²)'} value={form.size_sqm} max={4} decimal onChange={v=>set('size_sqm',v===''?null:Number(v))}/>
 {flat&&digits('apartment_size','Total apartment size (m²)',4,true)}
 <label>Floor<input maxLength={80} placeholder="e.g. 2 or 2–4" value={String(profile.floor||'')} onChange={e=>setProfileField('floor',e.target.value)}/></label>
 {digits('max_occupancy',flat?'Maximum residents':'Maximum occupancy',2)}
 {!studio&&(!flat||individual||profile.occupancy==='Private room'||profile.occupancy==='Shared room')&&digits('cluster_size','Residents sharing flat',2)}
 {flat&&digits('bedroom_count','Bedrooms',2)}
 {non&&yesno('in_room_washbasin','In-room washbasin')}
 <RoomSelect label="Bathroom access" value={form.bathroom} options={['Private','Shared']} onChange={v=>{set('bathroom',v);setProfileField('bathroom_arrangement','')}}/>
 <RoomSelect label="Kitchen access" value={form.kitchen} options={['Private','Shared']} onChange={v=>set('kitchen',v)}/>
 <RoomDigits label={'Room rent ('+form.currency+')'} value={form.price_period==='week'?form.price:null} max={7} decimal suffix="/week" onChange={v=>setForm(prev=>({...prev,price:v===''?null:Number(v),price_period:'week',availability:v!==''&&prev.availability==='enquire'?'available':prev.availability}))}/>
 <label>Rate checked on<input type="date" value={form.rate_checked_at||''} onChange={e=>set('rate_checked_at',e.target.value||null)}/></label>
 <label>Move-in date<input aria-label="Move-in date" type={!primary?.start||/^\d{4}-\d{2}-\d{2}$/.test(primary.start)?'date':'text'} value={primary?.start||''} onChange={e=>changePrimary({start:e.target.value})}/></label>
 <label>Move-out date<input aria-label="Move-out date" type={!primary?.end||/^\d{4}-\d{2}-\d{2}$/.test(primary.end)?'date':'text'} min={primary?.start&&/^\d{4}-\d{2}-\d{2}$/.test(primary.start)?primary.start:undefined} value={primary?.end||''} onChange={e=>changePrimary({end:e.target.value})}/></label>
 <RoomDigits label="Tenancy weeks" value={primary?.weeks||''} max={3} onChange={v=>changePrimary({weeks:Math.min(104,Number(v)||0)})}/>
 {form.price_period==='month'&&<small>Existing monthly rent ({form.currency} {form.price??'—'}) is retained until a new weekly rent is entered.</small>}
 </div>
 </RoomSection>
 {bedRepeater?<RoomSection title="Bedrooms" initial><RepeatableField<BedroomEntry> title="Bedroom entries" items={bedrooms} create={()=>({name:'',size:'',bed:'',bathroom:'',facilities:[]})} onChange={v=>setProfileField('bedrooms',JSON.stringify(v.slice(0,20)))} describe={(v,i)=>v.name||'Bedroom '+(i+1)} render={(v,change)=><><div className="form-grid"><label>Bedroom name<input maxLength={120} value={v.name} onChange={e=>change({...v,name:e.target.value})}/></label><RoomDigits label="Bedroom size (m²)" value={v.size} max={4} decimal onChange={size=>change({...v,size})}/><RoomSelect label="Bed type" value={v.bed} options={BEDS} onChange={bed=>change({...v,bed})}/></div><RoomFacilityGroup group={ROOM_FACILITY_GROUPS[0]} type={type} bathroom={form.bathroom} kitchen={form.kitchen} value={JSON.stringify(v.facilities)} onChange={value=>change({...v,facilities:roomFeatureValues(value)})}/></>}/>{bedrooms.length===0&&facility('bedroom_features')}</RoomSection>:<RoomSection title="Bedroom & storage"><div className="form-grid">{select('bed','Bed type',BEDS)}{digits('bed_count','Number of beds',2)}</div>{facility('bedroom_features')}</RoomSection>}
 <RoomSection title="Study & productivity">{facility('study_features')}</RoomSection>
 <RoomSection title="Living & dining area"><div className="form-grid">{select('living_access','Living area access',['Private','Shared','Not available'])}{profile.living_access!=='Not available'&&select('living_layout','Living area layout',['Integrated','Separate','Open plan'])}</div>{profile.living_access!=='Not available'&&facility('living_features')}</RoomSection>
 <RoomSection title="Room gallery"><div className="ae-room-gallery-tools"><label>Room photos<input type="file" multiple accept="image/jpeg,image/png,image/webp" disabled={uploading} onChange={e=>{void upload(e.target.files);e.target.value=''}}/></label><label>Floor plan<input type="file" accept="image/jpeg,image/png,image/webp" disabled={uploading} onChange={e=>{void upload(e.target.files,true);e.target.value=''}}/></label></div>
 <div className="ae-room-photo-grid">{photos.map((photo,i)=><div key={i}><img src={photo.url} alt={photo.alt||'Room photo'}/><div className="ae-room-photo-actions"><button type="button" className="outline tiny" disabled={i===0} onClick={()=>{const list=[...photos];[list[0],list[i]]=[list[i],list[0]];setPhotos(list)}}>{i===0?'Cover':'Set cover'}</button><button type="button" className="outline tiny" aria-label={'Remove photo '+(i+1)} onClick={()=>setPhotos(photos.filter((_,j)=>i!==j))}><Trash2 size={14}/></button></div></div>)}</div>
 {profile.floor_plan&&<div className="ae-room-floorplan"><img src={String(profile.floor_plan)} alt="Room floor plan"/><button type="button" className="outline tiny" onClick={()=>setProfileField('floor_plan','')}>Remove floor plan</button></div>}
 {uploading&&<small role="status">Uploading photos…</small>}</RoomSection>
 <RoomSection title="Tenancy options">
 <TenancyEditor value={form.tenancies||[]} onChange={v=>setForm(prev=>({...prev,tenancies:v}))} roomPrice={form.price} currency={form.currency} period={form.price_period}/>
 </RoomSection>
 {error&&<p className="error" role="alert">{error}</p>}<div className="drawer-footer editor-sticky-footer"><button type="button" className="outline" onClick={close}>Close</button><button className="primary" disabled={busy||uploading}>{busy?'Saving…':'Save room'}</button></div></form></div></div>
}

function Support({go}:{go:(s:string)=>void}){return <main className="wrap support-page"><span className="eyebrow">STUDENT SUPPORT</span><h1>Need help finding your accommodation?</h1><p>Open a property to send your enquiry directly to the Accom team. If you have an account, you can track its progress in your student portal.</p><div className="quick-actions"><button className="primary" onClick={()=>go('/')}>Explore accommodation</button><button className="outline" onClick={()=>go('/student')}>My student portal</button></div></main>}
function VerifyEmailPage({go}:{go:(s:string)=>void}){const [text,setText]=useState('Checking verification…');useEffect(()=>{const code=new URLSearchParams(window.location.search).get('token');if(!code){setText('Verification token missing.');return}api('/api/auth/verify-email',{method:'POST',body:JSON.stringify({token:code})}).then(()=>setText('Your email is verified. You can now sign in.')).catch(e=>setText(e.message))},[]);return <main className="wrap support-page"><h1>Email verification</h1><p>{text}</p><button className="primary" onClick={()=>go('/login')}>Go to sign in</button></main>}
export default function App(){const [path,setPath]=useState(readPath),[user,setUser]=useState<User|null>(null),[ready,setReady]=useState(false);const go=(next:string)=>{if(next.startsWith('/property/')||next==='/listings'||next.startsWith('/listings/')){window.location.assign(next);return}history.pushState({},'',next);setPath(next);window.scrollTo({top:0,behavior:'instant'})};const logout=()=>{token='';sessionStorage.removeItem('accom_token');setUser(null);go('/login')};useEffect(()=>{const pop=()=>setPath(readPath());window.addEventListener('popstate',pop);if(token)api<User>('/api/me').then(setUser).catch(()=>{token='';sessionStorage.removeItem('accom_token')}).finally(()=>setReady(true));else setReady(true);return()=>window.removeEventListener('popstate',pop)},[]);useEffect(()=>{
  if(!ready)return
  if((path==='/admin'&&(!user||user.role==='student'))||(path==='/student'&&!user)){
    history.replaceState({},'', '/login')
    setPath('/login')
  }
},[ready,path,user?.role])
useEffect(()=>{
  if(!ready || !user || !['/login','/register'].includes(path))return;
  const destination=user.role==='student'?'/student':'/admin';
  history.replaceState({},'',destination);
  setPath(destination);
},[ready,path,user?.role]);
if(!ready)return <div className="loading">Opening Accom…</div>;
const routedPath=(path==='/admin'&&(!user||user.role==='student'))||(path==='/student'&&!user)?'/login':path;
const inAuth=['/login','/register','/account-dialog'].includes(routedPath);const inAdmin=routedPath==='/admin';const inStudent=routedPath==='/student'&&user?.role==='student';return <>{!inAdmin&&!inStudent&&!inAuth&&<Header go={go} user={user} logout={logout} hideExplore={routedPath==='/login'||routedPath==='/register'}/>}<>{routedPath.startsWith('/property/')?<Listing slug={decodeURIComponent(routedPath.split('/')[2]||'')} go={go} user={user}/>:inAuth?<Auth key={path} go={go} setUser={setUser} registration={routedPath==='/register'||(routedPath==='/account-dialog'&&new URLSearchParams(window.location.search).get('mode')==='register')} embedded={routedPath==='/account-dialog'&&window.parent!==window}/>:routedPath==='/student'?<Student go={go} user={user} logout={logout}/>:inAdmin?<Admin go={go} user={user}/>:routedPath==='/legal'?<PublicLegal request={api}/>:routedPath==='/help'?<Support go={go}/>:routedPath==='/verify-email'?<VerifyEmailPage go={go}/>:<Directory go={go} user={user}/>}</>{!inAdmin&&!inStudent&&!inAuth&&<footer className="site-footer"><div className="wrap"><Logo/><span>Student accommodation, made simpler.</span><a href="/legal">Legal</a><span>© {new Date().getFullYear()} Accom by Emlen</span></div></footer>}</>}

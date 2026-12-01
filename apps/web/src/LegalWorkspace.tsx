import {useEffect,useState} from 'react'
import {ArrowLeft,ArrowUpRight,FileText,Plus,Trash2} from 'lucide-react'

type Section={heading:string;body:string}
type Policy={slug:string;title:string;sections:Section[];source_url:string;source_incomplete:boolean;reference_only:boolean;edit_version:number;saved:boolean;published:boolean;published_version:number|null}
type Request=<T>(path:string,options?:RequestInit)=>Promise<T>

export default function LegalWorkspace({request,isAdmin,onDirtyChange}:{request:Request;isAdmin:boolean;onDirtyChange:(dirty:boolean)=>void}){
 const [policies,setPolicies]=useState<Policy[]>([])
 const [draft,setDraft]=useState<Policy|null>(null)
 const [loading,setLoading]=useState(true),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState(''),[preview,setPreview]=useState(false)
 const load=()=>{setLoading(true);setError('');request<Policy[]>('/api/admin/legal').then(setPolicies).catch(e=>setError((e as Error).message)).finally(()=>setLoading(false))}
 useEffect(()=>{load()},[])
 const original=policies.find(p=>p.slug===draft?.slug)
 const dirty=!!draft&&JSON.stringify(draft)!==JSON.stringify(original)
 useEffect(()=>{onDirtyChange(dirty);return()=>onDirtyChange(false)},[dirty,onDirtyChange])
 const back=()=>{if(dirty&&!window.confirm('Discard unsaved policy changes?'))return;setDraft(null);setPreview(false);setNotice('');setError('')}
 const changeSection=(index:number,patch:Partial<Section>)=>setDraft(p=>p?{...p,sections:p.sections.map((s,i)=>i===index?{...s,...patch}:s)}:p)
 const save=async()=>{if(!draft||!isAdmin||busy)return;setBusy(true);setError('');setNotice('');try{const updated=await request<Policy>('/api/admin/legal/'+draft.slug,{method:'PUT',body:JSON.stringify({title:draft.title,sections:draft.sections,edit_version:draft.edit_version})});setPolicies(prev=>prev.map(p=>p.slug===updated.slug?updated:p));setDraft(updated);setNotice('Policy draft saved.')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 const publish=async()=>{if(!draft||!isAdmin||dirty||busy||!draft.saved)return;if(!window.confirm('Confirm this policy has been reviewed specifically for Accom student accommodation and is approved for public publication.'))return;setBusy(true);setError('');setNotice('');try{const updated=await request<Policy>('/api/admin/legal/'+draft.slug+'/publish',{method:'POST',body:JSON.stringify({edit_version:draft.edit_version,reviewed:true})});setPolicies(prev=>prev.map(p=>p.slug===updated.slug?updated:p));setDraft(updated);setNotice('Policy published.')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <section className="ae-legal-workspace" aria-label="Legal module">
  <div className="ae-legal-toolbar"><a className="outline" href="/legal" target="_blank" rel="noreferrer">View legal page <ArrowUpRight size={15}/></a></div>
  <p className="ae-legal-note">Imported Emlen reference policies. Review and adapt the wording for Accom before publishing. Drafts are not public.</p>
  {error&&<div role="alert" className="error admin-message">{error}</div>}
  {notice&&<div role="status" className="notice admin-message">{notice}</div>}
  {loading?<p>Loading legal policies…</p>:!draft?<div className="ae-legal-list">
   {policies.map(p=><article key={p.slug} className="ae-legal-row"><FileText size={21}/><div><strong>{p.title}</strong><small>{p.source_incomplete?'Source link only':p.sections.length+' sections'} · {p.saved?'Saved draft':'Imported reference'}</small></div><span className={"category-page-status "+(p.published?"published":"draft")}>{p.published?(p.published_version===p.edit_version?"Published":"Unpublished changes"):"Draft"}</span><button className="outline" type="button" onClick={()=>{setDraft(p);setNotice('');setError('');setPreview(false)}}>{isAdmin?'Edit policy':'View policy'}</button></article>)}
   {!policies.length&&<button type="button" className="outline" onClick={load}>Reload policies</button>}
  </div>:<div className="ae-legal-editor">
   <div className="ae-legal-toolbar"><button className="outline" type="button" disabled={busy} onClick={back}><ArrowLeft size={16}/> All policies</button><a href={draft.source_url} target="_blank" rel="noreferrer">Original source <ArrowUpRight size={14}/></a><button type="button" className="outline" onClick={()=>setPreview(v=>!v)}>{preview?'Back to editor':'Preview draft'}</button>{isAdmin&&<button className="primary" type="button" disabled={busy||(!dirty&&draft.saved)} onClick={()=>void save()}>{busy?'Saving…':'Save draft'}</button>}{isAdmin&&<button className="outline" type="button" disabled={busy||dirty||!draft.saved||(draft.published&&draft.published_version===draft.edit_version)} onClick={()=>void publish()}>Publish reviewed policy</button>}</div>
   {draft.source_incomplete&&<p className="ae-legal-note">The original Equal Opportunity Statement contains only a link, not the full policy text.</p>}
   {preview?<article className="ae-legal-preview"><h2>{draft.title}</h2>{draft.sections.map((section,i)=><section key={i}>{section.heading&&<h3>{section.heading}</h3>}<p>{section.body}</p></section>)}</article>:<><label className="ae-legal-label">Policy title<input value={draft.title} maxLength={220} disabled={!isAdmin||busy} onChange={e=>setDraft({...draft,title:e.target.value})}/></label>
   {draft.sections.map((section,i)=><div className="ae-legal-section" key={i}><div className="ae-legal-section-head"><strong>Section {i+1}</strong>{isAdmin&&<button className="outline tiny" type="button" aria-label={'Remove legal section '+(i+1)} disabled={busy||draft.sections.length===1} onClick={()=>setDraft({...draft,sections:draft.sections.filter((_,j)=>j!==i)})}><Trash2 size={15}/></button>}</div><label className="ae-legal-label">Heading<input aria-label={'Section '+(i+1)+' heading'} value={section.heading} maxLength={500} disabled={!isAdmin||busy} onChange={e=>changeSection(i,{heading:e.target.value})}/></label><label className="ae-legal-label">Content<textarea aria-label={'Section '+(i+1)+' content'} rows={Math.min(14,Math.max(5,Math.ceil(section.body.length/100)))} value={section.body} maxLength={100000} disabled={!isAdmin||busy} onChange={e=>changeSection(i,{body:e.target.value})}/></label></div>)}
   {isAdmin&&<button type="button" className="outline" disabled={busy||draft.sections.length>=100} onClick={()=>setDraft({...draft,sections:[...draft.sections,{heading:'',body:''}]})}><Plus size={16}/> Add section</button>}</>}
  </div>}
 </section>
}

type PublicPolicy={slug:string;title:string;sections:Section[]}
export function PublicLegal({request}:{request:Request}){
 const [policies,setPolicies]=useState<PublicPolicy[]>([])
 const [loading,setLoading]=useState(true),[error,setError]=useState('')
 const [selected,setSelected]=useState<string>(()=>new URLSearchParams(location.search).get('policy')||'')
 useEffect(()=>{request<PublicPolicy[]>('/api/legal').then(setPolicies).catch(()=>setError('Unable to load legal policies. Please try again.')).finally(()=>setLoading(false))},[request])
 const policy=policies.find(p=>p.slug===selected)
 return <main className="wrap support-page" style={{maxWidth:940}}><h1>Legal</h1>{loading?<p>Loading policies…</p>:error?<p role="alert">{error}</p>:policy?<article className="ae-legal-preview"><button type="button" className="outline" onClick={()=>{setSelected('');history.replaceState({},'','/legal')}}>All policies</button><h2>{policy.title}</h2>{policy.sections.map((section,i)=><section key={i}>{section.heading&&<h3>{section.heading}</h3>}<p>{section.body}</p></section>)}</article>:policies.length?<div className="ae-legal-list">{policies.map(p=><a className="ae-legal-row" key={p.slug} href={'/legal?policy='+encodeURIComponent(p.slug)} onClick={e=>{e.preventDefault();setSelected(p.slug);history.replaceState({},'','/legal?policy='+encodeURIComponent(p.slug))}}><FileText size={20}/><strong>{p.title}</strong><ArrowUpRight size={16}/></a>)}</div>:<p>No legal policies have been published here yet.</p>}</main>
}

import {useEffect,useState} from 'react'
import {ArrowLeft,ArrowUpRight,FileText,Plus,Trash2} from 'lucide-react'

type Section={heading:string;body:string}
type Policy={slug:string;title:string;sections:Section[];source_url:string;source_incomplete:boolean;reference_only:boolean;edit_version:number;saved:boolean}
type Request=<T>(path:string,options?:RequestInit)=>Promise<T>

export default function LegalWorkspace({request,isAdmin}:{request:Request;isAdmin:boolean}){
 const [policies,setPolicies]=useState<Policy[]>([])
 const [draft,setDraft]=useState<Policy|null>(null)
 const [loading,setLoading]=useState(true),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState(''),[preview,setPreview]=useState(false)
 const load=()=>{setLoading(true);setError('');request<Policy[]>('/api/admin/legal').then(setPolicies).catch(e=>setError((e as Error).message)).finally(()=>setLoading(false))}
 useEffect(()=>{load()},[])
 const original=policies.find(p=>p.slug===draft?.slug)
 const dirty=!!draft&&JSON.stringify(draft)!==JSON.stringify(original)
 const back=()=>{if(dirty&&!window.confirm('Discard unsaved policy changes?'))return;setDraft(null);setPreview(false);setNotice('');setError('')}
 const changeSection=(index:number,patch:Partial<Section>)=>setDraft(p=>p?{...p,sections:p.sections.map((s,i)=>i===index?{...s,...patch}:s)}:p)
 const save=async()=>{if(!draft||!isAdmin||busy)return;setBusy(true);setError('');setNotice('');try{const updated=await request<Policy>('/api/admin/legal/'+draft.slug,{method:'PUT',body:JSON.stringify({title:draft.title,sections:draft.sections,edit_version:draft.edit_version})});setPolicies(prev=>prev.map(p=>p.slug===updated.slug?updated:p));setDraft(updated);setNotice('Policy draft saved.')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <section className="ae-legal-workspace" aria-label="Legal module">
  <p className="ae-legal-note">Imported Emlen reference policies. Review and adapt the wording for Accom before publishing. Drafts are not public.</p>
  {error&&<div role="alert" className="error admin-message">{error}</div>}
  {notice&&<div role="status" className="notice admin-message">{notice}</div>}
  {loading?<p>Loading legal policies…</p>:!draft?<div className="ae-legal-list">
   {policies.map(p=><article key={p.slug} className="ae-legal-row"><FileText size={21}/><div><strong>{p.title}</strong><small>{p.source_incomplete?'Source link only':p.sections.length+' sections'} · {p.saved?'Saved draft':'Imported reference'}</small></div><span className="category-page-status draft">Draft</span><button className="outline" type="button" onClick={()=>{setDraft(p);setNotice('');setError('');setPreview(false)}}>{isAdmin?'Edit policy':'View policy'}</button></article>)}
   {!policies.length&&<button type="button" className="outline" onClick={load}>Reload policies</button>}
  </div>:<div className="ae-legal-editor">
   <div className="ae-legal-toolbar"><button className="outline" type="button" disabled={busy} onClick={back}><ArrowLeft size={16}/> All policies</button><a href={draft.source_url} target="_blank" rel="noreferrer">Original source <ArrowUpRight size={14}/></a><button type="button" className="outline" onClick={()=>setPreview(v=>!v)}>{preview?'Back to editor':'Preview draft'}</button>{isAdmin&&<button className="primary" type="button" disabled={busy||(!dirty&&draft.saved)} onClick={()=>void save()}>{busy?'Saving…':'Save draft'}</button>}</div>
   {draft.source_incomplete&&<p className="ae-legal-note">The original Equal Opportunity Statement contains only a link, not the full policy text.</p>}
   {preview?<article className="ae-legal-preview"><h2>{draft.title}</h2>{draft.sections.map((section,i)=><section key={i}>{section.heading&&<h3>{section.heading}</h3>}<p>{section.body}</p></section>)}</article>:<><label className="ae-legal-label">Policy title<input value={draft.title} maxLength={220} disabled={!isAdmin||busy} onChange={e=>setDraft({...draft,title:e.target.value})}/></label>
   {draft.sections.map((section,i)=><div className="ae-legal-section" key={i}><div className="ae-legal-section-head"><strong>Section {i+1}</strong>{isAdmin&&<button className="outline tiny" type="button" aria-label={'Remove legal section '+(i+1)} disabled={busy||draft.sections.length===1} onClick={()=>setDraft({...draft,sections:draft.sections.filter((_,j)=>j!==i)})}><Trash2 size={15}/></button>}</div><label className="ae-legal-label">Heading<input aria-label={'Section '+(i+1)+' heading'} value={section.heading} maxLength={500} disabled={!isAdmin||busy} onChange={e=>changeSection(i,{heading:e.target.value})}/></label><label className="ae-legal-label">Content<textarea aria-label={'Section '+(i+1)+' content'} rows={Math.min(14,Math.max(5,Math.ceil(section.body.length/100)))} value={section.body} maxLength={100000} disabled={!isAdmin||busy} onChange={e=>changeSection(i,{body:e.target.value})}/></label></div>)}
   {isAdmin&&<button type="button" className="outline" disabled={busy||draft.sections.length>=100} onClick={()=>setDraft({...draft,sections:[...draft.sections,{heading:'',body:''}]})}><Plus size={16}/> Add section</button>}</>}
  </div>}
 </section>
}

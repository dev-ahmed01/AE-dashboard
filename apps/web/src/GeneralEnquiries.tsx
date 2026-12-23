import {useEffect,useState} from 'react'
import type {Request} from './StudentDashboard'

type GeneralEnquiry={id:number;name:string;email:string;phone:string;subject:string;message:string;source:string;status:string;assigned_to_id:number|null;created_at:string}
const STATUSES=['new','contacted','in_progress','closed'] as const

// Expandable "General enquiries" section for the All Pages screen (the brief
// keeps enquiries off the sidebar as sections here). Lists enquiries sent from
// the public marketing site's contact form and lets staff advance their status.
export default function GeneralEnquiriesPanel({request}:{request:Request}){
  const [rows,setRows]=useState<GeneralEnquiry[]|null>(null)
  const [error,setError]=useState('')
  const [open,setOpen]=useState(false)
  const load=async()=>{setError('');try{setRows(await request<GeneralEnquiry[]>('/api/admin/general-enquiries'))}catch(e){setError((e as Error).message)}}
  useEffect(()=>{if(open&&rows===null)void load()},[open,rows])
  const setStatus=async(id:number,status:string)=>{try{const updated=await request<GeneralEnquiry>('/api/admin/general-enquiries/'+id,{method:'PATCH',body:JSON.stringify({status})});setRows(cur=>cur?cur.map(r=>r.id===id?updated:r):cur)}catch(e){setError((e as Error).message)}}
  return <details className="ae-general-enquiries" onToggle={e=>setOpen((e.currentTarget as HTMLDetailsElement).open)}>
    <summary>General enquiries{rows!==null?' ('+rows.length+')':''}</summary>
    {error&&<p className="error">{error}</p>}
    {rows===null?<p className="ae-ge-empty">Expand to load enquiries from the marketing site contact form.</p>:
     rows.length===0?<p className="ae-ge-empty">No general enquiries yet. Messages from the marketing site's contact form appear here.</p>:
     <div className="ae-ge-table">
       <div className="ae-ge-head"><span>Received</span><span>Name</span><span>Contact</span><span>Subject</span><span>Message</span><span>Source</span><span>Status</span></div>
       {rows.map(r=><div className="ae-ge-row" key={r.id}>
         <span>{new Date(r.created_at).toLocaleString()}</span>
         <span>{r.name}</span>
         <span><a href={'mailto:'+r.email}>{r.email}</a>{r.phone&&<small>{r.phone}</small>}</span>
         <span>{r.subject||'—'}</span>
         <span className="ae-ge-message" title={r.message}>{r.message||'—'}</span>
         <span>{r.source?<a href={r.source} target="_blank" rel="noopener noreferrer">page ↗</a>:'—'}</span>
         <span><select value={r.status} onChange={e=>void setStatus(r.id,e.target.value)} aria-label={'Status for '+r.name}>{STATUSES.map(s=><option key={s} value={s}>{s.replace('_',' ')}</option>)}</select></span>
       </div>)}
     </div>}
  </details>
}

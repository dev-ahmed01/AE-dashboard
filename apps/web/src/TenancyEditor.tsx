import React from 'react'
import {ArrowUp,ArrowDown,Copy,Trash2,Plus} from 'lucide-react'

export type Tenancy={weeks:number;start:string;end:string;weekly:number|null;availability:string;illustrative:boolean}

export default function TenancyEditor({value,onChange,roomPrice=null,currency='GBP',period='week',roomAvailability='enquire'}:{value:Tenancy[];onChange:(next:Tenancy[])=>void;roomPrice?:number|null;currency?:string;period?:string;roomAvailability?:string}){
 const items=value||[]
 const availability=roomAvailability==='available'?'Available':roomAvailability==='unavailable'?'Unavailable':'Confirm availability'
 const dates=(i:number,field:'start'|'end',value:string)=>{const next={...items[i],[field]:value};const start=Date.parse(next.start),end=Date.parse(next.end);if(/^\d{4}-\d{2}-\d{2}$/.test(next.start)&&/^\d{4}-\d{2}-\d{2}$/.test(next.end)&&Number.isFinite(start)&&Number.isFinite(end)&&end>=start)next.weeks=Math.min(104,Math.ceil((end-start)/604800000));else if(!next.start||!next.end)next.weeks=0;onChange(items.map((t,j)=>j===i?next:t))}
 const move=(i:number,by:number)=>{const j=i+by;if(j<0||j>=items.length)return;const next=[...items];[next[i],next[j]]=[next[j],next[i]];onChange(next)}
 const set=(index:number,change:Partial<Tenancy>)=>onChange(items.map((item,i)=>i===index?{...item,...change}:item))
 return <section className="tenancy-editor">
  <div className="tenancy-editor-heading"><div><strong>Tenancy options</strong>
   <small>Rate and availability come from the room. Add move-in and move-out dates for each contract.</small></div>
   <button type="button" className="outline ae-add-plus" aria-label="Add tenancy" title="Add tenancy" disabled={items.length>=12}
     onClick={()=>onChange([...items,{weeks:0,start:'',end:'',weekly:null,availability,illustrative:false}])}><Plus size={18}/></button></div>
  {items.map((t,i)=><fieldset key={i} className="tenancy-edit-card">
   <legend>Tenancy {i+1}</legend>
   <div className="ae-tenancy-actions"><button type="button" className="outline tiny" disabled={items.length>=12} aria-label={'Duplicate tenancy '+(i+1)} onClick={()=>{const next=[...items];next.splice(i+1,0,{...t});onChange(next)}}><Copy size={14}/></button><button type="button" className="outline tiny" disabled={i===0} aria-label={'Move tenancy '+(i+1)+' up'} onClick={()=>move(i,-1)}><ArrowUp size={14}/></button><button type="button" className="outline tiny" disabled={i===items.length-1} aria-label={'Move tenancy '+(i+1)+' down'} onClick={()=>move(i,1)}><ArrowDown size={14}/></button><button className="outline tiny" type="button" aria-label={'Remove tenancy '+(i+1)} onClick={()=>onChange(items.filter((_,j)=>i!==j))}><Trash2 size={14}/></button></div>
   <div className="form-grid">
    <label>Move in<input value={t.start} placeholder="YYYY-MM-DD" onChange={e=>dates(i,'start',e.target.value)}/></label>
    <label>Move out<input value={t.end} placeholder="YYYY-MM-DD" onChange={e=>dates(i,'end',e.target.value)}/></label>
   </div>
   <div className="ae-tenancy-linked"><span>Duration <strong>{t.weeks?t.weeks+' weeks':'—'}</strong></span><span>Room rate <strong>{roomPrice===null?'Price on request':currency+' '+roomPrice+' / '+period}</strong></span><span>Availability <strong>{availability}</strong></span></div>
   {t.weekly!==null&&<div className="ae-tenancy-legacy"><small>Existing contract-specific rate: {currency} {t.weekly} / week</small><button type="button" className="outline tiny" onClick={()=>set(i,{weekly:null,availability})}>Use linked room rate</button></div>}
   <label className="checkline"><input type="checkbox" checked={!!t.illustrative}
     onChange={e=>set(i,{illustrative:e.target.checked})}/> Illustrative price / dates — not verified</label>

  </fieldset>)}
  {!items.length&&<p>No tenancy options yet. Students will see “Price on request”.</p>}
 </section>
}

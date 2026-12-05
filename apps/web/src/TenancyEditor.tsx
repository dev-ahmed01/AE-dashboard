import React from 'react'
import {ArrowUp,ArrowDown,Copy,Trash2,Plus} from 'lucide-react'

export type BookingOption={instalments:number|null;guarantor:string;student_types:string[];sharing:string;group_booking:boolean|null}
const emptyBooking=():BookingOption=>({instalments:null,guarantor:'',student_types:[],sharing:'',group_booking:null})
export type Tenancy={weeks:number;start:string;end:string;weekly:number|null;monthly?:number|null;academic_year?:string;availability:string;illustrative:boolean;booking_options?:BookingOption[]}

export default function TenancyEditor({value,onChange,roomPrice=null,currency='GBP',period='week'}:{value:Tenancy[];onChange:(next:Tenancy[])=>void;roomPrice?:number|null;currency?:string;period?:string}){
 const items=value||[]
 const move=(i:number,by:number)=>{const j=i+by;if(j<0||j>=items.length)return;const next=[...items];[next[i],next[j]]=[next[j],next[i]];onChange(next)}
 const set=(index:number,change:Partial<Tenancy>)=>onChange(items.map((item,i)=>i===index?{...item,...change}:item))
 return <section className="tenancy-editor">
  <div className="tenancy-editor-heading"><strong>Tenancy options</strong>
   <button type="button" className="outline ae-add-plus" aria-label="Add tenancy" title="Add tenancy" disabled={items.length>=12}
     onClick={()=>onChange([...items,{weeks:51,start:'',end:'',weekly:null,monthly:null,academic_year:'',availability:'Confirm availability',illustrative:false}])}><Plus size={18}/></button></div>
  {items.map((t,i)=><fieldset key={i} className="tenancy-edit-card">
   <legend>Tenancy {i+1}</legend>
   <div className="ae-tenancy-actions"><button type="button" className="outline tiny" disabled={items.length>=12} aria-label={'Duplicate tenancy '+(i+1)} onClick={()=>{const next=[...items];next.splice(i+1,0,{...t});onChange(next)}}><Copy size={14}/></button><button type="button" className="outline tiny" disabled={i===0} aria-label={'Move tenancy '+(i+1)+' up'} onClick={()=>move(i,-1)}><ArrowUp size={14}/></button><button type="button" className="outline tiny" disabled={i===items.length-1} aria-label={'Move tenancy '+(i+1)+' down'} onClick={()=>move(i,1)}><ArrowDown size={14}/></button><button className="outline tiny" type="button" aria-label={'Remove tenancy '+(i+1)} onClick={()=>onChange(items.filter((_,j)=>i!==j))}><Trash2 size={14}/></button></div>
   <div className="form-grid">
    <label>Length (weeks)<input type="number" min={0} max={104} value={t.weeks}
      onChange={e=>set(i,{weeks:Number(e.target.value)})}/></label>
    <label>{period==='month'?'Monthly':'Weekly'} rate ({currency})<input aria-label={period==='month'?'Monthly rate ('+currency+')':'Weekly rate ('+currency+')'} type="number" min={0} step=".01" value={(period==='month'?t.monthly:t.weekly)??roomPrice??''} readOnly={(period==='month'?t.monthly:t.weekly)==null} onChange={e=>set(i,period==='month'?{monthly:e.target.value?Number(e.target.value):null}:{weekly:e.target.value?Number(e.target.value):null})}/></label>
    <label className="ae-tenancy-use-price" style={{display:'flex',alignItems:'center',justifyContent:'flex-start',gap:8,gridColumn:'1 / -1'}}><input aria-label="Use room price" type="checkbox" checked={(period==='month'?t.monthly:t.weekly)==null} style={{width:16,height:16,minHeight:0,minWidth:0,margin:0,accentColor:'#df2024'}} onChange={e=>set(i,period==='month'?{monthly:e.target.checked?null:roomPrice??0}:{weekly:e.target.checked?null:roomPrice??0})}/> Use room price</label>
    <label>Academic year<select value={t.academic_year||''} onChange={e=>set(i,{academic_year:e.target.value})}><option value="">Select</option>{[...new Set([...(t.academic_year?[t.academic_year]:[]),...Array.from({length:5},(_,j)=>{const y=new Date().getFullYear()-1+j;return y+'/'+(y+1)})])].map(y=><option key={y}>{y}</option>)}</select></label>
    <label>Move-in date<input aria-label="Move-in date" type={!t.start||/^\d{4}-\d{2}-\d{2}$/.test(t.start)?'date':'text'} value={t.start} onChange={e=>set(i,{start:e.target.value})}/></label>
    <label>Move-out date<input aria-label="Move-out date" type={!t.end||/^\d{4}-\d{2}-\d{2}$/.test(t.end)?'date':'text'} value={t.end} min={/^\d{4}-\d{2}-\d{2}$/.test(t.start)?t.start:undefined} onChange={e=>set(i,{end:e.target.value})}/></label>
   </div>
   <section className="accom-edit-card" aria-label={'Booking options for tenancy '+(i+1)}>
    <header className="accom-edit-card-heading"><strong>Payment & booking options</strong><button type="button" className="outline ae-add-plus" aria-label={'Add booking option '+(i+1)} disabled={(t.booking_options||[]).length>=20} onClick={()=>set(i,{booking_options:[...(t.booking_options||[]),emptyBooking()]})}><Plus size={16}/></button></header>
    <div className="accom-edit-card-body"><p>Enter only confirmed combinations. Leave unconfirmed details blank.</p>
    {(t.booking_options||[]).map((option,j)=>{
      const change=(patch:Partial<BookingOption>)=>set(i,{booking_options:(t.booking_options||[]).map((v,k)=>k===j?{...v,...patch}:v)})
      return <fieldset className="tenancy-edit-card" key={j}><legend>Booking option {j+1}</legend>
      <button type="button" className="outline tiny" aria-label={'Remove booking option '+(j+1)} onClick={()=>set(i,{booking_options:(t.booking_options||[]).filter((_,k)=>k!==j)})}><Trash2 size={14}/></button>
      <div className="form-grid">
      <label>Payment instalments<select value={option.instalments??''} onChange={e=>change({instalments:e.target.value?Number(e.target.value):null})}><option value="">Not confirmed</option>{[1,2,3,4,5,6].map(n=><option key={n} value={n}>{n}</option>)}</select></label>
      <label>Guarantor<select value={option.guarantor} onChange={e=>change({guarantor:e.target.value})}><option value="">Not confirmed</option><option value="no_uk_required">No UK guarantor required</option><option value="international_accepted">International guarantor accepted</option><option value="uk_required">UK guarantor required</option></select></label>
      <label>Sharing preference<select value={option.sharing} onChange={e=>change({sharing:e.target.value})}><option value="">Not confirmed</option><option value="female_only">Female-only</option><option value="male_only">Male-only</option><option value="mixed">Mixed flats</option></select></label>
      <label>Group bookings<select value={option.group_booking==null?'':String(option.group_booking)} onChange={e=>change({group_booking:e.target.value===''?null:e.target.value==='true'})}><option value="">Not confirmed</option><option value="true">Accepted</option><option value="false">Not accepted</option></select></label>
      </div><fieldset><legend>Eligible student types</legend>{['undergraduate','postgraduate','mature','exchange'].map(v=><label className="checkline" key={v}><input type="checkbox" checked={option.student_types.includes(v)} onChange={e=>change({student_types:e.target.checked?[...option.student_types,v]:option.student_types.filter(x=>x!==v)})}/>{v.charAt(0).toUpperCase()+v.slice(1)}</label>)}</fieldset></fieldset>
    })}</div>
   </section>
   <label>Availability details<input value={t.availability||''}
     onChange={e=>set(i,{availability:e.target.value})}/></label>
   <label className="checkline" style={{display:'flex',alignItems:'center',gap:8}}><input type="checkbox" style={{width:16,height:16,minHeight:0,minWidth:0,margin:0,accentColor:'#df2024'}} checked={!!t.illustrative}
     onChange={e=>set(i,{illustrative:e.target.checked})}/> Illustrative price / dates — not verified</label>

  </fieldset>)}
 </section>
}

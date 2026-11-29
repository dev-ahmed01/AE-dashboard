import {useState} from 'react'
import {Download,Upload,Check,Plus} from 'lucide-react'
type Row={id?:number;name:string;city:string;slug:string}
type Result={count:number;rows:Row[];created:boolean}
type Props={sources:{id:number;name:string;city:string}[];request:(payload:{csv_text:string;copy_layout_id:number|null;preview:boolean})=>Promise<Result>;onComplete:(count:number)=>void}
const header='name,city,country,address,postcode,university,description,slug,seo_title,meta_description'
export default function BulkListingWorkspace({sources,request,onComplete}:Props){
 const [csv,setCsv]=useState(header+'\n'),[source,setSource]=useState(''),[result,setResult]=useState<Result|null>(null),[error,setError]=useState(''),[busy,setBusy]=useState(false)
 const change=(value:string)=>{setCsv(value);setResult(null);setError('')}
 const download=()=>{const url=URL.createObjectURL(new Blob([header+'\n'],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='accom-listing-import.csv';a.click();URL.revokeObjectURL(url)}
 const execute=async(preview:boolean)=>{setBusy(true);setError('');try{const response=await request({csv_text:csv,copy_layout_id:source?Number(source):null,preview});setResult(response);if(response.created)onComplete(response.count)}catch(e){setResult(null);setError((e as Error).message)}finally{setBusy(false)}}
 return <section className="category-form-card ae-bulk-import" aria-label="Bulk create listings">
  <header><h2>Bulk create listings</h2><p>Import up to 100 properties using Listing Page 2. Every row becomes a separate unpublished draft.</p></header>
  <label>Reusable layout<select aria-label="Reusable layout" value={source} disabled={busy} onChange={e=>{setSource(e.target.value);setResult(null)}}><option value="">Master · Listing Page 2</option>{sources.map(p=><option key={p.id} value={p.id}>{p.name}{p.city?' · '+p.city:''} (layout only)</option>)}</select></label>
  <div className="ae-import-tools"><button type="button" className="outline" onClick={download}><Download size={16}/> CSV template</button><label className="outline ae-import-file"><Upload size={16}/> Upload CSV<input type="file" aria-label="Upload CSV" accept=".csv,text/csv" disabled={busy} onChange={async e=>{const file=e.target.files?.[0];if(!file)return;if(file.size>200000){setError('CSV must be smaller than 200 KB.');return}try{change(await file.text())}catch{setError('Could not read CSV file.')}}}/></label></div>
  <label>CSV data<textarea aria-label="CSV data" rows={8} value={csv} disabled={busy} onChange={e=>change(e.target.value)}/></label><small>Required: name and city. Other columns are optional. Put values containing commas inside quotation marks. Photos, rooms, amenities and policies are added independently in each draft.</small>
  {error&&<p className="error" role="alert">{error}</p>}
  {result&&!result.created&&<div className="ae-import-results"><strong><Check size={16}/> {result.count} valid listings</strong><div className="ae-import-scroll"><table><thead><tr><th>Property</th><th>City</th><th>URL slug</th></tr></thead><tbody>{result.rows.map(r=><tr key={r.slug}><td>{r.name}</td><td>{r.city}</td><td>{r.slug}</td></tr>)}</tbody></table></div></div>}
  <div className="category-form-actions"><button type="button" className="outline" disabled={busy||!csv.trim()} onClick={()=>void execute(true)}>Validate CSV</button><button type="button" className="primary" disabled={busy||!result||result.created} onClick={()=>void execute(false)}><Plus size={16}/> {result&&!result.created?'Create '+result.count+' drafts':'Create drafts'}</button></div>
 </section>
}

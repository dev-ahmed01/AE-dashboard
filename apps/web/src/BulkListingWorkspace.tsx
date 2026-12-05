import {useState,useEffect} from 'react'
import {Download,Upload,Check,Plus} from 'lucide-react'
type Row={id?:number;name:string;city:string;slug:string}
type Result={count:number;rows:Row[];created:boolean}
type WorkbookRow=Row&{external_id:string;rooms:number;tenancies:number;amenities:number;photos:number}
type WorkbookResult={count:number;rows:WorkbookRow[];created:boolean;duplicate?:boolean;batch_id?:string;errors:{sheet:string;row:number;message:string}[];validation_digest:string;status?:string}
type ImportHistory={id:string;provider_id:string;created_at:string;count:number;status:string}
type Props={canRollback:boolean;workbookRollback:(id:string)=>Promise<{status:string}>;workbookRequest:(payload:FormData)=>Promise<WorkbookResult>;workbookTemplate:()=>Promise<Blob>;workbookHistory:()=>Promise<ImportHistory[]>;workbookReceipt:(id:string)=>Promise<{rows:WorkbookRow[];status:string}>;sources:{id:number;name:string;city:string}[];request:(payload:{csv_text:string;copy_layout_id:number|null;preview:boolean})=>Promise<Result>;onComplete:(count:number)=>void}
const header='name,city,country,address,postcode,university,description,slug,seo_title,meta_description'
function CsvImport({sources,request,onComplete}:Props){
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


export default function BulkListingWorkspace(props:Props){
 const [mode,setMode]=useState<'xlsx'|'csv'>('xlsx')
 return <div><div className="ae-import-tools" role="group" aria-label="Import format"><button type="button" className={mode==='xlsx'?'primary':'outline'} onClick={()=>setMode('xlsx')}>Excel workbook</button><button type="button" className={mode==='csv'?'primary':'outline'} onClick={()=>setMode('csv')}>Simple CSV</button></div>{mode==='csv'?<CsvImport {...props}/>:<WorkbookImport {...props}/>}</div>
}

function WorkbookImport({sources,workbookRequest,workbookTemplate,workbookHistory,workbookReceipt,workbookRollback,canRollback,onComplete}:Props){
 const [file,setFile]=useState<File|null>(null),[source,setSource]=useState(''),[result,setResult]=useState<WorkbookResult|null>(null),[error,setError]=useState(''),[busy,setBusy]=useState(false),[history,setHistory]=useState<ImportHistory[]>([]),[historyError,setHistoryError]=useState('')
 const [showHistory,setShowHistory]=useState(false),[receipt,setReceipt]=useState<{id:string;rows:WorkbookRow[];status:string}|null>(null)
 const refreshHistory=async()=>{try{setHistory(await workbookHistory());setHistoryError('')}catch{setHistoryError('Could not load import history.')}} 
 useEffect(()=>{if(showHistory)void refreshHistory()},[showHistory])
 const reset=()=>{setResult(null);setError('')}
 const saveBlob=(blob:Blob,name:string)=>{const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
 const download=async()=>{try{saveBlob(await workbookTemplate(),'accom-onboarding.xlsx')}catch(e){setError((e as Error).message)}}
 const execute=async(preview:boolean)=>{if(!file)return;setBusy(true);setError('');try{const form=new FormData();form.append('file',file);form.append('preview',String(preview));if(source)form.append('copy_layout_id',source);if(!preview&&result)form.append('validation_digest',result.validation_digest);const data=await workbookRequest(form);setResult(data);if(data.created&&!data.duplicate){void refreshHistory()}}catch(e){setError((e as Error).message);setResult(null)}finally{setBusy(false)}}
 const ready=!!result&&!result.created&&!result.errors.length&&result.count>0
 return <section className="category-form-card ae-bulk-import" aria-label="Advanced bulk onboarding">
 <header><h2>Bulk create listings</h2><p>Import up to 1,000 properties with linked room types, tenancies, booking options, amenities, gallery, landmarks and policies. Every property remains an unpublished draft.</p></header>
 <label>Reusable layout<select value={source} disabled={busy} onChange={e=>{setSource(e.target.value);reset()}}><option value="">Master · Listing Page 2</option>{sources.map(p=><option key={p.id} value={p.id}>{p.name} · {p.city} (layout only)</option>)}</select></label>
 <div className="ae-import-tools"><button type="button" className="outline" disabled={busy} onClick={()=>void download()}><Download size={16}/> Excel template</button><label className="outline ae-import-file"><Upload size={16}/> Upload workbook<input type="file" aria-label="Upload workbook" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" disabled={busy} onChange={e=>{reset();const f=e.target.files?.[0];if(!f){setFile(null);return}if(f.size>8*1024*1024){setFile(null);setError('Workbook must be 8 MB or smaller.');return}setFile(f)}}/></label></div>
 <small>{file?file.name:'Choose an XLSX workbook. Reuse the Provider sheet for subsequent batches.'}</small>
 {error&&<p className="error" role="alert">{error}</p>}
 {result&&<div className="ae-import-results"><strong>{result.created?<><Check size={16}/> {result.duplicate?'Previously imported':'Drafts created'} · {result.count} properties</>:result.errors.length?result.errors.length+' reported validation issues':result.count+' valid properties'}</strong>
 {result.errors.length>0&&<div className="ae-import-scroll"><table><thead><tr><th>Sheet</th><th>Row</th><th>Issue</th></tr></thead><tbody>{result.errors.map((e,i)=><tr key={i}><td>{e.sheet}</td><td>{e.row}</td><td>{e.message}</td></tr>)}</tbody></table></div>}
 <div className="ae-import-scroll"><table><thead><tr><th>Property</th><th>City</th><th>Rooms</th><th>Tenancies</th><th>Amenities</th><th>Photos</th></tr></thead><tbody>{result.rows.map(r=><tr key={r.external_id}><td>{r.name}</td><td>{r.city}</td><td>{r.rooms}</td><td>{r.tenancies}</td><td>{r.amenities}</td><td>{r.photos}</td></tr>)}</tbody></table></div>
 {result.created&&<p>Receipt: {result.batch_id}. {result.status==='rolled_back'?'This batch was rolled back.':'Drafts must be reviewed before publication.'}</p>}</div>}
 <div className="category-form-actions"><button type="button" className="outline" disabled={!file||busy} onClick={()=>void execute(true)}>Validate workbook</button><button type="button" className="primary" disabled={!ready||busy} onClick={()=>void execute(false)}><Plus size={16}/> {ready?'Create '+result!.count+' drafts':'Create drafts'}</button>{result?.created&&result.status!=='rolled_back'&&<button type="button" className="outline" onClick={()=>onComplete(result.count)}>View properties</button>}</div>
 <button type="button" className="outline" aria-expanded={showHistory} onClick={()=>setShowHistory(v=>!v)}>Import history</button>
 {showHistory&&<div className="ae-import-results">{historyError&&<p role="alert">{historyError}</p>}<div className="ae-import-scroll"><table><thead><tr><th>Provider</th><th>Date</th><th>Properties</th><th>Status</th><th>Receipt</th></tr></thead><tbody>{history.map(b=><tr key={b.id}><td>{b.provider_id}</td><td>{new Date(b.created_at).toLocaleDateString()}</td><td>{b.count}</td><td>{b.status}</td><td><button type="button" className="outline tiny" onClick={async()=>{try{setReceipt({id:b.id,...await workbookReceipt(b.id)})}catch(e){setHistoryError((e as Error).message)}}}>View</button></td></tr>)}</tbody></table></div>{receipt&&<div><strong>Receipt {receipt.id}</strong><p>{receipt.status} · {receipt.rows.length} properties</p><button type="button" className="outline tiny" onClick={()=>saveBlob(new Blob([JSON.stringify(receipt,null,2)],{type:'application/json'}),'accom-import-'+receipt.id+'.json')}>Download receipt</button>{canRollback&&receipt.status==='created'&&<button type="button" className="outline tiny" disabled={busy} onClick={async()=>{if(!window.confirm('Remove every untouched draft in this import? Edited or published properties block the entire rollback.'))return;setBusy(true);try{const data=await workbookRollback(receipt.id);setReceipt({...receipt,status:data.status});setResult(old=>old?.batch_id===receipt.id?{...old,status:data.status}:old);await refreshHistory()}catch(e){setHistoryError((e as Error).message)}finally{setBusy(false)}}}>Roll back untouched drafts</button>}</div>}</div>}
 </section>
}

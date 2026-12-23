import {useState,useEffect} from 'react'
import {Download,Upload,Check,Plus} from 'lucide-react'
type Row={id?:number;name:string;city:string;slug:string}
type RowError={sheet:string;row:number;message:string}
type Result={count:number;rows:Row[];created:boolean;errors:RowError[]}
type WorkbookRow=Row&{external_id:string;rooms:number;tenancies:number;amenities:number;photos:number;skipped?:boolean}
type WorkbookResult={count:number;rows:WorkbookRow[];created:boolean;duplicate?:boolean;batch_id?:string;errors:RowError[];validation_digest:string;status?:string}
type MappingProposal={exact:boolean;mapping:Record<string,Record<string,string|null>>;fields:Record<string,string[]>}
type ImportHistory={id:string;provider_id:string;created_at:string;count:number;status:string}
type InventoryRow={id:number;property_id:string;name:string;room_id:number;room_name:string;changes:Record<string,{before:unknown;after:unknown}>;immediate_withdrawal:boolean;requires_publication:boolean}
type InventoryResult={applied:boolean;duplicate?:boolean;batch_id?:string;rows:InventoryRow[];errors:RowError[];validation_digest:string;property_count:number;room_count:number}
type InventoryHistory={id:string;provider_id:string;created_at:string;property_count:number;room_count:number}
type InventoryProvider={provider_id:string;properties:number}
type Props={inventoryProviders:()=>Promise<InventoryProvider[]>;inventoryTemplate:(provider:string,offset:number,limit:number)=>Promise<Blob>;onInventoryComplete:(count:number)=>void;inventoryRequest:(payload:FormData)=>Promise<InventoryResult>;inventoryHistory:()=>Promise<InventoryHistory[]>;inventoryReceipt:(id:string)=>Promise<{rows:InventoryRow[]}>;canRollback:boolean;workbookRollback:(id:string)=>Promise<{status:string}>;workbookRequest:(payload:FormData)=>Promise<WorkbookResult>;workbookDetectMapping:(payload:FormData)=>Promise<MappingProposal>;workbookTemplate:()=>Promise<Blob>;workbookHistory:()=>Promise<ImportHistory[]>;workbookReceipt:(id:string)=>Promise<{rows:WorkbookRow[];status:string}>;sources:{id:number;name:string;city:string}[];request:(payload:{csv_text:string;copy_layout_id:number|null;preview:boolean;allow_partial?:boolean})=>Promise<Result>;onComplete:(count:number)=>void}
const header='name,city,country,address,postcode,university,description,slug,seo_title,meta_description'
function CsvImport({sources,request,onComplete}:Props){
 const [csv,setCsv]=useState(header+'\n'),[source,setSource]=useState(''),[result,setResult]=useState<Result|null>(null),[error,setError]=useState(''),[busy,setBusy]=useState(false),[allowPartial,setAllowPartial]=useState(false)
 const change=(value:string)=>{setCsv(value);setResult(null);setError('');setAllowPartial(false)}
 const download=()=>{const url=URL.createObjectURL(new Blob([header+'\n'],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='accom-listing-import.csv';a.click();URL.revokeObjectURL(url)}
 const execute=async(preview:boolean)=>{setBusy(true);setError('');try{const response=await request({csv_text:csv,copy_layout_id:source?Number(source):null,preview,allow_partial:!preview&&allowPartial});setResult(response);if(response.created)onComplete(response.count)}catch(e){setResult(null);setError((e as Error).message)}finally{setBusy(false)}}
 const hasErrors=!!result&&result.errors.length>0
 const ready=!!result&&!result.created&&result.count>0&&(!hasErrors||allowPartial)
 return <section className="category-form-card ae-bulk-import" aria-label="Bulk create listings">
  <header><h2>Bulk create listings</h2><p>Import up to 100 properties using Listing Page 2. Every row becomes a separate unpublished draft.</p></header>
  <label>Reusable layout<select aria-label="Reusable layout" value={source} disabled={busy} onChange={e=>{setSource(e.target.value);setResult(null)}}><option value="">Master · Listing Page 2</option>{sources.map(p=><option key={p.id} value={p.id}>{p.name}{p.city?' · '+p.city:''} (layout only)</option>)}</select></label>
  <div className="ae-import-tools"><button type="button" className="outline" onClick={download}><Download size={16}/> CSV template</button><label className="outline ae-import-file"><Upload size={16}/> Upload CSV<input type="file" aria-label="Upload CSV" accept=".csv,text/csv" disabled={busy} onChange={async e=>{const file=e.target.files?.[0];if(!file)return;if(file.size>200000){setError('CSV must be smaller than 200 KB.');return}try{change(await file.text())}catch{setError('Could not read CSV file.')}}}/></label></div>
  <label>CSV data<textarea aria-label="CSV data" rows={8} value={csv} disabled={busy} onChange={e=>change(e.target.value)}/></label><small>Required: name and city. Other columns are optional. Put values containing commas inside quotation marks. Photos, rooms, amenities and policies are added independently in each draft.</small>
  {error&&<p className="error" role="alert">{error}</p>}
  {result&&!result.created&&<div className="ae-import-results"><strong>{hasErrors?<>{result.errors.length} reported validation issues</>:<><Check size={16}/> {result.count} valid listings</>}</strong>
  {hasErrors&&<div className="ae-import-scroll"><table><thead><tr><th>Row</th><th>Issue</th></tr></thead><tbody>{result.errors.map((e,i)=><tr key={i}><td>{e.row}</td><td>{e.message}</td></tr>)}</tbody></table></div>}
  <div className="ae-import-scroll"><table><thead><tr><th>Property</th><th>City</th><th>URL slug</th></tr></thead><tbody>{result.rows.map(r=><tr key={r.slug}><td>{r.name}</td><td>{r.city}</td><td>{r.slug}</td></tr>)}</tbody></table></div>
  {hasErrors&&result.count>0&&<label className="ae-import-partial"><input type="checkbox" checked={allowPartial} onChange={e=>setAllowPartial(e.target.checked)}/> Import the {result.count} valid rows only, skipping the rows reported above</label>}</div>}
  <div className="category-form-actions"><button type="button" className="outline" disabled={busy||!csv.trim()} onClick={()=>void execute(true)}>Validate CSV</button><button type="button" className="primary" disabled={busy||!ready} onClick={()=>void execute(false)}><Plus size={16}/> {ready?(hasErrors?'Import '+result!.count+' valid rows only':'Create '+result!.count+' drafts'):'Create drafts'}</button></div>
 </section>
}


export default function BulkListingWorkspace(props:Props){
 const [mode,setMode]=useState<'xlsx'|'csv'|'inventory'>('xlsx')
 return <div><div className="ae-import-tools" role="group" aria-label="Import format"><button type="button" className={mode==='xlsx'?'primary':'outline'} onClick={()=>setMode('xlsx')}>Excel workbook</button><button type="button" className={mode==='csv'?'primary':'outline'} onClick={()=>setMode('csv')} >Simple CSV</button><button type="button" className={mode==='inventory'?'primary':'outline'} onClick={()=>setMode('inventory')}>Update inventory</button></div>{mode==='csv'?<CsvImport {...props}/>:mode==='inventory'?<InventoryUpdate {...props}/>:<WorkbookImport {...props}/>}</div>
}

function WorkbookImport({sources,workbookRequest,workbookDetectMapping,workbookTemplate,workbookHistory,workbookReceipt,workbookRollback,canRollback,onComplete}:Props){
 const [file,setFile]=useState<File|null>(null),[source,setSource]=useState(''),[result,setResult]=useState<WorkbookResult|null>(null),[error,setError]=useState(''),[busy,setBusy]=useState(false),[history,setHistory]=useState<ImportHistory[]>([]),[historyError,setHistoryError]=useState('')
 const [showHistory,setShowHistory]=useState(false),[receipt,setReceipt]=useState<{id:string;rows:WorkbookRow[];status:string}|null>(null)
 const [mappingProposal,setMappingProposal]=useState<MappingProposal|null>(null),[mappingDraft,setMappingDraft]=useState<Record<string,Record<string,string|null>>|null>(null)
 const [confirmedMapping,setConfirmedMapping]=useState<string|null>(null),[allowPartial,setAllowPartial]=useState(false)
 const refreshHistory=async()=>{try{setHistory(await workbookHistory());setHistoryError('')}catch{setHistoryError('Could not load import history.')}}
 useEffect(()=>{if(showHistory)void refreshHistory()},[showHistory])
 const reset=()=>{setResult(null);setError('');setMappingProposal(null);setMappingDraft(null);setConfirmedMapping(null);setAllowPartial(false)}
 const saveBlob=(blob:Blob,name:string)=>{const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
 const download=async()=>{try{saveBlob(await workbookTemplate(),'accom-onboarding.xlsx')}catch(e){setError((e as Error).message)}}
 const execute=async(preview:boolean,mappingJson?:string|null)=>{if(!file)return;setBusy(true);setError('');try{const form=new FormData();form.append('file',file);form.append('preview',String(preview));if(source)form.append('copy_layout_id',source);if(!preview&&result)form.append('validation_digest',result.validation_digest);const activeMapping=mappingJson!==undefined?mappingJson:confirmedMapping;if(activeMapping)form.append('mapping',activeMapping);if(!preview&&allowPartial)form.append('allow_partial','true');const data=await workbookRequest(form);setResult(data);if(data.created&&!data.duplicate){void refreshHistory()}}catch(e){setError((e as Error).message);setResult(null)}finally{setBusy(false)}}
 const validate=async()=>{if(!file)return;if(confirmedMapping){await execute(true);return}
  setBusy(true);setError('');try{const form=new FormData();form.append('file',file);const proposal=await workbookDetectMapping(form)
   if(proposal.exact){setMappingProposal(null);setMappingDraft(null);setBusy(false);await execute(true)}
   else{setMappingProposal(proposal);setMappingDraft(proposal.mapping);setResult(null);setBusy(false)}
  }catch(e){setError((e as Error).message);setBusy(false)}}
 const confirmMapping=async()=>{if(!mappingDraft)return;const json=JSON.stringify(mappingDraft);setConfirmedMapping(json);await execute(true,json)}
 const hasErrors=!!result&&result.errors.length>0
 const ready=!!result&&!result.created&&result.count>0&&(!hasErrors||allowPartial)
 const reviewSheets=mappingDraft?Object.entries(mappingDraft).filter(([,map])=>Object.entries(map).some(([h,f])=>h!==f)):[]
 return <section className="category-form-card ae-bulk-import" aria-label="Advanced bulk onboarding">
 <header><h2>Bulk create listings</h2><p>Import up to 1,000 properties with linked room types, tenancies, booking options, amenities, gallery, landmarks and policies. Every property remains an unpublished draft.</p></header>
 <label>Reusable layout<select value={source} disabled={busy} onChange={e=>{setSource(e.target.value);reset()}}><option value="">Master · Listing Page 2</option>{sources.map(p=><option key={p.id} value={p.id}>{p.name} · {p.city} (layout only)</option>)}</select></label>
 <div className="ae-import-tools"><button type="button" className="outline" disabled={busy} onClick={()=>void download()}><Download size={16}/> Excel template</button><label className="outline ae-import-file"><Upload size={16}/> Upload workbook<input type="file" aria-label="Upload workbook" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" disabled={busy} onChange={e=>{reset();const f=e.target.files?.[0];if(!f){setFile(null);return}if(f.size>8*1024*1024){setFile(null);setError('Workbook must be 8 MB or smaller.');return}setFile(f)}}/></label></div>
 <small>{file?file.name:'Choose an XLSX workbook. Reuse the Provider sheet for subsequent batches. The downloaded template includes a fictional worked example row — delete it before importing real data.'}</small>
 {error&&<p className="error" role="alert">{error}</p>}
 {mappingDraft&&!result&&<div className="ae-import-results ae-import-mapping">
  <strong>Review column mapping</strong>
  <p>Some uploaded column headers don't match the template exactly. Confirm what each one maps to before this workbook is validated — unmatched columns are not imported.</p>
  {reviewSheets.map(([sheet,map])=><div key={sheet} className="ae-import-mapping-sheet">
   <h4>{sheet}</h4>
   <div className="ae-import-scroll"><table><thead><tr><th>Uploaded column</th><th>Maps to</th></tr></thead><tbody>
   {Object.entries(map).map(([column,field])=><tr key={column}><td>{column}</td><td>
    <select aria-label={'Mapping for '+column+' in '+sheet} value={field??''} onChange={e=>{const value=e.target.value||null;setMappingDraft(prev=>prev&&({...prev,[sheet]:{...prev[sheet],[column]:value}}))}}>
     <option value="">Not imported</option>
     {(mappingProposal?.fields[sheet]||[]).map(f=><option key={f} value={f}>{f}</option>)}
    </select></td></tr>)}
   </tbody></table></div>
  </div>)}
  <div className="category-form-actions"><button type="button" className="outline" disabled={busy} onClick={()=>{setMappingProposal(null);setMappingDraft(null)}}>Cancel</button><button type="button" className="primary" disabled={busy} onClick={()=>void confirmMapping()}>Continue with this mapping</button></div>
 </div>}
 {result&&<div className="ae-import-results"><strong>{result.created?<><Check size={16}/> {result.duplicate?'Previously imported':'Drafts created'} · {result.count} properties</>:result.errors.length?result.errors.length+' reported validation issues':result.count+' valid properties'}</strong>
 {result.errors.length>0&&<div className="ae-import-scroll"><table><thead><tr><th>Sheet</th><th>Row</th><th>Issue</th></tr></thead><tbody>{result.errors.map((e,i)=><tr key={i}><td>{e.sheet}</td><td>{e.row}</td><td>{e.message}</td></tr>)}</tbody></table></div>}
 <div className="ae-import-scroll"><table><thead><tr><th>Property</th><th>City</th><th>Rooms</th><th>Tenancies</th><th>Amenities</th><th>Photos</th><th>Status</th></tr></thead><tbody>{result.rows.map(r=><tr key={r.external_id}><td>{r.name}</td><td>{r.city}</td><td>{r.rooms}</td><td>{r.tenancies}</td><td>{r.amenities}</td><td>{r.photos}</td><td>{r.skipped?<span className="ae-import-skip-badge">Skipped</span>:result.created?'Created':'Valid'}</td></tr>)}</tbody></table></div>
 {hasErrors&&!result.created&&result.count>0&&<label className="ae-import-partial"><input type="checkbox" checked={allowPartial} onChange={e=>setAllowPartial(e.target.checked)}/> Import the {result.count} valid properties only, skipping the properties reported above</label>}
 {result.created&&<p>Receipt: {result.batch_id}. {result.status==='rolled_back'?'This batch was rolled back.':'Drafts must be reviewed before publication.'}</p>}</div>}
 <div className="category-form-actions"><button type="button" className="outline" disabled={!file||busy} onClick={()=>void validate()}>Validate workbook</button><button type="button" className="primary" disabled={!ready||busy} onClick={()=>void execute(false)}><Plus size={16}/> {ready?(hasErrors?'Import '+result!.count+' valid properties only':'Create '+result!.count+' drafts'):'Create drafts'}</button>{result?.created&&result.status!=='rolled_back'&&<button type="button" className="outline" onClick={()=>onComplete(result.count)}>View properties</button>}</div>
 <button type="button" className="outline" aria-expanded={showHistory} onClick={()=>setShowHistory(v=>!v)}>Import history</button>
 {showHistory&&<div className="ae-import-results">{historyError&&<p role="alert">{historyError}</p>}<div className="ae-import-scroll"><table><thead><tr><th>Provider</th><th>Date</th><th>Properties</th><th>Status</th><th>Receipt</th></tr></thead><tbody>{history.map(b=><tr key={b.id}><td>{b.provider_id}</td><td>{new Date(b.created_at).toLocaleDateString()}</td><td>{b.count}</td><td>{b.status}</td><td><button type="button" className="outline tiny" onClick={async()=>{try{setReceipt({id:b.id,...await workbookReceipt(b.id)})}catch(e){setHistoryError((e as Error).message)}}}>View</button></td></tr>)}</tbody></table></div>{receipt&&<div><strong>Receipt {receipt.id}</strong><p>{receipt.status} · {receipt.rows.length} properties</p><button type="button" className="outline tiny" onClick={()=>saveBlob(new Blob([JSON.stringify(receipt,null,2)],{type:'application/json'}),'accom-import-'+receipt.id+'.json')}>Download receipt</button>{canRollback&&receipt.status==='created'&&<button type="button" className="outline tiny" disabled={busy} onClick={async()=>{if(!window.confirm('Remove every untouched draft in this import? Edited or published properties block the entire rollback.'))return;setBusy(true);try{const data=await workbookRollback(receipt.id);setReceipt({...receipt,status:data.status});setResult(old=>old?.batch_id===receipt.id?{...old,status:data.status}:old);await refreshHistory()}catch(e){setHistoryError((e as Error).message)}finally{setBusy(false)}}}>Roll back untouched drafts</button>}</div>}</div>}
 </section>
}


function InventoryUpdate({inventoryProviders,inventoryTemplate,inventoryRequest,inventoryHistory,inventoryReceipt,canRollback,onInventoryComplete}:Props){
 const [providers,setProviders]=useState<InventoryProvider[]>([]),[provider,setProvider]=useState(''),[offset,setOffset]=useState(0),[limit,setLimit]=useState(1000)
 const [file,setFile]=useState<File|null>(null),[result,setResult]=useState<InventoryResult|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const [history,setHistory]=useState<InventoryHistory[]>([]),[showHistory,setShowHistory]=useState(false),[receipt,setReceipt]=useState<{id:string;rows:InventoryRow[]}|null>(null)
 useEffect(()=>{let alive=true;inventoryProviders().then(v=>{if(alive)setProviders(v)}).catch(()=>{if(alive)setError('Could not load provider inventory.')});return()=>{alive=false}},[])
 const loadHistory=async()=>{try{setHistory(await inventoryHistory())}catch(e){setError((e as Error).message)}}
 const save=(blob:Blob,name:string)=>{const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
 const run=async(preview:boolean)=>{if(!file)return;if(!preview&&!window.confirm('Apply the validated changes? Room withdrawals may affect public availability immediately. New rates and tenancy changes require publication.'))return;setBusy(true);setError('');try{const payload=new FormData();payload.append('file',file);payload.append('preview',String(preview));if(!preview&&result)payload.append('validation_digest',result.validation_digest);const next=await inventoryRequest(payload);setResult(next);if(next.applied&&showHistory)await loadHistory()}catch(e){setError((e as Error).message);setResult(null)}finally{setBusy(false)}}
 const ready=!!result&&!result.applied&&!result.errors.length&&result.room_count>0
 const selected=providers.find(p=>p.provider_id===provider)
 const display=(v:unknown)=>v==null?'Not set':typeof v==='object'?JSON.stringify(v):String(v)
 return <section className="category-form-card ae-bulk-import" aria-label="Offline inventory updates">
 <header><h2>Update existing inventory</h2><p>Export provider inventory, enter only changed rates or availability, then validate and apply. Blank fields and omitted rooms stay unchanged.</p></header>
 <label>Provider<select value={provider} disabled={busy} onChange={e=>{setProvider(e.target.value);setOffset(0)}}><option value="">Select a provider</option>{providers.map(p=><option key={p.provider_id} value={p.provider_id}>{p.provider_id} · {p.properties} properties</option>)}</select></label>
 {selected&&<label>Properties per export<select value={limit} disabled={busy} onChange={e=>{setLimit(Number(e.target.value));setOffset(0)}}>{[1000,100,10].map(n=><option key={n} value={n}>{n}</option>)}</select></label>}
 {!!selected&&selected.properties>limit&&<label>Export batch<select value={offset} disabled={busy} onChange={e=>setOffset(Number(e.target.value))}>{Array.from({length:Math.ceil(selected.properties/limit)},(_,i)=><option value={i*limit} key={i}>{i*limit+1}–{Math.min((i+1)*limit,selected.properties)}</option>)}</select></label>}
 <div className="ae-import-tools"><button type="button" className="outline" disabled={!provider||busy} onClick={async()=>{setBusy(true);try{save(await inventoryTemplate(provider,offset,limit),'accom-inventory-update.xlsx')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}}><Download size={16}/> Export inventory workbook</button><label className="outline ae-import-file"><Upload size={16}/> Upload update workbook<input type="file" aria-label="Upload inventory workbook" accept=".xlsx" disabled={busy} onChange={e=>{setResult(null);setError('');const f=e.target.files?.[0];if(f&&f.size>8*1024*1024){setFile(null);setError('Workbook must be 8 MB or smaller.')}else setFile(f||null)}}/></label></div>
 <small>{file?.name||'Use the exported workbook and retain the existing room IDs and edit versions.'}</small>
 {error&&<p className="error" role="alert">{error}</p>}
 {result&&<div className="ae-import-results"><strong>{result.applied?'Inventory update applied':result.errors.length?'Validation issues':result.room_count+' rooms with changes'} · {result.property_count} properties</strong>
 {result.errors.length>0&&<div className="ae-import-scroll"><table><thead><tr><th>Sheet</th><th>Row</th><th>Issue</th></tr></thead><tbody>{result.errors.map((e,i)=><tr key={i}><td>{e.sheet}</td><td>{e.row}</td><td>{e.message}</td></tr>)}</tbody></table></div>}
 <div className="ae-import-scroll"><table><thead><tr><th>Property / room</th><th>Field</th><th>Current</th><th>Proposed</th></tr></thead><tbody>{result.rows.flatMap(r=>Object.entries(r.changes).map(([k,v])=><tr key={r.room_id+'-'+k}><td>{r.name}<br/>{r.room_name}{r.immediate_withdrawal&&<small> · Withdrawal</small>}</td><td>{k.replaceAll('_',' ')}</td><td>{display(v.before)}</td><td>{display(v.after)}</td></tr>))}</tbody></table></div>
 {result.applied&&<p>Receipt {result.batch_id}. Review affected properties and publish approved changes. Nothing was automatically published.</p>}
 {!result.applied&&!result.errors.length&&!result.room_count&&<p>No changes found in this workbook.</p>}</div>}
 <div className="category-form-actions"><button type="button" className="outline" disabled={!file||busy} onClick={()=>void run(true)}>Validate updates</button><button type="button" className="primary" disabled={!ready||busy||!canRollback} onClick={()=>void run(false)}>Apply {ready?result!.room_count+' room updates':'updates'}</button>{result?.applied&&<button type="button" className="outline" onClick={()=>onInventoryComplete(result.property_count)}>View properties</button>}</div>
 {!canRollback&&<small>Only an administrator can apply validated updates.</small>}
 <button type="button" className="outline" aria-expanded={showHistory} onClick={()=>{setShowHistory(v=>!v);if(!showHistory)void loadHistory()}}>Update history</button>
 {showHistory&&<div className="ae-import-scroll"><table><thead><tr><th>Provider</th><th>Date</th><th>Properties</th><th>Rooms</th><th>Receipt</th></tr></thead><tbody>{history.map(r=><tr key={r.id}><td>{r.provider_id}</td><td>{new Date(r.created_at).toLocaleDateString()}</td><td>{r.property_count}</td><td>{r.room_count}</td><td><button type="button" className="outline tiny" onClick={async()=>{try{setReceipt({id:r.id,...await inventoryReceipt(r.id)})}catch(e){setError((e as Error).message)}}}>View</button></td></tr>)}</tbody></table>{receipt&&<button type="button" className="outline" onClick={()=>save(new Blob([JSON.stringify(receipt,null,2)],{type:'application/json'}),'accom-update-'+receipt.id+'.json')}>Download update receipt</button>}</div>}
 </section>
}

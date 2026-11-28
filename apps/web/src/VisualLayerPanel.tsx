import {useState} from 'react'
import {Layers,Undo2,Redo2,RotateCcw} from 'lucide-react'
type StyleValue=string|number
export type VisualStyles=Record<string,Record<string,StyleValue>>
type Field={key:string;section:string;kind:string;label:string;value:string}
type Section={id:string;title:string;fields:Field[]}
type Props={sections:Section[];selected:string;onSelect:(key:string)=>void;activeSection:string;lockedSections:string[];values:Record<string,string>;styles:VisualStyles;onCopy:(key:string,value:string)=>void;onStyle:(key:string,value:VisualStyles[string])=>void;undo:()=>void;redo:()=>void;canUndo:boolean;canRedo:boolean;zoom:number;onZoom:(v:number)=>void}
export default function VisualLayerPanel(p:Props){
 const [showAll,setShowAll]=useState(false)
 const fields=p.sections.flatMap(s=>s.fields),field=fields.find(f=>f.key===p.selected)
 const locked=!!field&&p.lockedSections.includes(field.section)
 const style=field?p.styles[field.key]||{}:{}
 const canStyle=!!field&&['text','textarea','cta_label'].includes(field.kind)
 const change=(key:string,value:StyleValue|'')=>{if(!field||locked)return;const next={...style};if(value==='')delete next[key];else next[key]=value;p.onStyle(field.key,next)}
 return <div className="ae-visual-panel">
  <div className="ae-visual-toolbar"><strong><Layers size={15}/> Layers</strong><button type="button" title="Undo" aria-label="Undo edit" disabled={!p.canUndo} onClick={p.undo}><Undo2 size={16}/></button><button type="button" title="Redo" aria-label="Redo edit" disabled={!p.canRedo} onClick={p.redo}><Redo2 size={16}/></button><label>Zoom <select aria-label="Canvas zoom" value={p.zoom} onChange={e=>p.onZoom(Number(e.target.value))}>{[50,75,100,125,150].map(z=><option key={z} value={z}>{z}%</option>)}</select></label></div>
  <label className="ae-layer-select">Select layer<select aria-label="Visual layer" value={p.selected} onChange={e=>p.onSelect(e.target.value)}><option value="">Click an element or choose a layer</option>{p.sections.filter(s=>showAll||s.id===p.activeSection||s.fields.some(f=>f.key===p.selected)).map(s=><optgroup key={s.id} label={s.title}>{s.fields.map(f=><option key={f.key} value={f.key}>{f.label}{p.lockedSections.includes(s.id)?' · Static':''}</option>)}</optgroup>)}</select></label>
  <button type="button" className="ae-layer-all" onClick={()=>setShowAll(v=>!v)}>{showAll?'Current section only':'Show all layers'}</button>
  {field&&<fieldset disabled={locked} className="ae-layer-inspector"><legend>{field.label}{locked?' · Static':''}</legend><label>Content<textarea rows={2} value={p.values[field.key]??field.value} onChange={e=>p.onCopy(field.key,e.target.value)}/></label>
    {canStyle&&<><div className="ae-style-grid">
     <label>Font size (px)<input type="number" min={12} max={72} value={style.font_size??''} placeholder="Default" onChange={e=>change('font_size',e.target.value===''?'':Math.min(72,Math.max(12,Number(e.target.value))))}/></label>
     <label>Weight<select value={style.font_weight??''} onChange={e=>change('font_weight',e.target.value)}><option value="">Default</option>{['400','500','600','700'].map(v=><option key={v}>{v}</option>)}</select></label>
     <label>Alignment<select value={style.text_align??''} onChange={e=>change('text_align',e.target.value)}><option value="">Default</option>{['left','center','right'].map(v=><option key={v}>{v}</option>)}</select></label>
     <label>Font<select value={style.font_family??''} onChange={e=>change('font_family',e.target.value)}><option value="">Default</option><option>Poppins</option><option>inherit</option></select></label>
     {(['color','background_color'] as const).map(key=><label key={key}>{key==='color'?'Text colour':'Background'}<div className="ae-color-control"><input type="color" aria-label={key==='color'?'Text colour':'Background colour'} value={String(style[key]??(key==='color'?'#161616':'#ffffff'))} onChange={e=>change(key,e.target.value)}/><button type="button" onClick={()=>change(key,'')} aria-label={'Reset '+key}><RotateCcw size={13}/></button></div></label>)}
     {(['letter_spacing','margin_top','margin_bottom'] as const).map(key=><label key={key}>{key.replaceAll('_',' ')} (px)<input type="number" min={key==='letter_spacing'?-2:0} max={key==='letter_spacing'?5:80} value={style[key]??''} placeholder="Default" onChange={e=>change(key,e.target.value===''?'':Math.min(key==='letter_spacing'?5:80,Math.max(key==='letter_spacing'?-2:0,Number(e.target.value))))}/></label>)}
     </div><button type="button" className="outline tiny" onClick={()=>p.onStyle(field.key,{})}>Reset styling</button></>}
  </fieldset>}
 </div>
}

import {useState, type ReactNode} from 'react'
import {ArrowDown,ArrowUp,ChevronRight,Plus,Trash2,GripVertical,Copy} from 'lucide-react'

/** Workspace-style numbered item cards. Values remain owned by the page form. */
export default function RepeatableField<T>({title,items,create,onChange,render,describe,help}:{
  title:string;items:T[];create:()=>T;onChange:(items:T[])=>void;
  render:(item:T,change:(value:T)=>void,index:number)=>ReactNode;
  describe?:(item:T,index:number)=>string;help?:string;
}){
  const [expanded,setExpanded]=useState(true)
  const [open,setOpen]=useState<number|null>(null)
  const [dragIndex,setDragIndex]=useState<number|null>(null)
  const reorder=(from:number,to:number)=>{if(from===to||from<0||to<0||from>=items.length||to>=items.length)return;const next=[...items];const [item]=next.splice(from,1);next.splice(to,0,item);onChange(next);setOpen(to)}
  const change=(index:number,value:T)=>onChange(items.map((item,i)=>i===index?value:item))
  const add=()=>{onChange([...items,create()]);setExpanded(true);setOpen(items.length)}
  return <section className="repeater-group editor-repeat-group" aria-label={title}>
    <div className="repeater-heading editor-repeat-heading">
      <button type="button" className="repeater-toggle" aria-expanded={expanded} onClick={()=>setExpanded(v=>!v)}>
        <span><strong>{title}</strong>{help&&<small>{help}</small>}</span><ChevronRight size={15} className={expanded?'is-expanded':''}/>
      </button>
      <span className="editor-repeat-count">{items.length} {items.length===1?'item':'items'}</span>
    </div>
    {expanded&&<div className="repeater-items editor-repeat-items">{items.map((item,index)=><div className={'repeater-item editor-repeat-item '+(open===index?'is-open':'')} key={index} onDragOver={e=>{if(dragIndex!==null)e.preventDefault()}} onDrop={e=>{if(dragIndex!==null){e.preventDefault();reorder(dragIndex,index);setDragIndex(null)}}}>
      <button type="button" className="we-repeat-summary" aria-expanded={open===index} onClick={()=>setOpen(open===index?null:index)}><span className="editor-repeat-item-num">{String(index+1).padStart(2,'0')}</span><span>{describe?.(item,index)||'Item '+(index+1)}</span><ChevronRight size={15}/></button>
      {open===index&&<div className="repeater-fields editor-repeat-fields">{render(item,value=>change(index,value),index)}
        <div className="repeater-actions we-repeat-actions"><span className="ae-repeater-grip" draggable title="Drag to reorder" onDragStart={e=>{setDragIndex(index);e.dataTransfer.setData('text/plain',String(index));e.dataTransfer.effectAllowed='move'}} onDragEnd={()=>setDragIndex(null)}><GripVertical size={15}/></span><button type="button" title="Duplicate" aria-label={'Duplicate '+title+' item '+(index+1)} onClick={()=>{const next=[...items];next.splice(index+1,0,structuredClone(item));onChange(next);setOpen(index+1)}}><Copy size={15}/></button><button type="button" aria-label={'Move '+title+' item '+(index+1)+' up'} disabled={index===0} onClick={()=>reorder(index,index-1)}><ArrowUp size={15}/></button><button type="button" aria-label={'Move '+title+' item '+(index+1)+' down'} disabled={index===items.length-1} onClick={()=>reorder(index,index+1)}><ArrowDown size={15}/></button><button type="button" aria-label={'Remove '+title+' item '+(index+1)} onClick={()=>{onChange(items.filter((_,i)=>i!==index));setOpen(null)}}><Trash2 size={15}/> Remove</button></div>
      </div>}
    </div>)}{items.length===0&&<p className="repeater-empty">No entries yet.</p>}</div>}
    <button type="button" className="editor-repeat-add repeater-add" onClick={add} aria-label="Add another"><Plus size={16}/> Add another</button>
  </section>
}

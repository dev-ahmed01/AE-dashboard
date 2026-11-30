import {useEffect,useRef,useState, type ReactNode} from 'react'
import {ArrowDown,ArrowUp,ChevronDown,Plus,Trash2,GripVertical,Copy} from 'lucide-react'

/** Editor-owned ordered groups: collapsing them never drops unsaved values. */
export default function RepeatableField<T>({title,items:storedItems,create,onChange,render,describe,help,autoFirst=false}:{
  title:string;items:T[];create:()=>T;onChange:(items:T[])=>void;
  render:(item:T,change:(value:T)=>void,index:number)=>ReactNode;
  describe?:(item:T,index:number)=>string;help?:string;autoFirst?:boolean;
}){
  // Render an unsaved starter row; opening a section must not mutate its property.
  const starter=autoFirst&&storedItems.length===0
  const items=starter?[create()]:storedItems
  const [expanded,setExpanded]=useState(autoFirst||(items.length>0&&items.length<=5))
  const previousCount=useRef(items.length)
  const [dragIndex,setDragIndex]=useState<number|null>(null)
  const reorder=(from:number,to:number)=>{if(from===to||from<0||to<0||from>=items.length||to>=items.length)return;const next=[...items];const [item]=next.splice(from,1);next.splice(to,0,item);onChange(next)}
  useEffect(()=>{
    // Hydration of a template sample happens after the first editor render.
    // Make the newly filled repeaters visible without forcing huge inventories open.
    if(previousCount.current===0&&items.length>0&&items.length<=5)setExpanded(true)
    previousCount.current=items.length
  },[items.length])
  const change=(index:number,value:T)=>onChange(items.map((item,i)=>i===index?value:item))
  const move=(index:number,by:number)=>{
    const next=[...items];const destination=index+by
    if(destination<0||destination>=next.length)return
    ;[next[index],next[destination]]=[next[destination],next[index]]
    onChange(next)
  }
  const add=()=>{onChange([...items,create()]);setExpanded(true)}
  return <section className="repeater-group" aria-label={title}>
    <div className="repeater-heading">
      <button type="button" className="repeater-toggle" aria-expanded={expanded} onClick={()=>setExpanded(v=>!v)}>
        <ChevronDown size={18} className={expanded?'is-expanded':''}/>
        <span><strong>{title}</strong> <small>({storedItems.length})</small>{help&&<em>{help}</em>}</span>
      </button>
      <button type="button" className="outline repeater-add ae-add-plus" onClick={add} aria-label="Add another" title={'Add to '+title}><Plus size={18}/></button>
    </div>
    {expanded&&<div className="repeater-items">{items.map((item,index)=><div className="repeater-item" key={index} onDragOver={e=>{if(dragIndex!==null)e.preventDefault()}} onDrop={e=>{if(dragIndex!==null){e.preventDefault();reorder(dragIndex,index);setDragIndex(null)}}}>
      <div className="repeater-item-head"><span><b>{String(index+1).padStart(2,'0')}</b> {describe?.(item,index)||`Item ${index+1}`}</span>
        <div className="repeater-actions"><span className="ae-repeater-grip" draggable title="Drag to reorder" onDragStart={e=>{setDragIndex(index);e.dataTransfer.setData('text/plain',String(index));e.dataTransfer.effectAllowed='move'}} onDragEnd={()=>setDragIndex(null)}><GripVertical size={15}/></span><button type="button" title="Duplicate" aria-label={`Duplicate ${title} item ${index+1}`} onClick={()=>{const next=[...items];next.splice(index+1,0,structuredClone(item));onChange(next)}}><Copy size={15}/></button><button type="button" title="Move up" aria-label={`Move ${title} item ${index+1} up`} disabled={index===0} onClick={()=>move(index,-1)}><ArrowUp size={15}/></button>
          <button type="button" title="Move down" aria-label={`Move ${title} item ${index+1} down`} disabled={index===items.length-1} onClick={()=>move(index,1)}><ArrowDown size={15}/></button>
          <button type="button" title="Remove" aria-label={`Remove ${title} item ${index+1}`} disabled={starter} onClick={()=>onChange(items.filter((_,i)=>i!==index))}><Trash2 size={15}/></button>
        </div></div>
      <div className="repeater-fields">{render(item,value=>change(index,value),index)}</div>
    </div>)}{items.length===0&&<p className="repeater-empty">No entries yet.</p>}</div>}
  </section>
}

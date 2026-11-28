/* Live catalogue controls; the server owns all property facts and cards. */
(()=>{'use strict';
const $=id=>document.getElementById(id),container=$('cards');
if(!container)return;
const cards=[...container.querySelectorAll('.property')],compare=new Set(),storage='ae-catalogue-saved-v2';
let saved=new Set();try{saved=new Set(JSON.parse(localStorage.getItem(storage)||'[]'))}catch{}
let onlySaved=false;
const store=()=>{try{localStorage.setItem(storage,JSON.stringify([...saved]))}catch{}};
const rate=card=>card.dataset.price===''?null:Number(card.dataset.price);
const sync=()=>{
 const q=$('query').value.trim().toLowerCase(),type=$('type').value,bills=$('bills').value,sort=$('sort').value;
 const sorted=[...cards];
 if(sort==='low'||sort==='high')sorted.sort((a,b)=>{const x=rate(a),y=rate(b);if(x===null)return y===null?0:1;if(y===null)return -1;return sort==='low'?x-y:y-x});
 if(sort==='az'||sort==='za')sorted.sort((a,b)=>a.dataset.name.localeCompare(b.dataset.name)*(sort==='az'?1:-1));
 let count=0;
 for(const card of sorted){card.hidden=!!((q&&!card.dataset.search.toLowerCase().includes(q))||(type&&!card.dataset.types.split('|').includes(type))||(bills&&card.dataset.bills!=='yes')||(onlySaved&&!saved.has(card.dataset.id)));if(!card.hidden)count++;container.append(card);const save=card.querySelector('[data-save]');save.setAttribute('aria-pressed',String(saved.has(card.dataset.id)));save.textContent=saved.has(card.dataset.id)?'♥':'♡';card.querySelector('[data-compare]').setAttribute('aria-pressed',String(compare.has(card.dataset.id)))}
 let empty=container.querySelector('[data-filter-empty]');if(!empty&&cards.length){empty=document.createElement('p');empty.className='empty';empty.dataset.filterEmpty='';empty.textContent='No matching properties. Try changing your filters.';container.append(empty)}if(empty)empty.hidden=count>0;
 $('count').textContent=count+' '+(count===1?'property':'properties');
 $('savedCount').textContent=cards.filter(c=>saved.has(c.dataset.id)).length;
 $('savedOnly').setAttribute('aria-pressed',String(onlySaved));$('compareBar').hidden=!compare.size;$('compareCount').textContent=compare.size+' selected';$('openCompare').disabled=compare.size<2;
};
const choices=[...document.querySelectorAll('.ae-choice')];
function close(){choices.forEach(c=>{c.classList.remove('is-open');c.querySelector('.choice-trigger').setAttribute('aria-expanded','false');c.querySelector('.choice-menu').inert=true})}
function setChoice(c,v){const id=c.dataset.choice;$(id).value=v;for(const option of c.querySelectorAll('[role=option]')){const active=option.dataset.value===v;option.setAttribute('aria-selected',String(active));if(active)$(id+'Value').textContent=option.querySelector('span').textContent}c.classList.toggle('has-selection',v!==(id==='sort'?'default':''));}
choices.forEach(c=>{const trigger=c.querySelector('.choice-trigger'),options=[...c.querySelectorAll('[role=option]')];trigger.onclick=()=>{const was=c.classList.contains('is-open');close();if(!was){c.classList.add('is-open');trigger.setAttribute('aria-expanded','true');c.querySelector('.choice-menu').inert=false}};trigger.onkeydown=e=>{if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();if(!c.classList.contains('is-open'))trigger.click();(options.find(o=>o.getAttribute('aria-selected')==='true')||options[0])?.focus()}};options.forEach((o,i)=>{o.onclick=()=>{setChoice(c,o.dataset.value);close();trigger.focus();sync()};o.onkeydown=e=>{if(e.key==='Escape'){close();trigger.focus()}else if(['ArrowUp','ArrowDown','Home','End'].includes(e.key)){e.preventDefault();options[e.key==='Home'?0:e.key==='End'?options.length-1:(i+(e.key==='ArrowDown'?1:-1)+options.length)%options.length]?.focus()}}})});
document.addEventListener('pointerdown',e=>{if(!e.target.closest('.ae-choice'))close()});
document.addEventListener('keydown',e=>{if(e.key==='Escape')close()});
$('query').addEventListener('input',sync);
$('savedOnly').onclick=()=>{onlySaved=!onlySaved;sync()};
$('reset').onclick=()=>{$('query').value='';onlySaved=false;choices.forEach(c=>setChoice(c,c.dataset.choice==='sort'?'default':''));close();sync()};
const imageState=new WeakMap();
function slide(card,dir){const img=card.querySelector('.media img');if(!img)return;let s=imageState.get(card);if(!s){s={index:0,photos:[[img.getAttribute('src'),img.alt],...[...card.querySelectorAll('[data-photo-src]')].map(n=>[n.dataset.photoSrc,n.dataset.photoAlt])]};imageState.set(card,s)}if(s.photos.length<2)return;s.index=(s.index+dir+s.photos.length)%s.photos.length;[img.src,img.alt]=s.photos[s.index]}
container.addEventListener('click',e=>{const button=e.target.closest('button'),card=button?.closest('.property');if(!card)return;const id=card.dataset.id;if(button.hasAttribute('data-save')){saved.has(id)?saved.delete(id):saved.add(id);store();sync()}else if(button.hasAttribute('data-compare')){if(compare.has(id))compare.delete(id);else if(compare.size<3)compare.add(id);else return;sync()}else if(button.hasAttribute('data-photo'))slide(card,Number(button.dataset.photo))});
let timer=null,hover=null;function stop(){clearInterval(timer);timer=null;hover=null}
container.addEventListener('pointerover',e=>{if(e.pointerType==='touch'||matchMedia('(prefers-reduced-motion: reduce)').matches)return;const m=e.target.closest('.media');if(!m||hover===m||m.contains(e.relatedTarget))return;stop();hover=m;timer=setInterval(()=>{if(!m.matches(':hover'))return stop();slide(m.closest('.property'),1)},1800)});
container.addEventListener('pointerout',e=>{if(hover&&!hover.contains(e.relatedTarget))stop()});
$('clearCompare').onclick=()=>{compare.clear();sync()};
$('openCompare').onclick=()=>{const root=$('compareTable');root.replaceChildren();const table=document.createElement('table'),rows=cards.filter(c=>compare.has(c.dataset.id));for(const [label,fn] of [['Property',c=>c.dataset.name],['Rate',c=>c.querySelector('.rate').textContent],['Address',c=>c.querySelector('.address').textContent],['Room types',c=>c.dataset.types.replaceAll('|',', ')||'Ask our team'],['Bills',c=>c.dataset.bills?'Included':'Not confirmed']]){const tr=table.insertRow(),th=document.createElement('th');th.scope='row';th.textContent=label;tr.append(th);for(const card of rows)tr.insertCell().textContent=fn(card)}root.append(table);$('compareDialog').showModal()};
const rail=document.querySelector('.filter-shell');if(rail&&window.ResizeObserver)new ResizeObserver(()=>document.documentElement.style.setProperty('--archive-filter-height',rail.getBoundingClientRect().height+'px')).observe(rail);
sync();
})();
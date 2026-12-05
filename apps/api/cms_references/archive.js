/* Live catalogue controls; server owns all property facts and matching cards. */
(()=>{'use strict';
const $=id=>document.getElementById(id),container=$('cards');
if(!container)return;
let cards=[...container.querySelectorAll('.property')];
const compare=new Set(),compareDetails=new Map(),storage='ae-catalogue-saved-v2';
let saved=new Set();try{saved=new Set(JSON.parse(localStorage.getItem(storage)||'[]').map(String).filter(v=>/^\d+$/.test(v)).slice(0,500))}catch{}
let onlySaved=false,page=Number(container.dataset.page)||1,total=Number(container.dataset.total)||0,pages=Number(container.dataset.pages)||0;
let request=null,sequence=0,timerSearch=null,applied={},beforeDialog={};
const store=()=>{try{localStorage.setItem(storage,JSON.stringify([...saved]))}catch{}};
const advancedIds=['searchAmenities','searchDuration','searchSize','searchResidents','searchOccupancy','searchAccessibility','searchPets','searchYear','searchInstalments','searchGuarantor','searchStudentType','searchSharing','searchLocality','searchGuests','searchCommuteDestination','searchCommuteMode','searchCommuteMinutes'];
const multi=id=>[...$(id).selectedOptions].map(o=>o.value);
const readAdvanced=()=>Object.fromEntries(advancedIds.map(id=>[id,$(id).multiple?multi(id):$(id).value]));
function restoreAdvanced(values){for(const id of advancedIds){const el=$(id),v=values[id];if(el.multiple){for(const o of el.options)o.selected=(v||[]).includes(o.value)}else el.value=v||''}}
function filters(){
 const q=$('query').value.trim(),type=$('type').value,bills=$('bills').value,sort=$('sort').value;
 const result={q,city:container.dataset.city||'',sort,page,page_size:24};
 if(type)result.room_type=type;if(bills)result.bills=bills;
 if($('searchUniversity').value)result.university=$('searchUniversity').value;
 if($('searchBudget').value)result.budget=Number($('searchBudget').value);
 if($('searchMonth').value)result.move_in_month=Number($('searchMonth').value);
 for(const [id,key] of [['searchAmenities','amenities'],['searchAccessibility','accessibility'],['searchDuration','duration'],['searchOccupancy','occupancy']])if(applied[id]?.length)result[key]=applied[id];
 for(const [id,key] of [['searchSize','min_room_size'],['searchResidents','max_flat_residents'],['searchYear','move_in_year']])if(applied[id])result[key]=Number(applied[id]);
 if(applied.searchPets)result.pets=applied.searchPets==='true';
 if(applied.searchGuests)result.guests=applied.searchGuests==='true';
 if(applied.searchInstalments)result.instalments=Number(applied.searchInstalments);
 for(const [id,k] of [['searchGuarantor','guarantor'],['searchStudentType','student_type'],['searchSharing','sharing'],['searchLocality','locality']])if(applied[id])result[k]=applied[id];
 if(applied.searchCommuteDestination){result.commute_destination=applied.searchCommuteDestination;result.commute_mode=applied.searchCommuteMode;result.commute_max_minutes=Number(applied.searchCommuteMinutes)}
 if(onlySaved)result.property_ids=[...saved].map(Number);
 return result;
}
function syncState(){
 for(const card of cards){const id=card.dataset.id,save=card.querySelector('[data-save]');save.setAttribute('aria-pressed',String(saved.has(id)));save.textContent=saved.has(id)?'♥':'♡';card.querySelector('[data-compare]').setAttribute('aria-pressed',String(compare.has(id)))}
 $('count').textContent=total+' '+(total===1?'property':'properties');
 $('savedCount').textContent=saved.size;$('savedOnly').setAttribute('aria-pressed',String(onlySaved));
 $('compareBar').hidden=!compare.size;$('compareCount').textContent=compare.size+' selected';$('openCompare').disabled=compare.size<2;
 $('searchPagination').hidden=pages<=1;$('searchPage').textContent='Page '+page+' of '+Math.max(pages,1);
 $('searchPrevious').disabled=page<=1;$('searchNext').disabled=page>=pages;
}
function updateCounts(facets){
 for(const [id,kind] of [['searchUniversity','university'],['searchAmenities','amenities'],['searchAccessibility','accessibility'],['searchMonth','move_in_month'],['searchDuration','duration'],['searchOccupancy','occupancy'],['searchPets','pets'],['searchInstalments','instalments'],['searchGuarantor','guarantor'],['searchStudentType','student_type'],['searchSharing','sharing'],['searchLocality','locality'],['searchGuests','guests'],['searchCommuteDestination','commute_destination']]){
  for(const o of $(id).options){if(!o.value)continue;if(!o.dataset.label)o.dataset.label=o.textContent;o.textContent=o.dataset.label+' ('+(facets[kind]?.[o.value]||0)+')'}
 }
}
async function load(reset=true){
 if(reset)page=1;clearTimeout(timerSearch);request?.abort();const controller=new AbortController();request=controller;const seq=++sequence;
 container.setAttribute('aria-busy','true');$('searchStatus').textContent='Updating results…';
 try{
  const response=await fetch('/api/listing-search/cards',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(filters()),signal:controller.signal});
  if(!response.ok)throw new Error('Search failed');
  const data=await response.json();if(seq!==sequence)return;
  if(data.total_pages>0&&page>data.total_pages){page=data.total_pages;return load(false)}
  stop();const template=document.createElement('template');template.innerHTML=data.cards_html;container.replaceChildren(template.content);
  cards=[...container.querySelectorAll('.property')];total=data.total;pages=data.total_pages;page=data.page;
  if(!cards.length){const empty=document.createElement('p');empty.className='empty';empty.textContent='No matching properties. Try changing your filters.';container.append(empty)}
  updateCounts(data.facets);syncState();$('searchStatus').textContent='';
 }catch(e){if(e.name!=='AbortError'&&seq===sequence)$('searchStatus').textContent='Could not update results. Previous results are shown; please try again.'}
 finally{if(seq===sequence)container.setAttribute('aria-busy','false')}
}
const sync=()=>load();
const choices=[...document.querySelectorAll('.ae-choice')];
function close(){choices.forEach(c=>{c.classList.remove('is-open');c.querySelector('.choice-trigger').setAttribute('aria-expanded','false');c.querySelector('.choice-menu').inert=true})}
function setChoice(c,v){const id=c.dataset.choice;$(id).value=v;for(const option of c.querySelectorAll('[role=option]')){const active=option.dataset.value===v;option.setAttribute('aria-selected',String(active));if(active)$(id+'Value').textContent=option.querySelector('span').textContent}c.classList.toggle('has-selection',v!==(id==='sort'?'default':''));}
choices.forEach(c=>{const trigger=c.querySelector('.choice-trigger'),options=[...c.querySelectorAll('[role=option]')];trigger.onclick=()=>{const was=c.classList.contains('is-open');close();if(!was){c.classList.add('is-open');trigger.setAttribute('aria-expanded','true');c.querySelector('.choice-menu').inert=false}};trigger.onkeydown=e=>{if(['ArrowDown','ArrowUp'].includes(e.key)){e.preventDefault();if(!c.classList.contains('is-open'))trigger.click();(options.find(o=>o.getAttribute('aria-selected')==='true')||options[0])?.focus()}};options.forEach((o,i)=>{o.onclick=()=>{setChoice(c,o.dataset.value);close();trigger.focus();sync()};o.onkeydown=e=>{if(e.key==='Escape'){close();trigger.focus()}else if(['ArrowUp','ArrowDown','Home','End'].includes(e.key)){e.preventDefault();options[e.key==='Home'?0:e.key==='End'?options.length-1:(i+(e.key==='ArrowDown'?1:-1)+options.length)%options.length]?.focus()}}})});
document.addEventListener('pointerdown',e=>{if(!e.target.closest('.ae-choice'))close()});
document.addEventListener('keydown',e=>{if(e.key==='Escape')close()});
$('query').addEventListener('input',()=>{clearTimeout(timerSearch);request?.abort();sequence++;timerSearch=setTimeout(()=>load(),250)});
for(const id of ['searchUniversity','searchBudget','searchMonth'])$(id).addEventListener('change',sync);
$('searchMore').onclick=()=>{beforeDialog=readAdvanced();$('searchFilters').showModal()};
$('searchCancel').onclick=()=>{restoreAdvanced(beforeDialog);$('searchFilters').close()};
$('searchFilters').addEventListener('cancel',()=>restoreAdvanced(beforeDialog));
$('searchApply').onclick=()=>{const next=readAdvanced(),commute=[next.searchCommuteDestination,next.searchCommuteMode,next.searchCommuteMinutes];if(commute.some(Boolean)&&!commute.every(Boolean)){const missing=['searchCommuteDestination','searchCommuteMode','searchCommuteMinutes'][commute.findIndex(v=>!v)];$(missing).setCustomValidity('Select destination, mode and maximum time together.');$(missing).reportValidity();return}applied=next;$('searchFilters').close();sync()};
for(const id of ['searchCommuteDestination','searchCommuteMode','searchCommuteMinutes'])$(id).addEventListener('change',()=>{for(const field of ['searchCommuteDestination','searchCommuteMode','searchCommuteMinutes'])$(field).setCustomValidity('')});
$('searchPrevious').onclick=()=>{if(page>1){page--;load(false)}};
$('searchNext').onclick=()=>{if(page<pages){page++;load(false)}};
$('savedOnly').onclick=()=>{onlySaved=!onlySaved;sync()};
$('reset').onclick=()=>{$('query').value='';onlySaved=false;applied={};restoreAdvanced({});for(const id of ['searchUniversity','searchBudget','searchMonth'])$(id).value='';choices.forEach(c=>setChoice(c,c.dataset.choice==='sort'?'default':''));close();sync()};
const imageState=new WeakMap();
function slide(card,dir){const img=card.querySelector('.media img');if(!img)return;let s=imageState.get(card);if(!s){s={index:0,photos:[[img.getAttribute('src'),img.alt],...[...card.querySelectorAll('[data-photo-src]')].map(n=>[n.dataset.photoSrc,n.dataset.photoAlt])]};imageState.set(card,s)}if(s.photos.length<2)return;s.index=(s.index+dir+s.photos.length)%s.photos.length;[img.src,img.alt]=s.photos[s.index]}
container.addEventListener('click',e=>{const button=e.target.closest('button'),card=button?.closest('.property');if(!card)return;const id=card.dataset.id;if(button.hasAttribute('data-save')){if(saved.has(id))saved.delete(id);else if(saved.size<500)saved.add(id);store();if(onlySaved)sync();else syncState()}else if(button.hasAttribute('data-compare')){if(compare.has(id)){compare.delete(id);compareDetails.delete(id)}else if(compare.size<3){compare.add(id);compareDetails.set(id,card.cloneNode(true))}else return;syncState()}else if(button.hasAttribute('data-photo'))slide(card,Number(button.dataset.photo))});
let timer=null,hover=null;function stop(){clearInterval(timer);timer=null;hover=null}
container.addEventListener('pointerover',e=>{if(e.pointerType==='touch'||matchMedia('(prefers-reduced-motion: reduce)').matches)return;const m=e.target.closest('.media');if(!m||hover===m||m.contains(e.relatedTarget))return;stop();hover=m;timer=setInterval(()=>{if(!m.matches(':hover'))return stop();slide(m.closest('.property'),1)},1800)});
container.addEventListener('pointerout',e=>{if(hover&&!hover.contains(e.relatedTarget))stop()});
$('clearCompare').onclick=()=>{compare.clear();compareDetails.clear();syncState()};
$('openCompare').onclick=()=>{const root=$('compareTable');root.replaceChildren();const table=document.createElement('table'),rows=[...compare].map(id=>cards.find(c=>c.dataset.id===id)||compareDetails.get(id)).filter(Boolean);for(const [label,fn] of [['Property',c=>c.dataset.name],['Rate',c=>c.querySelector('.rate').textContent],['Address',c=>c.querySelector('.address').textContent],['Room types',c=>c.dataset.types.replaceAll('|',', ')||'Ask our team'],['Bills',c=>c.dataset.bills?'Included':'Not confirmed']]){const tr=table.insertRow(),th=document.createElement('th');th.scope='row';th.textContent=label;tr.append(th);for(const card of rows)tr.insertCell().textContent=fn(card)}root.append(table);$('compareDialog').showModal()};
const rail=document.querySelector('.filter-shell');if(rail&&window.ResizeObserver)new ResizeObserver(()=>document.documentElement.style.setProperty('--archive-filter-height',rail.getBoundingClientRect().height+'px')).observe(rail);
syncState();
})();
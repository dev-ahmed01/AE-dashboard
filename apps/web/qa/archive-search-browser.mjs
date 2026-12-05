import { chromium, request } from 'playwright';
import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
const base='http://127.0.0.1:5173';
const api=await request.newContext({baseURL:base});
const login=await api.post('/api/auth/login',{data:{identifier:process.env.ADMIN_USERNAME||'admin',password:process.env.ADMIN_PASSWORD||'browser-test-password-2026'}});
assert(login.ok(),await login.text());
const token=(await login.json()).token;
const headers={Authorization:'Bearer '+token};
async function create(name,price,room_type){
 const draft=await api.post('/api/admin/properties',{headers,data:{name,city:'Archive QA City',address:'10 Example Road',country:'United Kingdom',
 description:'A fully furnished student residence with dedicated study and social spaces.',gallery:[{url:'https://images.example.com/approved.jpg',alt:'Residence'}],
 landmarks:[{name:'Archive QA Campus',category:'Universities & colleges',detail:'12 minutes',commute_mode:'walk',commute_minutes:12,commute_checked_at:new Date().toISOString().slice(0,10),commute_source_url:'https://example.com/route'}],amenities:['Gym'],university:'Archive QA University',content_overrides:{'property.facts':JSON.stringify({bills:'All included',locality:'Town Centre',guests:'Yes'})}}});
 assert(draft.ok(),await draft.text());const p=await draft.json();
 const start=new Date(Date.UTC(new Date().getUTCFullYear()+1,8,1)),end=new Date(start.getTime()+51*7*86400000);
 const tenancies=room_type==='Studio'?[{weeks:51,start:start.toISOString().slice(0,10),end:end.toISOString().slice(0,10),weekly:price,availability:'Available',illustrative:false,booking_options:[{instalments:4,guarantor:'uk_required',student_types:['postgraduate'],sharing:'mixed',group_booking:true}]}]:[];
 const room=await api.post('/api/admin/properties/'+p.id+'/rooms',{headers,data:{name:room_type,room_type,price,currency:'GBP',price_period:'week',
 tenancies,availability:'available',rate_checked_at:new Date().toISOString().slice(0,10),parent_edit_version:p.edit_version}});
 assert(room.ok(),await room.text());
 const pub=await api.post('/api/admin/properties/'+p.id+'/publish',{headers});
 assert(pub.ok(),await pub.text());return p;
}
const cheap=await create('Archive QA Affordable',200,'En suite');
await create('Archive QA Studio',350,'Studio');
await mkdir('qa/evidence',{recursive:true});
const browser=await chromium.launch({headless:true});
try{
 for(const viewport of [{width:1440,height:900},{width:390,height:844}]){
  const page=await browser.newPage({viewport});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(base+'/listings/archive-qa-city',{waitUntil:'domcontentloaded'});
  await page.locator('#searchMore').waitFor();
  assert.equal(await page.locator('#cards .property').count(),2);
  const update=async action=>{const response=page.waitForResponse(r=>r.url().endsWith('/api/listing-search/cards')&&r.request().method()==='POST');await action();assert((await response).ok());await page.waitForFunction(()=>document.querySelector('#cards').getAttribute('aria-busy')==='false')};
  await update(()=>page.locator('#searchBudget').selectOption('250'));
  assert.equal(await page.locator('#cards .property').count(),1);
  assert.equal(await page.locator('#cards .property').getAttribute('data-id'),String(cheap.id));
  await update(async()=>{await page.locator('#typeTrigger').click();await page.locator('#typeMenu [data-value="studio"]').click()});
  assert.equal(await page.locator('#cards .property').count(),0);
  await update(()=>page.locator('#reset').click());
  assert.equal(await page.locator('#cards .property').count(),2);
  await page.locator('#searchMore').click();
  assert(await page.locator('#searchFilters').isVisible());
  await page.locator('#searchAmenities').selectOption('gym');
  await update(()=>page.locator('#searchApply').click());
  assert.equal(await page.locator('#cards .property').count(),2);
  await page.locator('#searchMore').click();
  await page.locator('#searchInstalments').selectOption('4');
  await page.locator('#searchGuarantor').selectOption('no_uk_required');
  await update(()=>page.locator('#searchApply').click());
  assert.equal(await page.locator('#cards .property').count(),0);
  await page.locator('#searchMore').click();
  await page.locator('#searchGuarantor').selectOption('uk_required');
  await page.locator('#searchCommuteDestination').selectOption('Archive QA City · Archive QA Campus');
  await page.locator('#searchCommuteMode').selectOption('walk');
  await page.locator('#searchCommuteMinutes').selectOption('15');
  await update(()=>page.locator('#searchApply').click());
  assert.equal(await page.locator('#cards .property').count(),1);
  assert.equal(await page.locator('#cards .property h3').innerText(),'Archive QA Studio');
  await update(()=>page.locator('#reset').click());
  await page.locator('#cards .property').first().locator('[data-save]').click();
  await update(()=>page.locator('#savedOnly').click());
  assert.equal(await page.locator('#cards .property').count(),1);
  await update(()=>page.locator('#reset').click());
  await page.screenshot({path:'qa/evidence/archive-search-'+viewport.width+'.png',fullPage:true});
  assert.deepEqual(errors,[]);
  await page.close();
 }
}finally{await browser.close();await api.dispose()}

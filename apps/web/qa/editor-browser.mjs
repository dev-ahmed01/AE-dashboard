import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const base = 'http://127.0.0.1:5173';
await mkdir('qa/evidence',{recursive:true});
const browser = await chromium.launch({headless:true});
const page = await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});
const errors = [];
page.on('pageerror', err => errors.push(err.message));

try {
  const guest = await browser.newPage();
  await guest.goto(base+'/admin',{waitUntil:'domcontentloaded'});
  await guest.waitForURL('**/login',{timeout:15000});
  assert(await guest.getByRole('heading',{name:'Log in or sign up',exact:true}).isVisible(),'Admin must go straight to login');
  assert(await guest.getByRole('button',{name:'Sign up',exact:true}).isVisible(),'Registration must be discoverable');
  await guest.getByRole('button',{name:'Show password',exact:true}).click();
  assert.equal(await guest.locator('.auth-form input[autocomplete="current-password"]').getAttribute('type'),'text');
  await guest.getByRole('button',{name:'Hide password',exact:true}).click();
  assert.equal(await guest.getByRole('button',{name:'Continue with Google'}).count(),0);
  assert.equal(await guest.getByRole('button',{name:'Continue with Apple'}).count(),0);
  await guest.getByRole('button',{name:'Forgot password?'}).click();
  assert(await guest.getByRole('heading',{name:'Reset password'}).isVisible());
  await guest.getByRole('button',{name:'Back to login'}).click();
  await guest.screenshot({path:'qa/evidence/student-login-desktop.png'});
  await guest.getByRole('button',{name:'Sign up',exact:true}).click();
  await guest.waitForURL('**/register');
  assert(await guest.getByRole('heading',{name:'Create your account',exact:true}).isVisible());
  assert.equal(await guest.getByRole('button',{name:'Continue with Google'}).isDisabled(),true);
  assert.equal(await guest.getByRole('button',{name:'Continue with Apple'}).isDisabled(),true);
  assert.equal(await guest.getByText('Social sign-in is not available yet.',{exact:true}).count(),0);
  assert.equal(await guest.locator('input[autocomplete="new-password"]').getAttribute('minlength'),'8');
  await guest.getByRole('button',{name:'Log in',exact:true}).click();
  await guest.waitForURL('**/login');
  await guest.setViewportSize({width:390,height:844});
  assert(await guest.locator('.auth-form button.primary').isVisible(),'Mobile sign-in is usable');
  assert(await guest.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),'No mobile horizontal overflow');
  await guest.screenshot({path:'qa/evidence/student-login-mobile.png',fullPage:true});
  await guest.goto(base+'/student',{waitUntil:'domcontentloaded'});
  await guest.waitForURL('**/login');
  await guest.close();
  await page.goto(base+'/login',{waitUntil:'domcontentloaded'});
  await page.getByLabel('Email or phone number').fill(process.env.ADMIN_USERNAME || 'admin');
  await page.locator('.auth-form input[type=password]').fill(process.env.ADMIN_PASSWORD || 'browser-test-password-2026');
  await page.locator('.auth-form button.primary').click();
  await page.waitForURL('**/admin',{timeout:30000});

  await page.getByRole('tab',{name:'All Properties'}).click();
  assert(await page.getByRole('tab',{name:'Add Property'}).isVisible());
  assert(await page.getByRole('tab',{name:'Edit Template'}).isVisible());
  assert.equal(await page.locator('.category-table-header').count(),1,'Minimal directory table must exist');
  assert.equal(await page.getByText('iQ Kingston',{exact:true}).count(),0,'Old seeded demo should not appear in page directory');
  await page.getByRole('tab',{name:'Add Property'}).click();
  assert.equal(await page.getByText('Select a template',{exact:true}).count(),0,'No redundant template placeholder');
  assert.equal(await page.locator('.ae-breadcrumb').count(),0,'Remove redundant breadcrumb');
  assert.equal(await page.getByText('Starting content',{exact:true}).count(),0);
  assert.equal(await page.getByText('Preview listing template',{exact:true}).count(),0);
  assert.equal(await page.getByRole('combobox',{name:'Template',exact:true}).count(),0,'Single approved property template is automatic');
  assert.equal(await page.getByRole('complementary',{name:'Property sections'}).locator('li').count(),10);
  assert.equal(await page.locator('iframe[title="Approved Property Page preview"]').count(),0);
  const createInput=page.getByRole('textbox',{name:'Property name',exact:true});
  const inputHeight=await createInput.evaluate(el=>el.getBoundingClientRect().height);
  assert(inputHeight>=40&&inputHeight<=46,'Compact desktop field height: '+inputHeight);
  assert(await page.getByRole('button',{name:'Add Property',exact:true}).isDisabled(),'Require a property name');
  await page.screenshot({path:'qa/evidence/listing-add-page.png'});
  await page.getByRole('tab',{name:'Edit Template'}).click();
  await page.getByRole('button',{name:'Save changes',exact:true}).waitFor({state:'visible'});
  await page.getByRole('switch',{name:'Default static Amenities'}).waitFor({state:'visible'});
  await page.getByRole('button',{name:'Preview',exact:true}).click();
  const fullSource=page.frameLocator('iframe[title="Latest Skill Salazar design reference"]');
  await fullSource.locator('#rooms').waitFor({state:'attached',timeout:20000});
  assert.equal(await fullSource.locator('script').count(),0,'Reference preview must be read-only');
  await page.getByRole('dialog',{name:'Latest design reference'}).getByRole('button',{name:/Close/}).click();
  await page.getByRole('tab',{name:'Add Property'}).click();
  const name = page.getByRole('textbox',{name:'Property name'});
  await name.waitFor();
  const width = await name.evaluate(el=>el.getBoundingClientRect().width);
  assert(width>=350,'Add Page name input is too narrow: '+width);
  // Seed the same demonstration data through the test API, not a production creation option.
  const openDemoFixture=async(name)=>{
    const result=await page.evaluate(async name=>{
      const response=await fetch('/api/admin/properties/draft',{method:'POST',headers:{'Content-Type':'application/json',Authorization:'Bearer '+sessionStorage.getItem('accom_token')},body:JSON.stringify({name,use_listing2_template:true,clean_start:false})});
      if(!response.ok)throw new Error('Demo fixture creation failed: '+response.status);
      return response.json();
    },name);
    await page.reload({waitUntil:'domcontentloaded'});
    await page.getByRole('tab',{name:'All Properties'}).click();
    const row=page.locator('.category-page-row').filter({hasText:'/'+result.slug+'/'});
    await row.locator('summary[aria-label="Actions"]').click();
    await row.getByRole('button',{name:'Edit property',exact:true}).click();
  };
  await openDemoFixture('Visual QA Residence');
  const editor = page.locator('.accom-page-editor');
  await editor.waitFor({state:'visible',timeout:20000});
  const appSidebar=await page.locator('.accom-editor-site-sidebar').boundingBox();
  const stacked=await page.locator('.accom-stacked-sections').boundingBox();
  const openTools=async()=>{await page.locator('.ae-section-preview-action button').first().click();await page.getByRole('dialog',{name:'Property page tools'}).waitFor()};
  const closeTools=async()=>{await page.getByRole('button',{name:'Close page tools'}).click();await page.getByRole('dialog',{name:'Property page tools'}).waitFor({state:'detached'})};
  assert(appSidebar&&stacked,'Global brand sidebar and stacked forms must render');
  assert.deepEqual((await page.getByRole('navigation',{name:'Editor navigation'}).getByRole('button').allTextContents()).map(t=>t.trim()),['Property','Archive Listing','Legal']);
  assert(appSidebar.width>=195&&stacked.x>=appSidebar.x+appSidebar.width,'Keep the original global brand sidebar');
  assert.equal(await page.locator('.accom-editor-sidebar').count(),0,'No duplicate section navigation');
  assert(stacked.width>=850,'Editor uses available full width');
  const sideTab=await page.locator('#accom-section-gallery > .accom-stack-toggle').boundingBox();
  const activePanel=await page.locator('.ae-side-section-panel').boundingBox();
  assert(sideTab&&activePanel&&activePanel.x>=sideTab.x+sideTab.width,'Section navigation sits beside the editor on desktop');
  assert.equal(await page.locator('.accom-stack-section').count(),10,'Only ten workbook editor sections must be visible');
  assert.equal(await page.locator('.ae-editor-category').count(),0,'Render sections directly in page order');
  assert.equal(await page.locator('.ae-repeater-index').count(),0,'No separate repeater overview');
  assert.equal(await page.locator('.accom-editor-list-intro').count(),0,'Linked data is the first editor card');
  assert.equal(await page.locator('.ae-linked-data').count(),0,'No duplicate linked data section');
  assert.equal(await page.locator('.accom-editor-right-panel').count(),0,'No permanent preview panel');
  assert.equal(await page.locator('.accom-editor-seo-section').count(),0,'Non-workbook SEO controls are absent');
  assert.equal(await page.locator('.ae-seo-preview-note,.ae-seo-noindex').count(),0);
  assert.equal(await page.getByText('Draft and demonstration pages always remain noindex, nofollow. No Archive is not supported by Google Search.',{exact:true}).count(),0);
  await openTools();
  const preview=await page.locator('.accom-editor-preview').boundingBox();
  assert(preview&&preview.width>=800&&preview.height>=440,'Large modal preview');

  assert.equal(await page.locator('.accom-editor-topbar').count(),0,'Remove editor breadcrumb strip');
  assert(await page.locator('.accom-editor-head-actions .primary').isVisible(),'Save draft should appear in the page header');
  const iframe = page.locator('iframe[title="Live property page visual preview"]');
  await page.screenshot({path:'qa/evidence/editor-we-layout.png'});
  await iframe.waitFor({timeout:20000});
  await page.waitForFunction(()=>{
    const frame=document.querySelector('iframe[title="Live property page visual preview"]');
    return frame?.contentDocument?.querySelector('.property-heading h1')?.textContent==='iQ Kingston';
  },null,{timeout:20000});
  const originalSections=['overview','about','offers','amenities','rooms','rules','payments','faqs','location','reviews'];
  for(const id of originalSections){
    await page.frameLocator('iframe[title="Live property page visual preview"]').locator('#'+id).waitFor({state:'attached'});
  }
  assert.equal(await page.frameLocator('iframe[title="Live property page visual preview"]').locator('style').count()>0,true,
    'Draft preview must retain original inline styling');
  assert.equal(await page.frameLocator('iframe[title="Live property page visual preview"]').locator('script[src="/archive-assets/property-v2.js"]').count(),1,
    'Draft preview must run Listing Page 2 runtime');
  assert.equal(await page.frameLocator('iframe[title="Live property page visual preview"]').locator('#railPrice').count(),1,
    'Original sticky pricing sidebar must be intact');
  assert.equal(await page.frameLocator('iframe[title="Live property page visual preview"]').locator('#weGalGrid .we-tile').count(),5,
    'Unfilled admin preview displays original sample gallery, explicitly labeled as a template example');
  assert.equal(await page.locator('.accom-template-sample-note').count(),0);
  await closeTools();
  assert.equal(await page.getByRole('textbox',{name:'Address',exact:true}).inputValue(),'15 Wood Street');
  assert.equal(await page.getByRole('combobox',{name:'City',exact:true}).inputValue(),'Kingston upon Thames');
  assert.equal(await page.locator('#accom-section-top').getByRole('combobox',{name:'Currency',exact:true}).count(),1);
  await page.locator('#accom-section-top').getByRole('combobox',{name:'Distance unit',exact:true}).selectOption('km');
  assert.equal(await page.getByLabel('Nearby university 1',{exact:true}).count(),0);
  const yearInput=page.getByRole('textbox',{name:'Built in',exact:true});
  assert.equal(await yearInput.getAttribute('placeholder'),'YYYY');
  assert.equal(await yearInput.getAttribute('maxlength'),'4');
  await yearInput.fill('2024');
  assert.equal(await yearInput.inputValue(),'2024');
  await yearInput.fill('222222222222222222');
  assert.equal(await yearInput.inputValue(),'2222');
  assert.equal(await yearInput.getAttribute('aria-invalid'),'true');
  assert.equal(await page.locator('#ae-year-hint').count(),0,'No year warning text');
  await yearInput.blur();
  assert.equal(await yearInput.inputValue(),'2024','Invalid year never enters the saved property payload');
  const fieldHeight=await yearInput.evaluate(el=>el.getBoundingClientRect().height);
  assert(fieldHeight>=36&&fieldHeight<=38,'Compact desktop fields: '+fieldHeight);
  await yearInput.hover();
  await page.mouse.wheel(0,100);
  assert.equal(await yearInput.inputValue(),'2024','Scrolling cannot increment year');
  for(const label of ['Highest floor','Total rooms']){
    const field=page.getByRole('textbox',{name:label,exact:true});
    assert.equal(await field.getAttribute('maxlength'),'3');
    assert.equal(await field.getAttribute('inputmode'),'numeric');
    await field.fill('9999');
    assert.equal(await field.inputValue(),'999');
    await field.fill('abc');
    assert.equal(await field.inputValue(),'');
    assert.equal(await field.getAttribute('placeholder'),'000');
    await field.fill('1');await field.blur();assert.equal(await field.inputValue(),'001');
    await field.fill(label==='Highest floor'?'12':'250');await field.blur();assert.equal(await field.inputValue(),label==='Highest floor'?'012':'250');
  }
  assert.equal(await page.getByRole('switch',{name:'Pets',exact:true}).count(),1);
  assert.equal(await page.getByLabel('Entrances',{exact:true}).count(),0);
  await page.screenshot({path:'qa/evidence/exact-master-draft-preview-loaded.png'});
  await page.locator('.accom-editor-head-actions').getByRole('button',{name:'Preview',exact:true}).click();
  const fullFrame=page.locator('iframe[title="Database-connected Property Page"]');
  await fullFrame.waitFor({state:'visible',timeout:20000});
  const frameSize=await fullFrame.boundingBox();
  assert(frameSize&&frameSize.height>700,'Full page preview must occupy the viewport');
  assert.equal(await page.frameLocator('iframe[title="Database-connected Property Page"]').locator('.ae-v2-preview').count(),0);
  await page.getByRole('dialog',{name:'Property Page database preview'}).getByRole('button',{name:'Close',exact:true}).click();
  await fullFrame.waitFor({state:'detached'});
  await openTools();
  const draftFrame = page.frameLocator('iframe[title="Live property page visual preview"]');
  await draftFrame.locator('#weGalGrid .we-tile').first().click();
  await draftFrame.locator('#aeV2Gallery').waitFor({state:'visible',timeout:10000});
  await draftFrame.locator('#aeV2Gallery [aria-label="Close gallery"]').click();
  await draftFrame.locator('#aeV2Gallery').waitFor({state:'hidden',timeout:10000});
  await closeTools();
  // Real file:// export, with all network requests blocked: dialogs must still work.
  const downloaded=page.waitForEvent('download',{timeout:20000});
  await page.locator('.accom-editor-head-actions').getByRole('button',{name:'HTML',exact:true}).click();
  const htmlFile=resolve('qa/evidence/standalone-listing.html');
  await (await downloaded).saveAs(htmlFile);
  const local=await browser.newPage({viewport:{width:1440,height:900}});
  await local.route(/^https?:/,route=>route.abort());
  await local.goto(pathToFileURL(htmlFile).href,{waitUntil:'domcontentloaded'});
  for(const [trigger,dialog] of [
    ['#weGalGrid [data-photo]','#aeV2Gallery'],
    ['#aboutViewMore','#aeV2About'],
    ['[data-amenity-category="bills"]','#aeV2Amenities-bills'],
    ['[data-room-details]','#aeV2RoomDetails'],
    ['#rules [data-open-dialog]','#aeV2Policy-rules-0'],
    ['#payments [data-open-dialog]','#aeV2Policy-payments-0'],
    ['#offers [data-enquire]','#aeV2Enquiry'],
    ['[data-open-dialog="aeV2Faqs"]','#aeV2Faqs'],
    ['[data-open-dialog="aeV2Landmarks"]','#aeV2Landmarks'],
  ]){
    await local.locator(trigger).first().evaluate(el=>el.click());
    await local.locator(dialog+'[open]').waitFor({state:'visible',timeout:5000});
    await local.locator(dialog+' [data-dialog-close]').first().evaluate(el=>el.click());
    await local.locator(dialog+'[open]').waitFor({state:'detached',timeout:5000});
  }
  assert(await local.locator('#aeV2Form button[type=submit]').isDisabled(),'Export cannot submit enquiries');
  await local.close();
  await page.locator('#accom-section-rooms > .accom-stack-toggle').click();
  const rooms=page.locator('#accom-section-rooms');
  await rooms.getByRole('spinbutton',{name:'Saver En Suite price',exact:true}).fill('299');
  await openTools();
  await page.waitForFunction(()=>document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument?.querySelector('#railPrice')?.textContent.includes('£299'),null,{timeout:20000});
  await closeTools();
  assert((await rooms.locator('.ae-derived-value').innerText()).includes('£299/wk'));
  await rooms.getByRole('spinbutton',{name:'Saver En Suite price',exact:true}).fill('315');
  await openTools();
  await page.waitForFunction(()=>document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument?.querySelector('#railPrice')?.textContent.includes('£315'),null,{timeout:20000});
  await page.getByLabel('Preview popup').selectOption('room');
  await draftFrame.locator('#aeV2RoomDetails[open]').waitFor({timeout:10000});
  assert((await draftFrame.locator('#aeV2RoomBody').innerText()).includes('£315'));
  await draftFrame.locator('#aeV2RoomDetails [aria-label="Close room details"]').click();
  await draftFrame.locator('#aeV2RoomDetails').waitFor({state:'hidden'});
  await page.getByLabel('Preview popup').selectOption('amenities-bills');
  await draftFrame.locator('#aeV2Amenities-bills[open]').waitFor({timeout:10000});
  assert((await draftFrame.locator('#aeV2Amenities-bills').innerText()).includes('Wi-Fi'));
  await draftFrame.locator('#aeV2Amenities-bills [data-dialog-close]').click();
  await draftFrame.locator('#aeV2Amenities-bills').waitFor({state:'hidden'});
  await page.getByLabel('Preview popup').selectOption('amenities-common');
  await draftFrame.locator('#aeV2Amenities-common[open]').waitFor({timeout:10000});
  await draftFrame.locator('#aeV2Amenities-common [data-dialog-close]').click();
  await draftFrame.locator('#aeV2Amenities-common').waitFor({state:'hidden'});
  await page.getByLabel('Preview popup').selectOption('compare');
  await draftFrame.locator('#aeV2Compare[open]').waitFor({timeout:10000});
  assert((await draftFrame.locator('#aeV2CompareBody').innerText()).includes('Silver En Suite'));
  await draftFrame.locator('#aeV2Compare [aria-label="Close comparison"]').click();
  await draftFrame.locator('#aeV2Compare').waitFor({state:'hidden'});
  for(const [choice,id] of [['about','aeV2About'],['amenities','aeV2Amenities'],['landmarks','aeV2Landmarks'],['faq','aeV2Faqs'],['enquiry','aeV2Enquiry']]){
    await page.getByLabel('Preview popup').selectOption(choice);
    await draftFrame.locator('#'+id+'[open]').waitFor({timeout:10000});
    if(choice==='enquiry')assert(await draftFrame.locator('#aeV2Form button[type=submit]').isDisabled());
    await draftFrame.locator('#'+id+' [data-dialog-close]').click();
    await draftFrame.locator('#'+id).waitFor({state:'hidden'});
  }
  await closeTools();
  if(!(await page.getByRole('textbox',{name:'Property name',exact:true}).isVisible()))await page.locator('#accom-section-top > .accom-stack-toggle').click();



  await page.locator('#accom-section-location > .accom-stack-toggle').click();
  const landmarkGroup=page.locator('#accom-section-location').getByRole('region',{name:'Universities & colleges',exact:true});
  if(!await landmarkGroup.getByRole('textbox',{name:'Name',exact:true}).count())await landmarkGroup.getByRole('button',{name:'Add another'}).click();
  if(await landmarkGroup.locator('.repeater-toggle').getAttribute('aria-expanded')!=='true')await landmarkGroup.locator('.repeater-toggle').click();
  assert(await landmarkGroup.getByRole('textbox',{name:'Name',exact:true}).first().isVisible(),'Landmarks open with editable rows');
  assert.equal(await landmarkGroup.getByRole('spinbutton',{name:/Distance/}).count(),await landmarkGroup.getByRole('textbox',{name:'Name',exact:true}).count());
  assert.equal(await landmarkGroup.getByLabel('Directions link').count(),0);
  assert.equal(await page.getByRole('button',{name:'Preview landmarks popup',exact:true}).count(),0);
  const offerEditor=page.locator('#accom-section-offers');
  const offerToggle=offerEditor.locator('.accom-stack-toggle');
  if(await offerToggle.getAttribute('aria-expanded')!=='true')await offerToggle.click();
  assert.equal(await offerEditor.getByRole('combobox',{name:/Offer type [1-4]/}).count(),0);
  const offerRepeater=offerEditor.getByRole('region',{name:'Offers',exact:true});
  const offerGroupToggle=offerRepeater.locator('.repeater-toggle');
  if(await offerGroupToggle.getAttribute('aria-expanded')!=='true')await offerGroupToggle.click();
  await offerRepeater.getByRole('button',{name:'Add another'}).click();
  await offerRepeater.getByRole('textbox',{name:'Statement'}).last().fill('Get £100 cashback when you book');
  await offerRepeater.getByRole('textbox',{name:'Highlight'}).last().fill('£100 cashback');
  assert.equal(await offerEditor.locator('.ae-icon-select').count(),0);
  await openTools();
  await page.waitForFunction(()=>Array.from(document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument?.querySelectorAll('#offers .ae-ticket-copy strong')||[]).some(el=>el.textContent==='£100 cashback'),null,{timeout:20000});

  await closeTools();
  if(await page.locator('#accom-section-top > .accom-stack-toggle').getAttribute('aria-expanded')!=='true')await page.locator('#accom-section-top > .accom-stack-toggle').click();
  await openTools();
  await page.locator('.accom-editor-preview-controls').getByRole('button',{name:'Original',exact:true}).click();
  const sourceFrame=page.frameLocator('iframe[title="Complete original Accom source page"]');
  await sourceFrame.locator('#payments').waitFor({state:'attached',timeout:20000});
  await page.locator('.accom-editor-preview-controls').getByRole('button',{name:'Draft',exact:true}).click();
  await closeTools();
  await page.getByRole('textbox',{name:'Property name'}).fill('Visual QA Updated Residence');
  await page.getByRole('combobox',{name:'City',exact:true}).fill('Birmingham');
  await page.getByRole('textbox',{name:'Address',exact:true}).fill('10 Example Road');
  await page.getByRole('button',{name:/About property/}).click();
  await page.getByRole('textbox',{name:'Property description'}).fill(
    'A demonstration accommodation listing for testing the Category editing experience.'
  );
  await openTools();
  await page.waitForFunction(()=>{
    const iframe=document.querySelector('iframe[title="Live property page visual preview"]');
    return iframe?.contentDocument?.querySelector('.property-heading h1')?.textContent==='Visual QA Updated Residence';
  },null,{timeout:20000});
  await closeTools();

  await page.getByRole('button',{name:/Photo gallery/}).click();
  await page.getByLabel('Upload photos',{exact:true}).setInputFiles(resolve('public/accom-template/assets/ensuite.webp'));
  await page.locator('.ae-gallery-photo').nth(5).waitFor({timeout:20000});
  await page.getByRole('combobox',{name:'Photo 6 category'}).selectOption('Studios');
  await page.getByRole('switch',{name:'Highlight photo 6'}).click();
  assert.equal(await page.locator('.ae-gallery-toggle[aria-checked="true"]').count(),1);
  const highlightedUrl=await page.locator('.ae-gallery-photo.is-highlight img').getAttribute('src');
  await openTools();
  await page.waitForFunction(expected=>{
    const frame=document.querySelector('iframe[title="Live property page visual preview"]');
    return frame?.contentDocument?.querySelector('#weGalGrid img')?.getAttribute('src')===expected;
  },highlightedUrl,{timeout:20000});
  await page.screenshot({path:'qa/evidence/editor-desktop.png'});
  await closeTools();
  assert.equal(await page.getByRole('button',{name:'Visual editor',exact:true}).count(),0,'Visual editor shortcut removed');
  assert.equal(await page.locator('.ae-custom-panel').count(),0,'No canvas controls in content editor');


  await page.getByRole('button',{name:/About property/}).click();
  assert.equal(await page.locator('#accom-section-overview textarea').count(),1,'Only one description input');
  assert.equal(await page.getByRole('region',{name:'Property highlight pills'}).count(),0);
  const longDescription='Premium student support is available at this property. '+ 'Residents have access to comfortable shared spaces and useful local transport connections. '.repeat(4);
  await page.getByRole('textbox',{name:'Property description'}).fill(longDescription);
  await openTools();

  await page.getByLabel('Preview popup').selectOption('about');
  await draftFrame.locator('#aeV2About[open]').waitFor({timeout:15000});
  assert((await draftFrame.locator('#aeV2About').innerText()).includes('useful local transport connections'));
  await closeTools();

  assert.equal(await page.locator('.accom-stack-section').count(),10,
    'Only workbook content sections remain');
  // Fixed design headings remain template-owned.
  await page.locator('#accom-section-amenities > .accom-stack-toggle').click();
  assert.equal(await page.locator('#accom-section-amenities .accom-copy-panel').count(),0);
  const amenityEditor=page.locator('#accom-section-amenities');
  assert.equal(await amenityEditor.getByRole('switch').count(),13);
  assert.equal(await amenityEditor.getByRole('region',{name:'Bills Included',exact:true}).getByRole('textbox').count(),5);
  assert.equal(await amenityEditor.locator('.ae-bills-grid').evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(' ').length),3);
  const switchColumns=await amenityEditor.locator('.ae-amenity-switch-grid').first().locator('button[role=switch]').evaluateAll(nodes=>nodes.map(n=>Math.round(n.getBoundingClientRect().right)));
  assert.equal(new Set(switchColumns).size,2,'Desktop amenity switches are aligned to two fixed columns');
  const cinema=amenityEditor.getByRole('switch',{name:'Include Cinema room',exact:true});
  const before=await cinema.getAttribute('aria-checked');
  await cinema.click();
  assert.notEqual(await cinema.getAttribute('aria-checked'),before);
  await openTools();
  await page.waitForFunction(expected=>Array.from(document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument?.querySelectorAll('.amx-item span,.ae-amx-category-details li span')||[]).some(el=>el.textContent.trim().toLowerCase()==='cinema room')===expected,before!=='true',{timeout:20000});
  await closeTools();
  await cinema.click();
  assert.equal(await cinema.getAttribute('aria-checked'),before);
  const billValue=amenityEditor.getByRole('textbox',{name:'Wi-Fi value',exact:true});
  assert.equal(await billValue.getAttribute('maxlength'),'3');
  await billValue.fill('001');assert.equal(await billValue.inputValue(),'001');
  await billValue.fill('999999');assert.equal(await billValue.inputValue(),'999');
  await billValue.fill('100');
  assert.equal(await billValue.inputValue(),'100');
  await billValue.hover();
  await page.mouse.wheel(0,100);
  assert.equal(await billValue.inputValue(),'100','Scrolling cannot change monthly amount');
  await openTools();
  await page.waitForFunction(()=>Array.from(document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument?.querySelectorAll('.amx-item')||[]).some(el=>el.querySelector('.ae-amenity-name')?.textContent==='Wi-Fi'&&/^[^0-9]*100 \/ month$/.test(el.querySelector('del')?.textContent||'')),null,{timeout:20000});
  await closeTools();
  await amenityEditor.getByRole('combobox',{name:'Car parking',exact:true}).selectOption('Included');
  const other=amenityEditor.getByRole('region',{name:'Other special',exact:true});
  await other.getByRole('button',{name:'Add another'}).click();
  await other.getByRole('textbox',{name:'Amenity name',exact:true}).last().fill('QA music room');
  await other.getByRole('button',{name:'Add another'}).click();
  await other.getByRole('textbox',{name:'Amenity name',exact:true}).last().fill('QA craft room');
  const common=amenityEditor.getByRole('region',{name:'Other common',exact:true});
  await common.getByRole('button',{name:'Add another'}).click();
  await common.getByRole('textbox',{name:'Amenity name',exact:true}).last().fill('QA parcel lockers');
  await common.getByRole('button',{name:'Add another'}).click();
  await common.getByRole('textbox',{name:'Amenity name',exact:true}).last().fill('QA reading lounge');
  const otherBills=amenityEditor.getByRole('region',{name:'Other bills',exact:true});
  await otherBills.getByRole('button',{name:'Add another'}).click();
  await otherBills.getByRole('textbox',{name:'Bill name',exact:true}).last().fill('QA TV licence');
  await otherBills.getByRole('textbox',{name:'Monthly amount',exact:true}).last().fill('12');
  await amenityEditor.getByRole('textbox',{name:'Laundry',exact:true}).fill('8');
  assert(await otherBills.locator('.ae-monthly-bill-unit').last().isVisible());
  await openTools();
  await page.waitForFunction(()=>{const doc=document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument;const t=doc?.body?.textContent||'';return t.includes('QA music room')&&t.includes('QA craft room')&&t.includes('QA parcel lockers')&&t.includes('QA reading lounge')&&Array.from(doc?.querySelectorAll('.amx-group-bills .amx-item')||[]).some(el=>el.querySelector('.ae-amenity-name')?.textContent==='QA TV licence'&&/^[^0-9]*12 \/ month$/.test(el.querySelector('del')?.textContent||''))&&/Laundry · [^0-9]*8 \/ month/.test(t)&&['special','bills','common'].every(cat=>doc?.querySelector('.amx-group-'+cat+' .amx-item'))},null,{timeout:20000});
  await closeTools();
  const games=amenityEditor.getByRole('region',{name:'Outdoor games',exact:true});
  await games.getByRole('button',{name:'Add another'}).click();
  await games.getByRole('textbox',{name:'Game name'}).last().fill('QA badminton');
  await games.getByRole('button',{name:'Add another'}).click();
  await games.getByRole('textbox',{name:'Game name'}).last().fill('QA outdoor chess');
  assert.equal(await games.getByRole('textbox',{name:'Game name'}).count(),2);
  assert.equal(await amenityEditor.getByRole('button',{name:'Add common amenities amenity',exact:true}).count(),0);
  assert.equal(await amenityEditor.getByRole('combobox').count(),1,'Only parking has a dropdown');
  const rules=page.locator('#accom-section-rules');
  if(await rules.locator('.accom-stack-toggle').getAttribute('aria-expanded')!=='true')await rules.locator('.accom-stack-toggle').click();
  assert.equal(await rules.getByLabel('Check-in time',{exact:true}).count(),0,'No mandatory fixed check-in field');
  assert.equal(await rules.getByRole('textbox',{name:'CCTV',exact:true}).count(),0);
  const policies=rules.getByRole('region',{name:'House rules & cancellation policies',exact:true});
  for(const [name,answer] of [['QA cancellation','Contact the property for cancellation terms.'],['QA guest policy','Guests must sign in.']]){
    await policies.getByRole('button',{name:'Add another'}).click();
    await policies.getByRole('textbox',{name:'Statement',exact:true}).last().fill(name);
    await policies.getByRole('textbox',{name:'Solution',exact:true}).last().fill(answer);
  }
  await page.locator('#accom-section-payments > .accom-stack-toggle').click();
  const paymentPolicies=page.getByRole('region',{name:'Payments & fees',exact:true}).filter({has:page.getByRole('button',{name:'Add another'})});
  await paymentPolicies.getByRole('button',{name:'Add another'}).click();
  await paymentPolicies.getByRole('textbox',{name:'Statement',exact:true}).last().fill('QA instalments');
  await paymentPolicies.getByRole('textbox',{name:'Solution',exact:true}).last().fill('Pay in three instalments.');
  assert.equal(await page.getByRole('button',{name:'SEO settings',exact:true}).count(),0,'No SEO shortcut in header');
  assert.equal(await page.locator('.accom-editor-seo-section').count(),0);
  assert.equal(await page.locator('.accom-editor-workspace input[placeholder*="slug"]').count(),0,'URL slug removed from the editor');


  assert.equal(await page.getByRole('button',{name:'Section settings',exact:true}).count(),0);
  await page.locator('#accom-section-top > .accom-stack-toggle').click();
  assert.equal(await page.locator('.accom-stack-section').count(),10);

  await page.setViewportSize({width:390,height:844});
  await openTools();
  await page.waitForFunction(()=>document.querySelector('.accom-editor-device-toggle button:last-child')?.getAttribute('aria-pressed')==='true',{timeout:10000});

  await page.locator('.accom-editor-preview').scrollIntoViewIfNeeded();
  await page.screenshot({path:'qa/evidence/editor-mobile.png'});
  const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth);
  assert(overflow<=3,'Mobile layout has '+overflow+'px horizontal overflow');
  await closeTools();
  await page.setViewportSize({width:1440,height:900});
  await page.locator('.accom-editor-head-actions .primary').click();
  await editor.waitFor({state:'hidden',timeout:20000});
  const saved=page.getByText('Visual QA Updated Residence').first();
  await saved.waitFor({timeout:15000});
  await page.screenshot({path:'qa/evidence/category-pages-desktop.png'});
  // A brand-new demo draft must open with real, editable examples from
  // the approved master — not empty city, address, highlights or photos.
  await page.getByRole('tab',{name:'Add Property'}).click();
  await openDemoFixture('Demo_11');
  await editor.waitFor({state:'visible',timeout:20000});
  assert.equal(await page.locator('.accom-template-sample-note').count(),0);
  assert.equal(await page.getByRole('combobox',{name:'City',exact:true}).inputValue(),
    'Kingston upon Thames','The inspected original city must fill the demo field');
  assert.equal(await page.getByRole('textbox',{name:'Address',exact:true}).inputValue(),
    '15 Wood Street','The inspected original address must fill the demo field');
  assert.equal(await page.getByRole('textbox',{name:'Postcode',exact:true}).inputValue(),'KT1 1TY');
  assert.equal(await page.locator('.accom-stack-section').count(),10);
  await openTools();
  await page.waitForFunction(()=>{
    const frame=document.querySelector('iframe[title="Live property page visual preview"]');
    const doc=frame?.contentDocument;
    return doc?.querySelector('.property-address')?.textContent?.includes('15 Wood Street') &&
      doc?.querySelector('#overview .about-editorial-lede')?.textContent?.includes('Explore iQ Kingston');
  },null,{timeout:25000});
  assert.equal(await page.frameLocator('iframe[title="Live property page visual preview"]').locator('#weGalGrid .we-tile').count(),5,
    'Preview must render the supplied, unverified gallery photos in the original layout');
  await page.screenshot({path:'qa/evidence/demo-identity-prefilled.png'});
  await closeTools();
  await page.getByRole('button',{name:/Photo gallery/}).click();
  assert.equal(await page.locator('.ae-gallery-photo').count(),5,
    'Five exact template photos must be ready to edit');
  await page.screenshot({path:'qa/evidence/demo-gallery-prefilled.png'});
  await page.getByRole('button',{name:/About property/}).click();
  assert((await page.getByRole('textbox',{name:'Property description'}).inputValue()).length>40,
    'Overview must be prefilled with original page text');
  await page.screenshot({path:'qa/evidence/demo-overview-prefilled.png'});
  await page.locator('.accom-editor-head-actions .primary').click();
  await editor.waitFor({state:'hidden',timeout:20000});
  // Creating a draft with illustrative values must never publish it.
  const removable=page.locator('.category-page-row').filter({hasText:'/demo-11/'});
  await removable.waitFor({timeout:15000});
  await removable.locator('summary[aria-label="Actions"]').click();
  assert.deepEqual((await removable.locator('.category-row-action-dropdown button').allTextContents()).map(s=>s.trim()),['Edit property','Push to listing','Delete property'],'Property action menu must include publishing');
  page.once('dialog',dialog=>dialog.accept());
  await removable.getByRole('button',{name:'Delete property',exact:true}).click();
  await removable.waitFor({state:'detached',timeout:15000});
  await page.reload({waitUntil:'domcontentloaded'});
  await page.locator('.category-table-header').waitFor({state:'visible'});
  assert.equal(await page.locator('.category-page-row').filter({hasText:'/demo-11/'}).count(),0,'Deleted draft must stay gone after reload');

  await page.getByRole('tab',{name:'Add Property'}).click();
  await page.getByRole('textbox',{name:'Property name'}).fill('Clean QA Residence');
  assert.equal(await page.getByRole('combobox',{name:'Template',exact:true}).count(),0,'Single approved property template is automatic');
  assert.equal(await page.getByRole('radio',{name:/New property/}).count(),0,'Clean draft is automatic');
  await page.getByRole('button',{name:'Add Property'}).click();
  await editor.waitFor({state:'visible',timeout:20000});
  assert.equal(await page.getByRole('textbox',{name:'Property name',exact:true}).inputValue(),'Clean QA Residence');
  assert.equal(await page.getByRole('combobox',{name:'City',exact:true}).inputValue(),'');
  await openTools();
  await page.waitForFunction(()=>document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument?.querySelector('h1')?.textContent==='Clean QA Residence',null,{timeout:20000});
  assert.equal(await page.frameLocator('iframe[title="Live property page visual preview"]').locator('#weGalGrid img').count(),0);
  await closeTools();
  await page.getByRole('textbox',{name:'Property name',exact:true}).fill('Clean QA Residence Updated');
  await page.getByRole('textbox',{name:'Built in',exact:true}).fill('222222222222222222');
  await page.getByRole('textbox',{name:'Highest floor',exact:true}).fill('9999');
  await page.getByRole('textbox',{name:'Total rooms',exact:true}).fill('9999');
  await page.locator('#accom-section-amenities > .accom-stack-toggle').click();
  await page.getByRole('textbox',{name:'Heating value',exact:true}).fill('10000000000');
  assert.equal(await page.getByRole('textbox',{name:'Heating value',exact:true}).inputValue(),'100');
  await page.locator('#accom-section-rooms > .accom-stack-toggle').click();
  // Simulate a server-side field rejection once, to verify it opens the affected section.
  const rejectSave=async route=>{if(route.request().method()==='PATCH'){await route.fulfill({status:422,contentType:'application/json',body:JSON.stringify({detail:[{loc:['body','content_overrides','bill_heating'],msg:'Enter an amount from 0 to 999'}]})})}else await route.continue()};
  await page.route(/\/api\/admin\/properties\/\d+$/,rejectSave);
  await page.getByRole('button',{name:'Add room type',exact:true}).click();
  await page.locator('#accom-section-panel-amenities [role=alert]').waitFor({state:'visible'});
  assert((await page.locator('#accom-section-panel-amenities [role=alert]').innerText()).includes('Heating'));
  await page.unroute(/\/api\/admin\/properties\/\d+$/,rejectSave);
  await page.getByRole('textbox',{name:'Heating value',exact:true}).fill('50');
  await page.locator('#accom-section-rooms > .accom-stack-toggle').click();
  await page.getByRole('button',{name:'Add room type',exact:true}).click();
  const roomEditor=page.getByRole('dialog',{name:'Room editor'});
  await roomEditor.waitFor({state:'visible',timeout:20000});
  assert.equal(await page.locator('.accom-editor-inline-error').count(),0,'Invalid attempted highlight entries must not block room creation');
  await roomEditor.getByRole('textbox',{name:'Room name',exact:true}).fill('QA En Suite');
  const openRoomSection=async title=>{const button=roomEditor.getByRole('button',{name:title,exact:true});if(await button.getAttribute('aria-expanded')!=='true')await button.click()};
  await openRoomSection('Living & dining area');
  const types=roomEditor.getByRole('combobox',{name:'Room type',exact:true});
  assert.equal(await types.locator('option').count(),4);
  assert.equal(await roomEditor.getByRole('group',{name:'Room type',exact:true}).count(),0);
  for(const value of ['Shared','Studio','En suite']){
    await types.selectOption(value);
    assert.equal(await types.inputValue(),value);
  }
  assert.equal(await roomEditor.getByRole('combobox',{name:'Bathroom access',exact:true}).inputValue(),'Private');
  await roomEditor.getByRole('combobox',{name:'Living area access',exact:true}).selectOption('Shared');
  assert.equal(await roomEditor.getByRole('combobox',{name:'Kitchen access',exact:true}).inputValue(),'Shared');
  await types.selectOption('Studio');
  assert.equal(await roomEditor.getByRole('textbox',{name:'Residents sharing kitchen',exact:true}).count(),0);
  assert.equal(await roomEditor.getByRole('textbox',{name:'Residents sharing bathroom',exact:true}).count(),0);
  assert.equal(await roomEditor.getByRole('combobox',{name:'Kitchen access',exact:true}).inputValue(),'Private');
  await types.selectOption('Shared');
  assert.equal(await roomEditor.getByRole('combobox',{name:'In-room washbasin',exact:true}).count(),1);
  assert.equal(await roomEditor.getByRole('combobox',{name:'Bathroom access',exact:true}).inputValue(),'Shared');
  await roomEditor.getByRole('combobox',{name:'Occupancy',exact:true}).selectOption('Shared room');
  await types.selectOption('Apartment');
  assert.equal(await roomEditor.getByRole('switch',{name:'Include Living & other facilities Separate living room',exact:true}).count(),1);
  assert.equal(await roomEditor.getByRole('textbox',{name:'Bedrooms',exact:true}).count(),1);
  await roomEditor.getByRole('combobox',{name:'Booking type',exact:true}).selectOption('Entire flat');
  await openRoomSection('Bedrooms');
  const bedroomEntries=roomEditor.getByRole('region',{name:'Bedroom entries',exact:true});
  await bedroomEntries.getByRole('button',{name:'Add another'}).click();
  await bedroomEntries.getByRole('textbox',{name:'Bedroom name',exact:true}).fill('Bedroom A');
  await bedroomEntries.getByRole('combobox',{name:'Bed type',exact:true}).selectOption('Double bed');
  await roomEditor.getByRole('combobox',{name:'Booking type',exact:true}).selectOption('Individual bedroom');
  assert.equal(await bedroomEntries.count(),0);
  await types.selectOption('En suite');
  await roomEditor.getByRole('textbox',{name:'Residents sharing flat',exact:true}).fill('5');
  await openRoomSection('Bedroom & storage');
  await openRoomSection('Study & productivity');
  await roomEditor.getByRole('switch',{name:'Include Study & productivity Study desk',exact:true}).click();
  await roomEditor.getByRole('switch',{name:'Include Bedroom Wardrobe',exact:true}).click();
  await roomEditor.getByRole('switch',{name:'Include Living & other facilities Sofa',exact:true}).click();
  for(const label of ['Room layout','Room grade','Bathroom arrangement','Bathroom cleaning','Kitchen details','Room description']) assert.equal(await roomEditor.getByLabel(label,{exact:true}).count(),0,label+' should no longer be editable');
  await openRoomSection('Room gallery');
  await openRoomSection('Tenancy options');
  const addTenancy=roomEditor.getByRole('button',{name:'Add tenancy',exact:true});
  assert.equal(await addTenancy.count(),1);
  assert.equal(await roomEditor.getByText('No tenancy options yet.',{exact:false}).count(),0);
  assert.equal(await roomEditor.getByText('Each room can have multiple contract lengths.',{exact:false}).count(),0);
  assert.equal(await roomEditor.locator('.tenancy-editor').evaluate(el=>getComputedStyle(el).borderTopWidth),'0px');
  await addTenancy.click();
  await addTenancy.click();
  assert.equal(await roomEditor.locator('.tenancy-edit-card').count(),2);
  // Explicit and inherited tenancy rates must not rewrite the independently entered room rate.
  const roomRent=roomEditor.getByRole('textbox',{name:'Room rent (GBP)',exact:true});
  const firstPlan=roomEditor.locator('.tenancy-edit-card').nth(0);
  const secondPlan=roomEditor.locator('.tenancy-edit-card').nth(1);
  await roomRent.fill('200');
  await secondPlan.getByRole('checkbox',{name:'Use room price'}).uncheck();
  await secondPlan.getByRole('spinbutton',{name:/Weekly rate/}).fill('250');
  await secondPlan.getByRole('combobox',{name:'Academic year',exact:true}).selectOption({index:1});
  assert.equal(await roomRent.inputValue(),'200','Editing a tenancy must preserve the base room rate');
  assert.equal(await firstPlan.getByRole('spinbutton',{name:/Weekly rate/}).inputValue(),'200','Inherited rate must remain unchanged');
  assert.equal(await secondPlan.getByRole('spinbutton',{name:/Weekly rate/}).inputValue(),'250','Explicit rate must remain unchanged');
  assert.equal(await roomEditor.getByLabel('Rate source URL').count(),0);
  assert.equal(await roomEditor.getByRole('switch',{name:'Highlight room'}).count(),0);
  const roomCategory=roomEditor.getByRole('region',{name:'Room category',exact:true});
  await roomCategory.getByLabel('Move-in date',{exact:true}).fill('2027-09-01');
  await roomCategory.getByLabel('Move-out date',{exact:true}).fill('2028-08-23');
  await roomCategory.getByLabel('Tenancy weeks',{exact:true}).fill('51');
  assert.equal(await firstPlan.getByLabel('Length (weeks)',{exact:true}).inputValue(),'51');
  assert.equal(await firstPlan.getByLabel('Move-in date',{exact:true}).inputValue(),'2027-09-01');
  await roomEditor.getByRole('switch',{name:'Include Study & productivity Wi-Fi access',exact:true}).click();
  await firstPlan.getByLabel('Move-out date',{exact:true}).fill('2028-08-23');
  assert.equal(await firstPlan.getByLabel('Move-in date',{exact:true}).inputValue(),'2027-09-01');
  assert.equal(await firstPlan.getByLabel('Move-out date',{exact:true}).inputValue(),'2028-08-23');
  await roomEditor.getByRole('button',{name:'Save room',exact:true}).click();
  await roomEditor.waitFor({state:'hidden',timeout:20000});
  await editor.waitFor({state:'visible',timeout:20000});
  assert.equal(await page.locator('#accom-section-rooms > .accom-stack-toggle').getAttribute('aria-expanded'),'true','Room editor stays open after saving a room');
  const savedRoomRow=page.locator('#accom-section-rooms .accom-room-editor-row').filter({hasText:'QA En Suite'});
  await savedRoomRow.waitFor({state:'visible',timeout:15000});
  assert.equal(await savedRoomRow.count(),1,'Saved room must appear exactly once');
  assert((await savedRoomRow.innerText()).includes('En suite'),'Saved room keeps selected category');
  await savedRoomRow.getByRole('button',{name:'Edit room',exact:true}).click();
  await roomEditor.waitFor({state:'visible'});
  await openRoomSection('Study & productivity');
  assert.equal(await roomEditor.getByRole('switch',{name:'Include Study & productivity Study desk',exact:true}).getAttribute('aria-checked'),'true');
  await openRoomSection('Room gallery');
  assert.equal(await roomEditor.getByRole('textbox',{name:'Room rent (GBP)',exact:true}).inputValue(),'200');
  assert.equal(await roomCategory.getByLabel('Move-in date',{exact:true}).inputValue(),'2027-09-01');
  assert.equal(await roomCategory.getByLabel('Move-out date',{exact:true}).inputValue(),'2028-08-23');
  assert.equal(await roomCategory.getByLabel('Tenancy weeks',{exact:true}).inputValue(),'51');
  assert.equal(await roomEditor.getByRole('switch',{name:'Include Study & productivity Wi-Fi access',exact:true}).getAttribute('aria-checked'),'true');
  for(const name of ['Bathroom','Kitchen & dining','Comfort & connectivity','Accessibility']) assert.equal(await roomEditor.getByRole('button',{name,exact:true}).count(),0);
  await openRoomSection('Tenancy options');
  assert.equal(await roomEditor.locator('.tenancy-edit-card').first().getByLabel('Move-in date',{exact:true}).inputValue(),'2027-09-01');
  assert.equal(await roomEditor.locator('.tenancy-edit-card').first().getByLabel('Move-out date',{exact:true}).inputValue(),'2028-08-23');
  await roomEditor.getByRole('button',{name:'Close room editor',exact:true}).click();
  await roomEditor.waitFor({state:'hidden'});
  await page.getByRole('button',{name:'Archive Listing',exact:true}).count().catch(()=>0);
  await page.getByRole('button',{name:'Back to properties',exact:true}).click();
  await editor.waitFor({state:'hidden',timeout:20000});
  await page.getByRole('tab',{name:'Add Property'}).click();
  await page.getByRole('button',{name:'Bulk create',exact:true}).click();
  await page.getByRole('button',{name:'Excel workbook',exact:true}).click();
  const workbookDownload=page.waitForEvent('download');
  await page.getByRole('button',{name:'Excel template',exact:true}).click();
  const templateWorkbook=await workbookDownload;
  assert.equal(templateWorkbook.suggestedFilename(),'accom-onboarding.xlsx');
  const templateWorkbookPath=await templateWorkbook.path();
  assert(templateWorkbookPath);
  // The downloaded template ships one fictional, pre-validated worked example
  // row (see ARCHITECTURE.md §7.1) — re-uploading it unmodified must validate
  // cleanly as exactly one property, not show an error.
  await page.getByLabel('Upload workbook').setInputFiles({name:'accom-onboarding.xlsx',mimeType:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',buffer:await (await import('node:fs/promises')).readFile(templateWorkbookPath)});
  await page.getByRole('button',{name:'Validate workbook',exact:true}).click();
  await page.getByText('1 valid properties',{exact:true}).waitFor({timeout:20000});
  assert(!(await page.getByRole('button',{name:'Create 1 drafts',exact:true}).isDisabled()));
  await page.getByRole('button',{name:'Update inventory',exact:true}).click();
  const inventoryWorkspace=page.getByRole('region',{name:'Offline inventory updates'});
  await inventoryWorkspace.getByRole('heading',{name:'Update existing inventory'}).waitFor();
  assert(await inventoryWorkspace.getByRole('button',{name:'Apply updates',exact:true}).isDisabled());
  assert(await inventoryWorkspace.getByRole('button',{name:'Validate updates',exact:true}).isDisabled());
  await inventoryWorkspace.getByRole('button',{name:'Update history',exact:true}).click();
  await inventoryWorkspace.getByRole('columnheader',{name:'Provider',exact:true}).waitFor();
  await page.screenshot({path:'qa/evidence/inventory-update-workspace.png'});
  await page.getByRole('button',{name:'Simple CSV',exact:true}).click();
  await page.getByRole('textbox',{name:'CSV data'}).fill('name,city\\nBulk QA North,Birmingham\\nBulk QA South,London'.replaceAll('\\n','\n'));
  await page.getByRole('button',{name:'Validate CSV'}).click();
  await page.getByText('2 valid listings',{exact:true}).waitFor({state:'visible'});
  await page.getByRole('button',{name:'Create 2 drafts'}).click();
  await page.locator('.admin-message[role="status"]').filter({hasText:'2 independent listing drafts created.'}).waitFor({state:'visible'});
  await page.getByRole('combobox',{name:'Filter by city'}).selectOption('Birmingham');
  assert(await page.getByText('Bulk QA North',{exact:true}).isVisible());
  assert.equal(await page.getByText('Bulk QA South',{exact:true}).count(),0);
  await page.getByRole('combobox',{name:'Filter by city'}).selectOption('');
  await page.getByRole('button',{name:'Archive Listing',exact:true}).click();
  await page.getByRole('tab',{name:'Edit Template'}).click();
  await page.locator('.category-upload-drop input[type=file]').setInputFiles({
    name:'Listing.tsx',mimeType:'text/plain',
    buffer:Buffer.from('export default function Listing(){return <main><h1>Student living in Kingston</h1><button>Request a viewing</button><img src="/room.webp" /></main>}')
  });
  await page.getByRole('button',{name:/Inspect project/}).click();
  const inspection=page.locator('.category-project-results');
  await inspection.waitFor({state:'visible',timeout:15000});
  assert(await inspection.getByText('Student living in Kingston').count()>0,'Source heading must be detected');
  assert(await inspection.getByText('Build/export required for visual editing.').isVisible(),'Dynamic component cannot be represented as pixel-perfect HTML without build');
  await page.screenshot({path:'qa/evidence/category-source-inspection.png'});
  const nav=page.getByRole('navigation',{name:'Admin navigation'});
  assert.equal(await nav.getByRole('button').allTextContents().then(xs=>xs.map(x=>x.trim()).join('|')),'Property|Archive Listing|Legal');
  await nav.getByRole('button',{name:'Legal',exact:true}).click();
  const legal=page.getByRole('region',{name:'Legal module',exact:true});
  await legal.getByRole('button',{name:'Edit policy',exact:true}).first().waitFor({state:'visible',timeout:20000});
  assert.equal(await legal.locator('.ae-legal-row').count(),7);
  await legal.locator('.ae-legal-row').filter({hasText:'Terms of Use'}).getByRole('button',{name:'Edit policy',exact:true}).click();
  const firstSection=legal.getByLabel('Section 1 content',{exact:true});
  const originalPolicy=await firstSection.inputValue();
  await firstSection.fill(originalPolicy+'\n\nBrowser QA amendment.');
  const sectionToggle=legal.getByRole('button',{name:/Acceptance of the Terms of Use/});
  assert.equal(await sectionToggle.getAttribute('aria-expanded'),'true');
  await sectionToggle.click();
  assert.equal(await sectionToggle.getAttribute('aria-expanded'),'false');
  assert.equal(await firstSection.count(),0);
  await sectionToggle.click();
  assert((await firstSection.inputValue()).includes('Browser QA amendment.'));
  await legal.getByRole('button',{name:'FAQs',exact:true}).click();
  await legal.getByRole('button',{name:'Add FAQ',exact:true}).click();
  await legal.getByLabel('FAQ 1 question',{exact:true}).fill('Where can I review this policy?');
  await legal.getByLabel('FAQ 1 answer',{exact:true}).fill('Read the published policy.');

  await legal.getByRole('button',{name:'Preview draft',exact:true}).click();
  assert(await legal.getByText(/Browser QA amendment/).isVisible());
  await legal.getByRole('button',{name:'Save draft',exact:true}).click();
  await legal.getByRole('status').filter({hasText:'Policy draft saved.'}).waitFor({state:'visible',timeout:15000});
  await legal.getByRole('button',{name:'All policies',exact:true}).click();
  await legal.locator('.ae-legal-row').filter({hasText:'Terms of Use'}).getByRole('button',{name:'Edit policy',exact:true}).click();
  assert((await legal.getByLabel('Section 1 content',{exact:true}).inputValue()).includes('Browser QA amendment.'));
  await legal.getByRole('button',{name:'FAQs',exact:true}).click();
  assert.equal(await legal.getByLabel('FAQ 1 question',{exact:true}).inputValue(),'Where can I review this policy?');
  assert.equal(await legal.getByLabel('FAQ 1 answer',{exact:true}).inputValue(),'Read the published policy.');

  await legal.getByRole('button',{name:'All policies',exact:true}).click();
  await page.getByRole('button',{name:'Change password',exact:true}).click();
  await page.getByRole('dialog',{name:'Change password'}).waitFor({state:'visible'});
  await page.getByRole('button',{name:'Close change password'}).click();
  await nav.getByRole('button',{name:'Property',exact:true}).click();
  await page.getByRole('tab',{name:'Add Property'}).waitFor({state:'visible'});
  await page.getByRole('tab',{name:'Edit Template'}).waitFor({state:'visible'});
  const catalogue=await browser.newPage();
  await catalogue.goto(base+'/listings',{waitUntil:'domcontentloaded'});
  assert(await catalogue.locator('#archiveHeading').isVisible(),'Database-backed public archive should use the actual archive shell');
  assert.equal(await catalogue.locator('#cards .property').count(),0,'Unpublished or demonstration QA properties must not appear publicly');
  await catalogue.locator('#query').fill('Nonexistent residence');
  await catalogue.locator('#reset').click();
  assert.equal(await catalogue.locator('#query').inputValue(),'');
  await catalogue.close();
  assert.deepEqual(errors,[],'Unexpected uncaught page exceptions');
  console.log('PASS: exact workbook controls, modal previews, saved draft, mobile and project inspection');
} finally {
  await browser.close();
}

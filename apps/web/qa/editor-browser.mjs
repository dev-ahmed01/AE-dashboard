import { chromium } from 'playwright';
import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';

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
  assert(await guest.getByRole('heading',{name:'Sign in',exact:true}).isVisible(),'Admin must go straight to login');
  await guest.close();
  await page.goto(base+'/login',{waitUntil:'domcontentloaded'});
  await page.getByLabel('Email or username').fill(process.env.ADMIN_USERNAME || 'admin');
  await page.locator('.auth-form input[type=password]').fill(process.env.ADMIN_PASSWORD || 'browser-test-password-2026');
  await page.locator('.auth-form button.primary').click();
  await page.waitForURL('**/admin',{timeout:30000});

  await page.getByRole('tab',{name:'All Pages'}).click();
  assert(await page.getByRole('tab',{name:'Add Page'}).isVisible());
  assert(await page.getByRole('tab',{name:'Edit Template'}).isVisible());
  assert.equal(await page.locator('.category-table-header').count(),1,'Minimal directory table must exist');
  assert.equal(await page.getByText('iQ Kingston',{exact:true}).count(),0,'Old seeded demo should not appear in page directory');
  await page.getByRole('tab',{name:'Add Page'}).click();
  assert(await page.getByText('Select a template',{exact:true}).isVisible(),'No template selected initially');
  await page.getByRole('combobox',{name:'Template',exact:true}).selectOption('-1');
  const addPreview=page.frameLocator('iframe[title="Approved Listing Page 2 preview"]');
  for(const id of ['overview','amenities','rooms','rules','payments','faqs','location']) await addPreview.locator('#'+id).waitFor({state:'attached',timeout:20000});
  await page.screenshot({path:'qa/evidence/listing-add-page.png'});
  await page.getByRole('tab',{name:'Edit Template'}).click();
  await page.getByRole('button',{name:'Save changes',exact:true}).waitFor({state:'visible'});
  await page.getByRole('switch',{name:'Default static Amenities'}).waitFor({state:'visible'});
  await page.getByRole('button',{name:'Preview',exact:true}).click();
  const fullSource=page.frameLocator('iframe[title="Latest Skill Salazar design reference"]');
  await fullSource.locator('#rooms').waitFor({state:'attached',timeout:20000});
  assert.equal(await fullSource.locator('script').count(),0,'Reference preview must be read-only');
  await page.getByRole('dialog',{name:'Latest design reference'}).getByRole('button',{name:/Close/}).click();
  await page.getByRole('tab',{name:'Add Page'}).click();
  const name = page.getByRole('textbox',{name:'Page name'});
  await name.waitFor();
  const width = await name.evaluate(el=>el.getBoundingClientRect().width);
  assert(width>=350,'Add Page name input is too narrow: '+width);
  await name.fill('Visual QA Residence');
  await page.getByRole('combobox',{name:'Template',exact:true}).selectOption('-1');
  await page.getByRole('radio',{name:/Example listing/}).check();
  await page.getByRole('button',{name:'Add Page'}).click();
  const editor = page.locator('.accom-page-editor');
  await editor.waitFor({state:'visible',timeout:20000});
  const appSidebar=await page.locator('.accom-editor-site-sidebar').boundingBox();
  const stacked=await page.locator('.accom-stacked-sections').boundingBox();
  const preview = await page.locator('.accom-editor-preview').boundingBox();
  assert(appSidebar&&stacked&&preview, 'Global brand sidebar, stacked forms and preview must render');
  assert(appSidebar.width>=195&&stacked.x>=appSidebar.x+appSidebar.width,'Keep the original global brand sidebar');
  assert.equal(await page.locator('.accom-editor-sidebar').count(),0,'Remove the extra Edit sections sidebar entirely');
  assert(stacked.x+stacked.width <= preview.x+3,'Stacked forms must not overlap preview');
  assert.equal(await page.locator('.accom-stack-section').count(),14,'All fourteen property sections must be visible');
  assert.equal(await page.locator('.ae-editor-category').count(),7,'Property editor must use seven logical categories');
  assert.equal(await page.locator('.ae-repeater-index').count(),0,'No separate repeater overview');
  assert.equal(await page.getByText('Section content',{exact:true}).count(),0);
  const previousSectionId=await page.locator('.accom-stack-section.expanded').getAttribute('id');
  await page.locator('#accom-section-reviews > button').click();
  const reviewPanel=page.locator('#accom-section-panel-reviews');
  assert(await reviewPanel.isVisible(),'Review heading remains editable');
  for(const label of ['Review source URL','Review score (0–5)','Review count','Only enter reviews authorised for publication.','Section content','Headings & copy']) {
    assert.equal(await reviewPanel.getByText(label,{exact:true}).count(),0,'Remove '+label+' from review editor');
  }
  assert.equal(await reviewPanel.locator('.accom-field-frame').count(),0,'No redundant copy group wrappers');
  // Restore the section that was open before this independent regression check.
  await page.locator('#'+previousSectionId+' > button').click();
  assert.equal(await page.locator('#'+previousSectionId+' > button').getAttribute('aria-expanded'),'true');
  assert.equal(await page.locator('.accom-editor-list-intro').count(),0,'Linked data is the first editor card');
  assert(await page.locator('.accom-stacked-sections > .ae-linked-data').isVisible());
  assert.equal(await page.locator('.accom-editor-right-panel').count(),1,'Preview, SEO, and Static must share the right-hand panel');
  assert.equal(await page.locator('.accom-editor-seo-section').count(),0,'No duplicated full-width SEO area');
  assert(preview.width>=300,'Preview is too narrow for desktop');
  assert(preview.height>=440,'Preview must be tall enough to inspect page details');
  assert(await page.locator('.accom-editor-topbar').isVisible(),'Breadcrumb top bar should match Workspace dashboard');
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
  assert.equal(await page.getByRole('textbox',{name:'Address',exact:true}).inputValue(),'15 Wood Street');
  assert.equal(await page.getByRole('textbox',{name:'City',exact:true}).inputValue(),'Kingston upon Thames');
  await page.screenshot({path:'qa/evidence/exact-master-draft-preview-loaded.png'});
  await page.locator('.accom-editor-head-actions').getByRole('button',{name:'Preview',exact:true}).click();
  const fullFrame=page.locator('iframe[title="Database-connected Listing Page 2"]');
  await fullFrame.waitFor({state:'visible',timeout:20000});
  const frameSize=await fullFrame.boundingBox();
  assert(frameSize&&frameSize.height>700,'Full page preview must occupy the viewport');
  assert.equal(await page.frameLocator('iframe[title="Database-connected Listing Page 2"]').locator('.ae-v2-preview').count(),0);
  await page.getByRole('dialog',{name:'Listing Page 2 database preview'}).getByRole('button',{name:'Close',exact:true}).click();
  await fullFrame.waitFor({state:'detached'});
  const draftFrame = page.frameLocator('iframe[title="Live property page visual preview"]');
  await draftFrame.locator('#weGalGrid .we-tile').first().click();
  await draftFrame.locator('#aeV2Gallery').waitFor({state:'visible',timeout:10000});
  await draftFrame.locator('#aeV2Gallery [aria-label="Close gallery"]').click();
  await draftFrame.locator('#aeV2Gallery').waitFor({state:'hidden',timeout:10000});
  await page.getByRole('button',{name:/Linked data/}).click();
  const linked=page.locator('.ae-linked-inline');
  assert.equal(await linked.getByRole('textbox',{name:'Property name',exact:true}).inputValue(),'iQ Kingston');
  assert.equal(await linked.locator('.ae-linked-inline-group').count(),4);
  await linked.getByRole('spinbutton',{name:'Saver En Suite price',exact:true}).fill('299');
  await page.waitForFunction(()=>document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument?.querySelector('#railPrice')?.textContent.includes('£299'),null,{timeout:20000});
  assert.equal(await linked.getByRole('textbox',{name:'Starting price (automatic)'}).inputValue(),'£299/wk');
  await linked.getByRole('spinbutton',{name:'Saver En Suite price',exact:true}).fill('315');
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
  if(!(await page.getByRole('textbox',{name:'Property name',exact:true}).isVisible()))await page.locator('#accom-section-top > .accom-stack-toggle').click();



  const offerEditor=page.locator('#accom-section-offers');
  const offerToggle=offerEditor.locator('.accom-stack-toggle');
  if(await offerToggle.getAttribute('aria-expanded')!=='true')await offerToggle.click();
  const offerRepeater=offerEditor.getByRole('region',{name:'Offers and promotions'});
  const offerGroupToggle=offerRepeater.locator('.repeater-toggle');
  if(await offerGroupToggle.getAttribute('aria-expanded')!=='true')await offerGroupToggle.click();
  if(await offerRepeater.locator('.ae-icon-select').count()===0){await offerRepeater.getByRole('button',{name:'Add another'}).click();await offerRepeater.getByRole('textbox',{name:'Offer title'}).last().fill('QA offer');await offerRepeater.getByRole('textbox',{name:'Details'}).last().fill('QA offer description');}
  assert.equal(await offerEditor.getByText('Valid until',{exact:true}).count(),0);
  await offerEditor.locator('.ae-icon-select').first().click();
  await offerEditor.getByRole('button',{name:'Icon gift',exact:true}).click();
  await page.waitForFunction(()=>document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument?.querySelector('#offers .ae-ticket-icon svg path')?.getAttribute('d')?.includes('M3 8h18v4H3z'),null,{timeout:20000});
  if(await page.locator('#accom-section-top > .accom-stack-toggle').getAttribute('aria-expanded')!=='true')await page.locator('#accom-section-top > .accom-stack-toggle').click();
  await page.locator('.accom-editor-preview-controls').getByRole('button',{name:'Original',exact:true}).click();
  const sourceFrame=page.frameLocator('iframe[title="Complete original Accom source page"]');
  await sourceFrame.locator('#payments').waitFor({state:'attached',timeout:20000});
  await page.locator('.accom-editor-preview-controls').getByRole('button',{name:'Draft',exact:true}).click();
  await page.getByRole('textbox',{name:'Property name'}).fill('Visual QA Updated Residence');
  await page.getByRole('textbox',{name:'City',exact:true}).fill('Birmingham');
  await page.getByRole('textbox',{name:'Address',exact:true}).fill('10 Example Road');
  await page.getByRole('button',{name:/About property/}).click();
  assert.equal(await page.getByText('Popup content sections',{exact:false}).count(),0);
  assert(await page.getByRole('textbox',{name:'Popup content',exact:true}).isVisible());
  await page.getByRole('textbox',{name:'Overview / property description'}).fill(
    'A demonstration accommodation listing for testing the Category editing experience.'
  );
  await page.waitForFunction(()=>{
    const iframe=document.querySelector('iframe[title="Live property page visual preview"]');
    return iframe?.contentDocument?.querySelector('.property-heading h1')?.textContent==='Visual QA Updated Residence';
  },null,{timeout:20000});

  await page.getByRole('button',{name:/Photo gallery/}).click();
  assert.deepEqual(await page.locator('.accom-stack-expanded').getByRole('combobox',{name:'Photo category'}).first().locator('option').allTextContents(),['All photos','En suites','Studios','Shared spaces','Exterior']);
  await page.locator('.accom-stack-expanded').getByRole('button',{name:'Add another'}).click();
  await page.getByPlaceholder('https://example.com/photo.webp or upload below').last().fill('/accom-template/assets/ensuite.webp');
  await page.getByPlaceholder('Describe the actual image').last().fill('Illustrative accommodation interior');
  await page.locator('.accom-stack-expanded .image-layout-switch').getByRole('button',{name:'Large'}).last().click();
  await page.waitForFunction(()=>{
    const frame=document.querySelector('iframe[title="Live property page visual preview"]');
    return frame?.contentDocument?.querySelector('#weGalGrid img')?.getAttribute('src')==='/api/template-assets/listing2/1';
  },null,{timeout:20000});
  await page.screenshot({path:'qa/evidence/editor-desktop.png'});
  // Verify actual custom canvas authoring, persistence-ready geometry, history and visibility.
  await page.getByRole('button',{name:'Visual editor',exact:true}).click();
  await page.getByRole('button',{name:/About property/}).click();
  const custom=page.locator('.ae-custom-panel');
  await custom.getByRole('button',{name:'Text',exact:true}).click();
  await custom.getByRole('textbox',{name:'Text',exact:true}).fill('Custom canvas QA heading');
  await custom.getByRole('spinbutton',{name:'x (%)',exact:true}).fill('20');
  await page.waitForFunction(()=>{
    const f=document.querySelector('iframe[title="Live property page visual preview"]');
    const el=f?.contentDocument?.querySelector('[data-custom-section="overview"] .ae-custom-layer');
    return el?.textContent==='Custom canvas QA heading' && el.style.left==='20%';
  },null,{timeout:20000});
  await custom.getByRole('button',{name:'Hide layer',exact:true}).click();
  await page.waitForFunction(()=>!document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument?.querySelector('[data-custom-section="overview"]'),null,{timeout:20000});
  await page.getByRole('button',{name:'Undo edit',exact:true}).click();
  await page.waitForFunction(()=>!!document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument?.querySelector('[data-custom-section="overview"]'),null,{timeout:20000});
  await page.screenshot({path:'qa/evidence/custom-canvas.png'});
  await page.getByRole('button',{name:'Visual editor',exact:true}).click();
  // Collapse the overview again so the original QA sequence can open it.
  await page.getByRole('button',{name:/About property/}).click();


  await page.getByRole('button',{name:/About property/}).click();
  await page.getByRole('region',{name:'Property highlights',exact:true}).getByRole('button',{name:'Add another'}).click();
  await page.getByRole('textbox',{name:'Highlight title',exact:true}).last().fill('Premium student support');
  await page.waitForFunction(()=>{
    const frame=document.querySelector('iframe[title="Live property page visual preview"]');
    return frame?.contentDocument?.body?.textContent?.includes('Premium student support');
  },null,{timeout:20000});

  assert.equal(await page.locator('.accom-stack-section').count(),14,
    'Editor navigation must reflect all fourteen editable property areas');
  // The new About design intentionally has no section heading. Its copy
  // was verified through the description and highlights above. Test a real
  // mapped heading in the current Amenities section instead.
  await page.locator('#accom-section-amenities > .accom-stack-toggle').click();
  await page.locator('#accom-section-amenities .accom-copy-field').first().waitFor({state:'visible',timeout:15000});
  const actualCopy = await page.locator('#accom-section-amenities .accom-copy-field input,#accom-section-amenities .accom-copy-field textarea').first().inputValue();
  assert(actualCopy.trim().length>1,'Mapped page fields must be prefilled from the rendered design');
  const amenitiesHeading = page.locator('#accom-section-amenities .accom-copy-panel').getByRole('textbox',{name:'Section heading'}).first();
  await amenitiesHeading.fill('Designed around your student life');
  await page.waitForFunction(()=>{
    const frame=document.querySelector('iframe[title="Live property page visual preview"]');
    return frame?.contentDocument?.querySelector('#amenitiesHeading')?.textContent?.includes('Designed around your student life');
  },null,{timeout:20000});
  await page.screenshot({path:'qa/evidence/prefilled-page-copy-edit.png'});
  await page.getByRole('button',{name:'SEO settings',exact:true}).click();
  assert(await page.getByRole('tab',{name:'SEO'}).getAttribute('aria-selected')==='true','SEO tab opens on right');
  const seoPanel=page.locator('.accom-right-seo');
  await seoPanel.getByRole('textbox',{name:/SEO title/}).fill('Campus ready student accommodation');
  await seoPanel.getByRole('textbox',{name:/Meta description/}).fill('Find genuine accommodation details and clear pricing.');
  await seoPanel.getByRole('textbox',{name:/Canonical URL/}).fill('https://example.org/student-living/test');
  await seoPanel.getByRole('checkbox',{name:'No Index'}).check();
  assert(await seoPanel.getByRole('checkbox',{name:'Index',exact:true}).isChecked()===false,'Index and No Index are exclusive');
  await seoPanel.getByRole('checkbox',{name:'Index',exact:true}).check();
  await seoPanel.getByRole('checkbox',{name:'Nofollow'}).check();
  await seoPanel.getByRole('checkbox',{name:'No Archive'}).check();
  await seoPanel.getByRole('checkbox',{name:'No Image Index'}).check();
  await seoPanel.getByRole('checkbox',{name:'No Snippet'}).check();
  assert.equal(await page.locator('.accom-editor-right-panel').count(),1,'SEO stays on right');
  assert.equal(await page.locator('.accom-editor-workspace input[placeholder*="slug"]').count(),0,'URL slug removed from the editor');
  await page.screenshot({path:'qa/evidence/seo-right-panel.png'});

  await page.getByRole('tab',{name:'Static'}).click();
  const staticPanel=page.locator('.accom-right-static');
  assert.equal(await staticPanel.locator('.accom-static-row').count(),14,'Static tab shows all page sections');
  await staticPanel.getByRole('checkbox',{name:'Static Payments & fees'}).check();
  const staticRow=staticPanel.locator('.accom-static-row:has(input[aria-label="Static Payments & fees"])');
  const staticRowLayout=await staticRow.evaluate(el=>{
    const label=el.querySelector('span:first-child').getBoundingClientRect();
    const track=el.querySelector('.accom-static-switch').getBoundingClientRect();
    return {labelRight:label.right,trackLeft:track.left,labelTop:label.top,trackTop:track.top,trackBottom:track.bottom,labelBottom:label.bottom};
  });
  assert(staticRowLayout.trackLeft>=staticRowLayout.labelRight-4,
    'Static switches should align to the right of row text: '+JSON.stringify(staticRowLayout));
  await page.locator('#accom-section-payments > .accom-stack-toggle').click();
  assert((await page.locator('#accom-section-payments fieldset').getAttribute('disabled'))!==null,'Static sections must apply the native disabled fieldset attribute');
  assert(await page.locator('#accom-section-payments fieldset button').first().isDisabled(),'Locked section action buttons must be disabled');
  await page.screenshot({path:'qa/evidence/static-right-panel.png'});
  await page.getByRole('tab',{name:'Preview'}).click();
  assert(await page.locator('iframe[title="Live property page visual preview"]').count()===1,'Preview remains accessible after SEO and Static');
  await page.getByRole('button',{name:/Property identity/}).click();
  assert.equal(await page.locator('.accom-stack-section').count(),14);

  await page.setViewportSize({width:390,height:844});
  await page.waitForFunction(()=>document.querySelector('.accom-editor-device-toggle button:last-child')?.getAttribute('aria-pressed')==='true',{timeout:10000});
  await page.getByRole('button',{name:/Photo gallery/}).click();
  await page.locator('.accom-editor-preview').scrollIntoViewIfNeeded();
  await page.screenshot({path:'qa/evidence/editor-mobile.png'});
  const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-window.innerWidth);
  assert(overflow<=3,'Mobile layout has '+overflow+'px horizontal overflow');
  await page.setViewportSize({width:1440,height:900});
  await page.locator('.accom-editor-head-actions .primary').click();
  await editor.waitFor({state:'hidden',timeout:20000});
  const saved=page.getByText('Visual QA Updated Residence').first();
  await saved.waitFor({timeout:15000});
  await page.screenshot({path:'qa/evidence/category-pages-desktop.png'});
  // A brand-new demo draft must open with real, editable examples from
  // the approved master — not empty city, address, highlights or photos.
  await page.getByRole('tab',{name:'Add Page'}).click();
  await page.getByRole('textbox',{name:'Page name'}).fill('Demo_11');
  await page.getByRole('combobox',{name:'Template',exact:true}).selectOption('-1');
  await page.getByRole('radio',{name:/Example listing/}).check();
  await page.getByRole('button',{name:'Add Page'}).click();
  await editor.waitFor({state:'visible',timeout:20000});
  assert.equal(await page.locator('.accom-template-sample-note').count(),0);
  assert.equal(await page.getByRole('textbox',{name:'City',exact:true}).inputValue(),
    'Kingston upon Thames','The inspected original city must fill the demo field');
  assert.equal(await page.getByRole('textbox',{name:'Address',exact:true}).inputValue(),
    '15 Wood Street','The inspected original address must fill the demo field');
  assert.equal(await page.getByRole('textbox',{name:'Postcode',exact:true}).inputValue(),'KT1 1TY');
  assert.equal(await page.locator('.accom-stack-section').count(),14);
  await page.waitForFunction(()=>{
    const frame=document.querySelector('iframe[title="Live property page visual preview"]');
    const doc=frame?.contentDocument;
    return doc?.querySelector('.property-address')?.textContent?.includes('15 Wood Street') &&
      doc?.querySelector('#overview .about-editorial-lede')?.textContent?.includes('Explore iQ Kingston');
  },null,{timeout:25000});
  assert.equal(await page.frameLocator('iframe[title="Live property page visual preview"]').locator('#weGalGrid .we-tile').count(),5,
    'Preview must render the supplied, unverified gallery photos in the original layout');
  await page.screenshot({path:'qa/evidence/demo-identity-prefilled.png'});
  await page.getByRole('button',{name:/Photo gallery/}).click();
  assert.equal(await page.locator('.accom-stack-expanded .repeater-group .repeater-item').count(),5,
    'Five exact template photos must be ready to edit');
  await page.screenshot({path:'qa/evidence/demo-gallery-prefilled.png'});
  await page.getByRole('button',{name:/About property/}).click();
  assert((await page.getByRole('textbox',{name:'Overview / property description'}).inputValue()).length>40,
    'Overview must be prefilled with original page text');
  await page.screenshot({path:'qa/evidence/demo-overview-prefilled.png'});
  await page.locator('.accom-editor-head-actions .primary').click();
  await editor.waitFor({state:'hidden',timeout:20000});
  // Creating a draft with illustrative values must never publish it.
  const removable=page.locator('.category-page-row').filter({hasText:'/demo-11/'});
  await removable.waitFor({timeout:15000});
  await removable.locator('summary[aria-label="Actions"]').click();
  assert.deepEqual((await removable.locator('.category-row-action-dropdown button').allTextContents()).map(s=>s.trim()),['Edit page','Delete page'],'Row action menu must contain only edit and delete');
  page.once('dialog',dialog=>dialog.accept());
  await removable.getByRole('button',{name:'Delete page',exact:true}).click();
  await removable.waitFor({state:'detached',timeout:15000});
  await page.reload({waitUntil:'domcontentloaded'});
  await page.locator('.category-table-header').waitFor({state:'visible'});
  assert.equal(await page.locator('.category-page-row').filter({hasText:'/demo-11/'}).count(),0,'Deleted draft must stay gone after reload');

  await page.getByRole('tab',{name:'Add Page'}).click();
  await page.getByRole('textbox',{name:'Page name'}).fill('Clean QA Residence');
  await page.getByRole('combobox',{name:'Template',exact:true}).selectOption('-1');
  assert(await page.getByRole('radio',{name:/New property/}).isChecked());
  await page.getByRole('button',{name:'Add Page'}).click();
  await editor.waitFor({state:'visible',timeout:20000});
  assert.equal(await page.getByRole('textbox',{name:'Property name',exact:true}).inputValue(),'Clean QA Residence');
  assert.equal(await page.getByRole('textbox',{name:'City',exact:true}).inputValue(),'');
  await page.waitForFunction(()=>document.querySelector('iframe[title="Live property page visual preview"]')?.contentDocument?.querySelector('h1')?.textContent==='Clean QA Residence',null,{timeout:20000});
  assert.equal(await page.frameLocator('iframe[title="Live property page visual preview"]').locator('#weGalGrid img').count(),0);
  await page.getByRole('textbox',{name:'Property name',exact:true}).fill('Clean QA Residence Updated');
  await page.locator('#accom-section-rooms > .accom-stack-toggle').click();
  await page.getByRole('button',{name:'Add room type',exact:true}).click();
  const roomEditor=page.getByRole('dialog',{name:'Room editor'});
  await roomEditor.waitFor({state:'visible',timeout:20000});
  await roomEditor.getByRole('textbox',{name:'Room name',exact:true}).fill('QA En Suite');
  await roomEditor.getByRole('button',{name:'Add tenancy',exact:true}).click();
  assert.equal(await roomEditor.locator('.tenancy-edit-card').count(),1);
  await roomEditor.getByRole('textbox',{name:'Move in',exact:true}).fill('2027-09-01');
  await roomEditor.getByRole('textbox',{name:'Move out',exact:true}).fill('2028-08-23');
  assert((await roomEditor.locator('.ae-tenancy-linked').innerText()).includes('51 weeks'));
  await roomEditor.getByRole('button',{name:'Remove tenancy 1'}).click();
  await roomEditor.getByRole('button',{name:'Save room',exact:true}).click();
  await editor.waitFor({state:'visible',timeout:20000});
  assert.equal(await page.getByRole('textbox',{name:'Property name',exact:true}).inputValue(),'Clean QA Residence Updated');
  assert.equal(await page.getByRole('textbox',{name:'City',exact:true}).inputValue(),'');
  await page.locator('#accom-section-rooms > .accom-stack-toggle').click();
  await page.locator('#accom-section-rooms').getByText('QA En Suite',{exact:true}).first().waitFor({state:'visible',timeout:15000});
  await page.getByRole('button',{name:'Archive Listing',exact:true}).count().catch(()=>0);
  await page.locator('.accom-editor-site-sidebar').getByText('All Pages',{exact:true}).click();
  await editor.waitFor({state:'hidden',timeout:20000});
  await page.getByRole('tab',{name:'Add Page'}).click();
  await page.getByRole('button',{name:'Bulk create',exact:true}).click();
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
  assert.equal(await nav.getByRole('button').allTextContents().then(xs=>xs.map(x=>x.trim()).join('|')),'Home|Listing|Archive Listing');
  await page.getByRole('button',{name:'Change password',exact:true}).click();
  await page.getByRole('dialog',{name:'Change password'}).waitFor({state:'visible'});
  await page.getByRole('button',{name:'Close change password'}).click();
  await nav.getByRole('button',{name:'Home',exact:true}).click();
  await page.getByRole('tab',{name:'Add Page'}).waitFor({state:'visible'});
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
  console.log('PASS: stacked sections with right Preview/SEO/Static tabs, robots options, lock fields, saved draft, mobile and project inspection');
} finally {
  await browser.close();
}

// Exercise the exact Skill Salazar login bridge copied from the public repository.
// The configuration uses the isolated QA dashboard, never the public production host.
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile,mkdir} from 'node:fs/promises';

const base='http://127.0.0.1:5173';
const fixture=new URL('./skill-salazar-fixture/',import.meta.url);
const server=createServer(async(req,res)=>{
  try{
    const path=new URL(req.url,'http://127.0.0.1').pathname;
    if(path==='/dashboard-config.js'){
      res.writeHead(200,{'Content-Type':'application/javascript'});
      return res.end('window.AE_DASHBOARD_ORIGIN = '+JSON.stringify(base)+';');
    }
    if(path==='/login.html'||path==='/dashboard-link.js'){
      res.writeHead(200,{'Content-Type':path.endsWith('.js')?'application/javascript':'text/html; charset=utf-8'});
      return res.end(await readFile(new URL(path.slice(1),fixture)));
    }
    res.writeHead(404);res.end();
  }catch{res.writeHead(500);res.end()}
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const site='http://127.0.0.1:'+server.address().port;
const browser=await chromium.launch({headless:true});
const page=await browser.newPage({viewport:{width:1440,height:900}});
const errors=[];page.on('pageerror',e=>errors.push(e.message));
const username=process.env.ADMIN_USERNAME||'admin';
const password=process.env.ADMIN_PASSWORD;
assert(password,'QA must receive its isolated admin password through environment');
try{
  await mkdir('qa/evidence',{recursive:true});
  await page.goto(site+'/login.html',{waitUntil:'domcontentloaded'});
  const login=page.locator('.auth-dashboard-link');
  await login.waitFor({state:'visible'});
  assert.equal(await login.getAttribute('href'),base+'/login');
  assert.equal(await page.locator('.site-nav-login').getAttribute('href'),base+'/login');
  assert.equal(await page.locator('input[type=password]').count(),0,'Public site must never collect credentials');
  await page.locator('.site-nav-login').click();
  await page.waitForURL(base+'/login');
  await page.getByLabel('Email or phone number').fill(username);
  await page.locator('.auth-form input[type=password]').fill('deliberately-wrong-qa-password');
  await page.locator('.auth-form button.primary').click();
  await page.getByRole('alert').filter({hasText:'Incorrect credentials'}).waitFor();
  assert.equal(new URL(page.url()).pathname,'/login');
  await page.locator('.auth-form input[type=password]').fill(password);
  await page.locator('.auth-form button.primary').click();
  await page.waitForURL(base+'/admin',{timeout:20000});
  await page.getByRole('navigation',{name:'Admin navigation'}).waitFor();
  assert.equal(await page.getByRole('navigation',{name:'Admin navigation'}).getByRole('button').allTextContents().then(xs=>xs.map(x=>x.trim()).join('|')),'Property|Archive Listing|Legal');
  await page.reload({waitUntil:'domcontentloaded'});
  await page.getByRole('navigation',{name:'Admin navigation'}).waitFor();
  await page.screenshot({path:'qa/evidence/login-admin-session.png'});
  await page.getByRole('button',{name:'Sign out',exact:true}).click();
  await page.waitForURL(base+'/login');
  await page.goto(base+'/admin',{waitUntil:'domcontentloaded'});
  await page.waitForURL(base+'/login');
  assert.equal(await page.evaluate(()=>sessionStorage.getItem('accom_token')),null);
  const studentEmail='browser-student-'+Date.now()+'@example.com';
  const studentPassword='Qa8!test';
  await page.getByRole('button',{name:'Sign up',exact:true}).click();
  await page.waitForURL(base+'/register');
  await page.getByLabel('Full name',{exact:true}).fill('Browser Student');
  await page.getByLabel('Email address',{exact:true}).fill(studentEmail);
  assert.equal(await page.getByText('At least 8 characters',{exact:true}).count(),0);
  await page.locator('input[autocomplete="new-password"]').fill('short');
  await page.getByText('At least 8 characters',{exact:true}).waitFor();
  await page.locator('input[autocomplete="new-password"]').fill(studentPassword);
  assert.equal(await page.getByText('At least 8 characters',{exact:true}).count(),0);
  await page.screenshot({path:'qa/evidence/student-signup-clean.png'});
  await page.getByRole('button',{name:'Create account',exact:true}).click();
  await page.waitForURL(base+'/student',{timeout:20000});
  const account=await page.evaluate(async()=>{const r=await fetch('/api/me',{headers:{Authorization:'Bearer '+sessionStorage.getItem('accom_token')}});return r.json()});
  assert.equal(account.role,'student');
  assert.equal(account.email,studentEmail);
  assert.equal(account.email_verified,false);
  await page.reload({waitUntil:'domcontentloaded'});
  await page.waitForURL(base+'/student');
  await page.evaluate(()=>sessionStorage.removeItem('accom_token'));
  await page.goto(base+'/login',{waitUntil:'domcontentloaded'});
  await page.getByLabel('Email or phone number').fill(studentEmail);
  await page.locator('.auth-form input[type=password]').fill(studentPassword);
  await page.locator('.auth-form button.primary').click();
  await page.waitForURL(base+'/student',{timeout:20000});
  const nav=page.getByRole('navigation',{name:'Student dashboard'});
  await nav.waitFor();
  const sections=[['Announcement','announcement'],['Profile','profile'],['Booked','booked'],['Internships','internships'],['Sell tenancy','sell-tenancy'],['Earnings','earnings'],['Bank details','bank-details'],['Setting','setting'],['Help','help']];
  for(const viewport of [{width:1440,height:900},{width:390,height:844}]){
    await page.setViewportSize(viewport);
    for(const [label,slug] of sections){
      if(viewport.width<761)await page.getByRole('button',{name:'Open navigation'}).click();
      await nav.getByRole('button',{name:label,exact:true}).click();
      await page.waitForURL('**/student#'+slug);
      await page.getByRole('heading',{name:label,level:1,exact:true}).waitFor();
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true,slug+' horizontal overflow');
      assert.equal(await page.locator('.sd-topline,.sd-sidebar .sd-user').count(),0);
      assert.ok(['none','normal'].includes(await page.locator('.sd-page-head h1').evaluate(el=>getComputedStyle(el,'::after').content)),slug+' has no decorative heading dot');
      if(slug==='announcement'){
        await page.getByRole('img',{name:'Amaan Mirza'}).waitFor();
        assert.equal(await page.getByRole('heading',{name:'Founder’s note',exact:true}).count(),0);
        assert.equal(await page.getByRole('img',{name:'Amaan Mirza'}).evaluate(async el=>{await el.decode();return el.naturalWidth>0}),true);
        const item=page.getByRole('button',{name:'Are you 1/1000?'});
        await item.click();assert.equal(await item.getAttribute('aria-expanded'),'true');
        await item.click();
        assert.equal(await page.locator('.sd-announcement-questions .sd-accordion').count(),3);
        assert.equal(await page.locator('.sd-welcome-letter').count(),1);
        assert.equal(await page.locator('.sd-letter-feature').count(),0);
        if(viewport.width===1440){const boxes=await page.locator('.sd-announcement-questions .sd-accordion').evaluateAll(els=>els.map(el=>({x:el.getBoundingClientRect().x,y:el.getBoundingClientRect().y})));assert.ok(boxes[0].y<boxes[1].y&&boxes[1].y<boxes[2].y&&Math.abs(boxes[0].x-boxes[2].x)<2,'Opportunity questions stack vertically');}
        assert.ok(await page.locator('.sd-announcement-questions').evaluate(el=>parseFloat(getComputedStyle(el).rowGap)>=8),'Separately spaced announcement questions');
        assert.equal(await page.locator('.sd-editorial-quote,.sd-welcome-quote').count(),0);
        assert.equal(await page.getByRole('img',{name:'Amaan Mirza'}).evaluate(el=>getComputedStyle(el).borderRadius),'50%');
        if(viewport.width===1440){
          await page.setViewportSize({width:1280,height:660});
          await page.locator('.sd-announcement-questions').evaluate(el=>Promise.all(el.getAnimations({subtree:true}).map(a=>a.finished.catch(()=>{}))));
          assert.ok(await page.evaluate(()=>document.documentElement.scrollHeight<=window.innerHeight+1),'Announcement fits laptop viewport with all questions collapsed');
          await item.click();
          await page.locator('.sd-announcement-questions').evaluate(el=>Promise.all(el.getAnimations({subtree:true}).map(a=>a.finished.catch(()=>{}))));
          assert.ok(await page.evaluate(()=>document.documentElement.scrollHeight<=window.innerHeight+1),'Announcement fits laptop viewport with a question expanded');
          await item.click();
          await page.setViewportSize(viewport);
        }
      }
      if(slug==='profile'){
        await page.getByLabel('University',{exact:true}).waitFor();
        assert.equal(await page.getByText('More details',{exact:true}).count(),0);
        assert.equal(await page.locator('.sd-profile-summary').count(),0);
      }
      if(slug==='internships'){
        await page.getByRole('button',{name:'View details'}).first().waitFor();
        assert.equal(await page.locator('#sd-new-internships .sd-job-card').count(),3);
        assert.equal(await page.locator('.sd-job-card .sd-job-type,.sd-job-card .sd-programme-symbol').count(),0);
        assert.equal(await page.locator('.sd-job-card .sd-job-logo').count(),3);
        if(viewport.width===1440){const r=await page.locator('.sd-job-card').first().boundingBox();assert.ok(r.height<r.width,'Compact desktop job card');}
        await page.getByRole('button',{name:'View details'}).first().click();
        const details=page.getByRole('dialog',{name:'Student Ambassador'});
        await details.waitFor();
        await details.getByText('Up to £500/month',{exact:true}).waitFor();
        if(viewport.width===1440){await details.getByRole('button',{name:'Register interest'}).click();await details.getByRole('button',{name:'Interest registered'}).waitFor();}
        await page.keyboard.press('Escape');await details.waitFor({state:'hidden'});
        assert.equal(await page.locator('.sd-job-state').count(),0);
        await page.mouse.move(0,0);
        for(const name of ['View details','More internships']){const btn=page.getByRole('button',{name,exact:true}).first();await page.waitForFunction(el=>getComputedStyle(el).backgroundColor==='rgb(237, 32, 36)',await btn.elementHandle());assert.equal(await btn.locator('svg.lucide-arrow-right').count(),1);}
        for(const title of ['Active internships','Completed internships'])await page.getByRole('heading',{name:title,exact:true}).waitFor();
      }
      if(slug==='earnings'){
        for(const title of ['Signup Cashback','Booking Cashback','Group Discount','Rebooking Cashback','Internship Stipend'])await page.getByRole('heading',{name:title,exact:true}).waitFor();
        assert.equal(await page.locator('.sd-earnings-tile-grid .sd-earning-category').count(),5);
        assert.equal(await page.locator('.sd-payout-link').count(),0);
        await page.locator('.sd-wallet-top').waitFor();
        assert.equal(await page.locator('.sd-finance-statuses,.sd-finance-status').count(),0);
        for(const label of ['Under review','Approved','Paid'])assert.equal(await page.getByText(label,{exact:true}).count(),0);
        if(viewport.width===1440){const a=await page.locator('.sd-wallet-wide').boundingBox(),b=await page.locator('.sd-earnings-tile-grid').boundingBox();assert.ok(a.width>a.height*3,'Wide shallow balance card');assert.ok(b.y>=a.y+a.height+15,'Earnings tiles stacked below balance');assert.ok(Math.abs(a.width-b.width)<2,'Shared content width');}
        await page.getByRole('heading',{name:'Earnings breakdown'}).waitFor();
        assert.equal(await page.locator('.sd-earnings-brand,.sd-earnings-hero').count(),0);
      }
      if(slug==='bank-details')assert(await page.getByRole('button',{name:'Save bank details'}).isDisabled());
      if(slug==='help'){
        assert.equal(await page.locator('.sd-help-search').count(),0);

        assert.equal(await page.getByRole('heading',{name:'Frequently asked',exact:true}).count(),0);
        await page.getByRole('searchbox',{name:'Search help'}).fill('cashback');
        await page.locator('.sd-accordion-trigger').filter({hasText:'How do I check my cashback?'}).click();
        assert.equal(await page.locator('.sd-accordion-trigger').filter({hasText:'How do I check my cashback?'}).getAttribute('aria-expanded'),'true');
        await page.getByRole('button',{name:'Clear search'}).click();
      }
      await page.screenshot({path:'qa/evidence/student-'+slug+'-'+viewport.width+'.png',fullPage:true,animations:'disabled'});
    }
  }
  assert.deepEqual(errors,[]);
  console.log('PASS: public login link → real admin authentication → session reload → sign out → protected route');
}finally{
  await browser.close();
  await new Promise(resolve=>server.close(resolve));
}

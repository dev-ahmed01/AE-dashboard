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
  const studentPassword='qa-student-password-2026';
  await page.getByRole('button',{name:'Sign up',exact:true}).click();
  await page.waitForURL(base+'/register');
  await page.getByLabel('Full name',{exact:true}).fill('Browser Student');
  await page.getByLabel('Email address',{exact:true}).fill(studentEmail);
  await page.locator('input[autocomplete="new-password"]').fill(studentPassword);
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
  assert.deepEqual(errors,[]);
  console.log('PASS: public login link → real admin authentication → session reload → sign out → protected route');
}finally{
  await browser.close();
  await new Promise(resolve=>server.close(resolve));
}

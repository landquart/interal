import assert from 'node:assert/strict';
import { createReadStream } from 'node:fs';
import { stat } from 'node:fs/promises';
import { createServer } from 'node:http';
import { extname, resolve, sep } from 'node:path';
import { chromium } from 'playwright';

const root = resolve(import.meta.dirname, '../..');
const types = {'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'text/javascript; charset=utf-8','.mjs':'text/javascript; charset=utf-8','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.webp':'image/webp','.woff2':'font/woff2'};
const server = createServer(async (req,res) => {
  try {
    let path = decodeURIComponent(new URL(req.url,'http://127.0.0.1').pathname).replace(/^\/+/, '');
    if (!path || path.endsWith('/')) path += 'index.html';
    const file = resolve(root,path);
    if (!file.startsWith(root+sep) || req.method !== 'GET' || /(?:^|\/)api\//.test(path)) return res.writeHead(403).end();
    const st = await stat(file);
    if (!st.isFile() || st.size > 2_000_000) return res.writeHead(404).end();
    res.writeHead(200, {'Content-Type':types[extname(file)] || 'application/octet-stream','Cache-Control':'no-store'});
    createReadStream(file).pipe(res);
  } catch { res.writeHead(404).end(); }
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
const origin = 'http://127.0.0.1:'+server.address().port;
const forms = {
  associativvordes:['#calculateBtn','#rootInput'],
  affixes:['#checkButton','#formInput'],
  altervordes:['#checkBtn','#candidateInput'],
  grammaticebrevivordes:['#checkBtn','#wordInput'],
  indoeuropanvordes:['#calcBtn','#interalWord'],
  internationalismes:['#checkBtn','#wordInput'],
  vordesofcommunites:['#checkBtn','#wordInput']
};
const paths = ['', 'instrumentes', ...Object.keys(forms), 'registre', 'logotypenomine'];
const results = [], failures = [];
let browser;
async function context(lang,theme,reducedMotion='reduce') {
  const c = await browser.newContext({viewport:{width:1440,height:900},reducedMotion,acceptDownloads:true});
  await c.addInitScript(({lang,theme})=>{
    localStorage.setItem('interal.lang',lang);
    localStorage.setItem('interal.theme',theme);
  },{lang,theme});
  // No real API calls, including any external translation/AI and card creation.
  await c.route('**/*',async route=>{
    const u=new URL(route.request().url());
    if (u.origin!==origin || route.request().method()!=='GET' || /\/api\//.test(u.pathname) || (/\.(?:json|jsonl)(?:$)/i.test(u.pathname) && /frequency%20lists|search-index|family-index/i.test(u.pathname))) return route.abort();
    await route.continue();
  });
  return c;
}
async function check(label,fn) {
  try { await fn(); results.push(label); }
  catch(e) { failures.push(label+': '+e.message); }
}
async function goto(page, path) {
  await page.goto(origin+'/'+(path?path+'/':''), {waitUntil:'domcontentloaded'});
  await page.locator('.top-menu-btn').waitFor({state:'visible', timeout:10000});
}
try {
  try { browser=await chromium.launch({headless:true,channel:'chrome'}); }
  catch { browser=await chromium.launch({headless:true}); }
  for(const lang of ['ru','en']) for(const theme of ['light','dark']) {
    const c=await context(lang,theme);
    for(const path of paths) {
      const page=await c.newPage();
      const unexpectedDialogs=[];
      page.on('dialog', async d=>{unexpectedDialogs.push(d.message());await d.dismiss();});
      try {
        await check(`${lang}/${theme}/${path||'home'} page+theme+language`,async()=>{
          await goto(page,path);
          await page.waitForFunction(({lang,theme})=>document.documentElement.lang===lang&&document.body.classList.contains('dark-theme')===(theme==='dark'),{lang,theme});
          assert.ok(await page.locator('h1').first().isVisible());
          assert.equal(await page.evaluate(()=>matchMedia('(prefers-reduced-motion: reduce)').matches),true);
          if(theme==='light') {
            await page.waitForFunction(()=>getComputedStyle(document.documentElement).getPropertyValue('--glass-bg-top').trim()!=='');
            const palette=await page.evaluate(()=>{
              const canvas=document.createElement('canvas'), ctx=canvas.getContext('2d',{willReadFrequently:true});
              const rgba=value=>{ctx.clearRect(0,0,1,1);ctx.fillStyle=value;ctx.fillRect(0,0,1,1);return Array.from(ctx.getImageData(0,0,1,1).data);};
              const shell=document.querySelector('.interal-page-shell')||document.body;
              const tokens=['--surface','--surface-elevated','--surface-soft','--surface-hover','--form-field-bg'];
              const root=Object.fromEntries(tokens.map(token=>[token,rgba(getComputedStyle(shell).getPropertyValue(token).trim())]));
              const nav=getComputedStyle(document.querySelector('.top-nav-window'));
              return {background:rgba(getComputedStyle(document.body).backgroundColor),root,glass:['--glass-bg-top','--glass-bg-bottom'].map(token=>rgba(nav.getPropertyValue(token).trim()))};
            });
            assert.ok(palette.background.slice(0,3).every(v=>v>=245) && Math.max(...palette.background.slice(0,3))-Math.min(...palette.background.slice(0,3))<=4, 'Page background must be near-white and neutral');
            for(const [name,color] of Object.entries(palette.root)) assert.ok(color.slice(0,3).every(v=>v>=225)&&Math.max(...color.slice(0,3))-Math.min(...color.slice(0,3))<=4,name+' must be neutral and light');
            for(const color of palette.glass) assert.ok(color.slice(0,3).every(v=>v>=235)&&Math.max(...color.slice(0,3))-Math.min(...color.slice(0,3))<=4,'Glass shell must be neutral and light');
          }
        });
        for(const width of [320,390,768,1440]) await check(`${lang}/${theme}/${path||'home'} width ${width}`,async()=>{
          await page.setViewportSize({width,height:width<768?844:900});
          const dims=await page.evaluate(()=>({viewport:innerWidth,scroll:document.documentElement.scrollWidth}));
          assert.ok(dims.scroll<=dims.viewport+2,`horizontal page overflow ${dims.scroll}>${dims.viewport}`);
          if (forms[path]) {
            const field=page.locator(forms[path][1]);
            assert.ok(await field.isVisible());
            const box=await field.boundingBox();
            assert.ok(box && box.x>=-1 && box.x+box.width<=width+2,'primary field outside viewport');
          }
        });
        if (forms[path]) await check(`${lang}/${theme}/${path} empty input`,async()=>{
          const [,field]=forms[path];
          await page.locator(field).press('Enter');
          await page.waitForFunction(id=>document.querySelector(id)?.getAttribute('aria-invalid')==='true',field,{timeout:10000});
          assert.equal(unexpectedDialogs.length,0);
          const f=page.locator(field);
          assert.ok((await f.getAttribute('aria-describedby'))?.includes(field.slice(1)+'-stage4-error'));
          await f.fill('test');
          assert.equal(await f.getAttribute('aria-invalid'),null);
          assert.equal(await page.locator('#jsonCardModal').getAttribute('aria-hidden'),'true');
        });
        if (path==='') await check(`${lang}/${theme} keyboard menu`,async()=>{
          const btn=page.locator('.top-menu-btn');
          await btn.focus(); await page.keyboard.press('Enter');
          await page.waitForFunction(()=>document.querySelector('.top-menu-btn').getAttribute('aria-expanded')==='true');
          await page.keyboard.press('Escape');
          await page.waitForFunction(()=>document.querySelector('.top-menu-btn').getAttribute('aria-expanded')==='false');
          assert.equal(await btn.evaluate(e=>document.activeElement===e),true);
        });
        if(path==='') await check(`${lang}/${theme} restored homepage heading`,async()=>{
          assert.equal(await page.locator('.home-language-example').count(),0);
          assert.equal(await page.locator('.hero-brand-line').innerText(),'Interal');
          assert.equal(await page.locator('.hero-main-lines span').first().innerText(),lang==='ru'?'Индоевропейский':'Indo-European');
          assert.ok(await page.locator('.hero-accent-lines').isVisible());
          assert.equal(await page.locator('.hero-actions a').count(),2);
        });
        if(path==='instrumentes') await check(`${lang}/${theme} active menu and progress contrast`,async()=>{
          await page.mouse.move(0,0);
          const desktop=page.locator('.top-desktop-link[data-nav="instruments"]');
          assert.equal(await desktop.getAttribute('aria-current'),'page');
          const assertNeutralGlass = async (item, mainSelector) => {
            assert.equal(await item.locator(mainSelector).evaluate(e=>getComputedStyle(e).textDecorationLine),'none');
            const css = await item.evaluate(e=>{
              const s=getComputedStyle(e);
              return {background:s.backgroundColor,image:s.backgroundImage,blur:s.backdropFilter};
            });
            assert.equal(css.image,'none','navigation glass must not use a gradient');
            const rgba=css.background.match(/^rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)$/);
            assert.ok(rgba && +rgba[1]===+rgba[2] && +rgba[2]===+rgba[3] && +rgba[4]>0 && +rgba[4]<1, 'navigation glass must have a neutral translucent background: '+css.background);
            assert.match(css.blur,/blur\([1-9][\d.]*px\)/,'navigation glass must blur the background');
          };
          await assertNeutralGlass(desktop,'.top-desktop-link-main');
          if (theme==='light') {
            const color=await page.evaluate(()=>getComputedStyle(document.body).backgroundColor);
            const rgb=color.match(/^rgb\((\d+),\s*(\d+),\s*(\d+)\)$/);
            assert.ok(rgb && [1,2,3].every(i=>+rgb[i]>=245) && Math.max(...rgb.slice(1).map(Number))-Math.min(...rgb.slice(1).map(Number))<=4, 'light page uses a near-white neutral background: '+color);
          }
          await page.setViewportSize({width:390,height:844});
          await page.locator('.top-menu-btn').click();
          await page.waitForFunction(()=>document.querySelector('.top-menu-btn').getAttribute('aria-expanded')==='true');
          const mobile=page.locator('.menu-nav-link[data-nav="instruments"]');
          assert.equal(await mobile.getAttribute('aria-current'),'page');
          await assertNeutralGlass(mobile,'.menu-nav-main');
          await page.keyboard.press('Escape');
          const contrast=await page.locator('.instrumentes-lexeme-goal-percent').evaluate(e=>{
            const ctx=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
            function rgba(value){ctx.clearRect(0,0,1,1);ctx.fillStyle=value;ctx.fillRect(0,0,1,1);return Array.from(ctx.getImageData(0,0,1,1).data).map(x=>x/255);}
            function over(f,b){return [0,1,2].map(i=>f[i]*f[3]+b[i]*(1-f[3])).concat(1);}
            function lum(v){return [0,1,2].reduce((t,i)=>t+[.2126,.7152,.0722][i]*(v[i]<=.04045?v[i]/12.92:((v[i]+.055)/1.055)**2.4),0);}
            let bg=[1,1,1,1];const ancestors=[];for(let n=e;n;n=n.parentElement)ancestors.unshift(n);
            for(const n of ancestors)bg=over(rgba(getComputedStyle(n).backgroundColor),bg);
            const fg=over(rgba(getComputedStyle(e).color),bg), a=lum(fg),b=lum(bg);
            return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
          });
          assert.ok(contrast>=4.5,`progress text contrast ${contrast.toFixed(2)}:1`);
          assert.ok(await page.locator('.instrumentes-lexeme-goal').evaluate(e=>{const s=getComputedStyle(e);return s.borderTopWidth==='0px'||s.borderTopColor==='rgba(0, 0, 0, 0)';}),'goal block must have no visible outline');
        });
        if(path==='instrumentes') await check(`${lang}/${theme} catalogue`,async()=>{
          assert.equal(await page.locator('.instrument-card').count(),7);
          assert.ok(await page.evaluate(()=>document.querySelector('[data-instrumentes-carousel]').compareDocumentPosition(document.querySelector('[data-lexeme-goal]')) & Node.DOCUMENT_POSITION_FOLLOWING));
        });
        if(path==='registre') await check(`${lang}/${theme} registry filtering`,async()=>{
          const filter=page.locator('#registry-filter-toggle');
          await filter.click();
          assert.equal(await filter.getAttribute('aria-expanded'),'true');
          const search = page.locator('#registry-search');
          await search.fill('zzzz-test-not-in-registry');
          await page.locator('#registry-message button').click();
          assert.equal(await search.inputValue(),'');
          assert.ok(await search.evaluate(el=>el===document.activeElement));
          await search.fill('zzzz-test-not-in-registry');
          await page.locator('#registry-reset').click();
          assert.equal(await search.inputValue(),'');
          assert.equal(unexpectedDialogs.length,0);
        });
        if (['grammaticebrevivordes', 'vordesofcommunites'].includes(path)) {
          await check(`${lang}/${theme}/${path} failed analysis and retry`, async () => {
            let fail = true;
            await page.route('**/api/qwen-analyze', async route => {
              if (fail) return route.fulfill({ status: 503, json: { error: 'server fixture' } });
              const body = route.request().postDataJSON();
              const analysis = path === 'grammaticebrevivordes'
                ? { criteria: Object.fromEntries(body.payload.criteria.map(({ id }) => [id, { passed: false }])) }
                : { answers: [{ answer: 'yes' }, { answer: 'yes' }, { answer: 'yes' }] };
              return route.fulfill({ json: { analysis } });
            });
            await page.locator('#wordInput').fill('fixture');
            if (path === 'grammaticebrevivordes') await page.locator('#meaningInput').fill('test');
            else {
              await page.locator('#domainInput').fill('phonetics');
              await page.locator('#checkBtn').click();
              await page.locator('#incompleteMode').check();
            }
            await page.locator('#checkBtn').click();
            await page.locator('#tool-status[data-state="failed"]').waitFor();
            assert.ok(await page.locator('#resultSection').isHidden());
            assert.notEqual(await page.locator('#interal-copy-page-state').getAttribute('hidden'), null);
            fail = false;
            await page.locator('#checkBtn').click();
            await page.locator('#tool-status[data-state="complete"]').waitFor();
            assert.ok(await page.locator('#resultSection').isVisible());
            assert.equal(await page.locator('#interal-copy-page-state').getAttribute('hidden'), null);
          });
        }
        if (path === 'registre') await check(`${lang}/${theme} registry JSON keyboard focus`, async () => {
          await page.locator('.card-details > summary').first().click();
          const opener = page.locator('.registry-card .registry-btn--primary').first();
          await opener.press('Enter');
          await page.waitForFunction(() => document.activeElement.id === 'json-view');
          for (const key of ['Tab', 'Tab', 'Tab', 'Tab', 'Shift+Tab']) {
            await page.keyboard.press(key);
            assert.ok(await page.evaluate(() => document.activeElement.closest('.registry-modal-card')));
          }
          await page.keyboard.press('Escape');
          await page.locator('.registry-modal-card').waitFor({ state: 'hidden' });
          assert.ok(await opener.evaluate(element => document.activeElement === element));
        });
        if(path==='logotypenomine') await check(`${lang}/${theme} logo SVG download`,async()=>{
          await page.locator('[data-format="svg"]').click();
          const link=page.locator('.logo-download-btn').first();
          assert.ok(new URL(await link.getAttribute('href'),origin+'/logotypenomine/').pathname.endsWith('.svg'));
          const dl=page.waitForEvent('download');
          await link.click();
          const d=await dl;
          assert.ok(d.suggestedFilename().endsWith('.svg'));
          assert.equal(await d.failure(),null);
        });
      } finally { await page.close(); }
    }
    await c.close();
  }
  const c=await context('ru','light','no-preference');
  // Exercise shared JSON dialog with a local fixture; no real card is registered.
  const page=await c.newPage();
  await page.route('**/affixes/script.js*',r=>r.fulfill({status:200,contentType:'text/javascript',body:''}));
  await check('JSON dialog fixture / generate / download / Escape',async()=>{
    await goto(page,'affixes');
    await page.waitForFunction(()=>Boolean(window.InteralJsonCardModal));
    await page.evaluate(async()=>{
      const modal=window.InteralJsonCardModal.init({openButtonId:'jsonBtn',buildCard:()=>({version:'1.0',test:true,form:'-test'}),getFilename:()=> 'fixture.json'});
      await modal.open(document.querySelector('#checkButton'));
      await modal.generate();
    });
    const data=JSON.parse(await page.locator('#jsonCardOutput').inputValue());
    assert.equal(data.test,true);
    const dl=page.waitForEvent('download'); await page.locator('#downloadJsonCardBtn').click();
    assert.equal((await dl).suggestedFilename(),'fixture.json');
    await page.keyboard.press('Escape');
    await page.waitForFunction(()=>document.querySelector('#jsonCardModal').getAttribute('aria-hidden')==='true');
  });
  await c.close();
} finally {
  await browser?.close();
  await new Promise(r=>server.close(r));
}
console.log('Design audit:',results.length,'checks passed;',failures.length,'failed.');
for(const failure of failures) console.error(failure);
assert.equal(failures.length,0,'Review failed design checks above.');

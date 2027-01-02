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

const forms=['affixes','altervordes','associativvordes','grammaticebrevivordes','indoeuropanvordes','internationalismes','vordesofcommunites'];
let browser;
const failures=[];
let passed=0;
async function check(label,fn){try{await fn();passed++;}catch(error){const failure=label+': '+error.message;failures.push(failure);console.error(failure);}}
async function assertContrast(page, selector, minimum=4.5, part='text') {
  const ratio=await page.locator(selector).first().evaluate((e,{part})=>{
    const ctx=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
    function rgba(v){ctx.clearRect(0,0,1,1);ctx.fillStyle=v;ctx.fillRect(0,0,1,1);return Array.from(ctx.getImageData(0,0,1,1).data).map(x=>x/255);}
    function over(f,b){return [0,1,2].map(i=>f[i]*f[3]+b[i]*(1-f[3])).concat(1);}
    function luminance(v){return [0,1,2].reduce((s,i)=>s+[.2126,.7152,.0722][i]*(v[i]<=.04045?v[i]/12.92:((v[i]+.055)/1.055)**2.4),0);}
    const style=getComputedStyle(e);
    let bg=[1,1,1,1]; const ancestors=[];for(let n=e;n;n=n.parentElement)ancestors.unshift(n);
    for(const n of ancestors)bg=over(rgba(getComputedStyle(n).backgroundColor),bg);
    const color=part==='border'?style.borderTopColor:part==='focus'?style.outlineColor:part==='placeholder'?getComputedStyle(e,'::placeholder').color:style.color;
    const fg=over(rgba(color),bg),a=luminance(fg),b=luminance(bg);
    return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
  },{part});
  assert.ok(ratio>=minimum, selector+' '+part+' '+ratio.toFixed(2)+':1 < '+minimum);
}
async function assertNoBorder(page, selector) {
  const edges=await page.locator(selector).evaluate(el=>{
    const css=getComputedStyle(el);
    return ['Top','Right','Bottom','Left'].map(edge=>[css['border'+edge+'Width'],css['border'+edge+'Color']]);
  });
  assert.ok(edges.every(([width,color])=>width==='0px'||color==='rgba(0, 0, 0, 0)'),selector+' has a visible border');
}
async function assertTintedSelection(page, selected, unselected, label) {
  const appearance = selector => page.locator(selector).first().evaluate((el, labelSelector) => {
    const css = getComputedStyle(el), text = getComputedStyle(el.querySelector(labelSelector));
    return { background: css.backgroundColor, image: css.backgroundImage, weight: text.fontWeight, color: text.color,
      decoration: text.textDecorationLine, check: !!el.querySelector('.interal-select-option-check') };
  }, label);
  const inactive = await appearance(unselected);
  const active = await appearance(selected);
  assert.equal(inactive.background, 'rgba(0, 0, 0, 0)');
  assert.equal(inactive.image, 'none');
  assert.equal(inactive.decoration, 'none');
  assert.deepEqual({...active,image:inactive.image}, {...inactive, check:false});
  assert.match(active.image,/^linear-gradient\(/,'selected dialog option must have the restrained shared tint');
  await assertNoBorder(page, selected);
}
async function assertCloseIcon(page, selector, theme) {
  const style=await page.locator(selector).evaluate(el=>{
    const css=getComputedStyle(el),icon=getComputedStyle(el,'::before');
    return [css.backgroundColor,css.color,icon.maskImage,css.width,css.height];
  });
  const black='rgb(0, 0, 0)', white='rgb(255, 255, 255)';
  assert.deepEqual(style.slice(0,2),theme==='dark'?[white,black]:[black,white]);
  assert.match(style[2], /Close\.svg/);
  assert.deepEqual(style.slice(3),['44px','44px']);
  await assertNoBorder(page,selector);
}
async function panel(page, selector, width) {
  const el=page.locator(selector);
  assert.ok(await el.isVisible(), selector+' hidden');
  const metrics=await el.evaluate(e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect();return {bg:s.backgroundColor, border:s.borderTopWidth,left:r.left,right:r.right,top:r.top,bottom:r.bottom};});
  assert.equal(metrics.border,'0px','decorative panel border returned');
  assert.ok(metrics.bg==='rgb(247, 239, 228)'||metrics.bg==='rgb(33, 33, 33)','panel is not opaque and theme-consistent: '+metrics.bg);
  assert.ok(metrics.left>=-1&&metrics.right<=width+1,selector+' overflows width');
}
async function fixtureModal(page, selector) {
  await page.locator(selector).evaluate(async e=>{
    const applyOpen=()=>{e.hidden=false;e.classList.add(e.matches('.registry-modal,.giscus-modal')?'is-open':'show');e.setAttribute('aria-hidden','false');};
    // Enter the same motion state the production close handlers require.
    await window.InteralModalMotion.open(e,{applyOpen});
  });
}
async function visit(page,path){
  await page.goto(origin+'/'+path+'/',{waitUntil:'domcontentloaded'});
  await page.locator('.top-menu-btn').waitFor({state:'visible',timeout:10000});
}
try {
  try { browser=await chromium.launch({headless:true,channel:'chrome'}); }
  catch { browser=await chromium.launch({headless:true}); }
  for(const lang of ['ru','en']) for(const theme of ['light','dark']) {
    const c=await browser.newContext({viewport:{width:1440,height:900},reducedMotion:'reduce'});
    c.setDefaultTimeout(8000);
    await c.addInitScript(({lang,theme})=>{localStorage.setItem('interal.lang',lang);localStorage.setItem('interal.theme',theme);},{lang,theme});
    await c.route('**/*',route=>{
      const u=new URL(route.request().url());
      if(u.origin!==origin||route.request().method()!=='GET'||/\/api\//.test(u.pathname)||(/\.(?:json|jsonl)$/i.test(u.pathname)&&/frequency%20lists|search-index|family-index/i.test(u.pathname)))return route.abort();
      return route.continue();
    });
    for(const width of [390,1440]){
      for(const path of forms){
        const page=await c.newPage();
        await page.setViewportSize({width,height:844});
        await check(lang+'/'+theme+'/'+width+'/'+path+' JSON',async()=>{
          await visit(page,path);
          await fixtureModal(page,'#jsonCardModal');
          await panel(page,'#jsonCardModal .modal-inner',width);
          await assertContrast(page,'#jsonCardTitle');
          await page.locator('#useAuthorBlock').check();
          // Real existing input and readonly output, fixture avoids card creation APIs.
          await assertContrast(page,'#authorDisplayName');
          await assertNoBorder(page,'#authorDisplayName');
          await page.locator('#authorDisplayName').evaluate(e=>e.setAttribute('placeholder','Name / Имя'));
          await assertContrast(page,'#authorDisplayName',4.5,'placeholder');
          await page.locator('#authorDisplayName').focus();
          await page.keyboard.press('Tab');
          await page.keyboard.press('Shift+Tab');
          assert.equal(await page.locator('#authorDisplayName').evaluate(e=>getComputedStyle(e).outlineStyle),'solid');
          await assertContrast(page,'#authorDisplayName',3,'focus');
          await assertContrast(page,'#jsonCardOutput');
          for(const button of ['#closeJsonCardBtn','#copyJsonCardBtn','#downloadJsonCardBtn']){
            await assertContrast(page,button,4.5);
            await assertNoBorder(page,button);
            const b=await page.locator(button).boundingBox();
            assert.ok(b.width>=44&&b.height>=44,button+' tap target');
          }
          await page.locator('#copyJsonCardBtn').evaluate(e=>e.classList.add('is-copied'));
          await assertContrast(page,'#copyJsonCardBtn',4.5);
          await assertCloseIcon(page,'#closeJsonCardBtn',theme);
          await page.locator('#closeJsonCardBtn').click();
          await page.waitForFunction(()=>document.querySelector('#jsonCardModal').getAttribute('aria-hidden')==='true');
          if(path==='indoeuropanvordes'){
            await fixtureModal(page,'#explainModal');
            await panel(page,'#explainModal .modal-inner',width);
            await assertContrast(page,'#closeExplainBtn');
            await assertCloseIcon(page,'#closeExplainBtn',theme);
          await page.locator('#closeExplainBtn').click();
          }
        });
        await page.close();
      }
      const page=await c.newPage();await page.setViewportSize({width,height:844});
      await check(lang+'/'+theme+'/'+width+' language modal + keyboard close',async()=>{
        await visit(page,'affixes');
        await page.locator('.top-menu-btn').click();
        await page.locator('[data-lang-trigger="true"]').click();
        await panel(page,'.menu-lang-modal-content',width);
        await assertContrast(page,'.menu-lang-title');
        await assertContrast(page,'.menu-lang-btn[data-lang="'+lang+'"]');
        await assertTintedSelection(page,'.menu-lang-btn[data-lang][aria-pressed="true"]',
          '.menu-lang-btn[data-lang][aria-pressed="false"]','.menu-lang-name');
        assert.equal(await page.locator('.menu-lang-btn[data-lang="'+lang+'"]').getAttribute('aria-pressed'),'true');
        assert.ok(['none','normal','""'].includes(await page.locator('.menu-lang-btn[data-lang="'+lang+'"]').evaluate(e=>getComputedStyle(e,'::after').content)),'active language must have no checkmark');
        await assertCloseIcon(page,'.menu-lang-modal-close',theme);
          await page.locator('.menu-lang-modal-close').click();
        await page.waitForFunction(()=>document.querySelector('.menu-lang-modal').hidden);
        await page.keyboard.press('Escape');
      });
      await check(lang+'/'+theme+'/'+width+' select + reset',async()=>{
        const trigger=page.locator('.interal-select-modal-field:has(#morphemeTypeInput) .interal-select-trigger');
        await trigger.click();
        await panel(page,'.interal-select-modal-panel',width);
        await assertContrast(page,'.interal-select-modal-title');
        await assertContrast(page,'.interal-select-option.is-selected');
        await assertTintedSelection(page,'.interal-select-option[aria-selected="true"]',
          '.interal-select-option[aria-selected="false"]','.interal-select-option-text');
        await assertCloseIcon(page,'.interal-select-modal-close',theme);
          await page.locator('.interal-select-modal-close').click();
        await page.waitForFunction(()=>document.querySelector('.interal-select-modal').hidden);
        await page.evaluate(()=>{window.__resetResult=window.InteralUI.confirmReset({message:'Fixture'});});
        await panel(page,'.interal-confirm-dialog',width);
        await assertContrast(page,'.interal-confirm-message');
        await assertContrast(page,'[data-confirm-cancel]');
        await assertContrast(page,'[data-confirm-ok]');
        await page.locator('[data-confirm-cancel]').click();
        assert.equal(await page.evaluate(()=>window.__resetResult),false);
      });
      await check(lang+'/'+theme+'/'+width+' registry JSON + discussion surfaces',async()=>{
        await visit(page,'registre');
        // Fixture only: no external giscus load; the production markup and styles are tested.
        await fixtureModal(page,'#json-modal');
        await panel(page,'.registry-modal-card',width);
        await assertContrast(page,'#json-modal-title');
        for (const selector of ['#json-view', '#json-modal-x', '#modal-copy-json']) {
          const control = page.locator(selector);
          await assertContrast(page, selector);
          assert.equal(await control.evaluate(el => getComputedStyle(el).borderTopColor),
            'rgba(0, 0, 0, 0)', selector + ' has a visible resting border');
        }
        const copyButton = page.locator('#modal-copy-json');
        await copyButton.focus();
        await page.keyboard.press('Shift+Tab');
        await page.keyboard.press('Tab');
        assert.equal(await copyButton.evaluate(el => getComputedStyle(el).outlineStyle), 'solid');
        await assertContrast(page, '#modal-copy-json', 3, 'focus');
        await assertCloseIcon(page,'#json-modal-x',theme);
          await page.locator('#json-modal-x').click();
        await page.waitForFunction(()=>document.querySelector('#json-modal').getAttribute('aria-hidden')==='true');
        await fixtureModal(page,'#giscus-modal');
        await panel(page,'.giscus-modal-card',width);
        await assertContrast(page,'#giscus-modal-title');
        await assertContrast(page,'#giscus-modal-x');
        await assertCloseIcon(page,'#giscus-modal-x',theme);
          await page.locator('#giscus-modal-x').click();
      });
      await page.close();
    } await c.close();
  }
} finally { await browser?.close();await new Promise(r=>server.close(r)); }
console.log('Modal contrast:',passed,'groups passed;',failures.length,'failed');
assert.equal(failures.length,0,'Review modal contrast and interaction failures above.');

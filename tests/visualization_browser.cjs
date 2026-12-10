// Browser regression; test-only Playwright, no external requests allowed.
'use strict';
const {chromium}=require(process.env.RUIKI_PLAYWRIGHT);
const fs=require('node:fs');
const path=require('node:path');
const {performance}=require('node:perf_hooks');
const {setTimeout:sleep}=require('node:timers/promises');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');

(async()=>{
 const out=path.resolve(process.argv[2]||'atlas-qa');
 fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({headless:true});
 try{
  const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:1});
  const errors=[],requests=[];
  page.on('pageerror',e=>errors.push(String(e)));
  page.on('request',r=>{if(/^https?:/i.test(r.url()))requests.push(r.url());});
  await page.route(/^https?:/i,r=>r.abort());
  await page.goto(pathToFileURL(path.resolve('Ruiki-Source-Atlas.html')).href);
  const diag=()=>page.evaluate(()=>window.atlasDiagnostics?.());
  // Poll from Node so the wait does not compile an eval-backed predicate
  // in the exported page. Keep its Content Security Policy in effect.
  async function waitForDraw(previous){
   const deadline=performance.now()+30000;
   do{
    const d=await diag();
    if(d && d.drawCount>previous) return d;
    await sleep(25);
   }while(performance.now()<deadline);
   assert.fail(`atlas did not redraw after count ${previous}`);
  }
  const initial=await waitForDraw(0);
  assert.equal(initial.layout,'cluster');assert.equal(initial.finite,true);
  assert.equal(initial.visible,initial.nodes);assert.ok(initial.nodes>0);
  await page.screenshot({path:path.join(out,'clusters.png'),fullPage:true});
  async function change(action){
   const before=(await diag()).drawCount;
   await action();
   const d=await waitForDraw(before);
   assert.equal(d.finite,true);return d;
  }
  const radial=await change(()=>page.locator('#radial').click());
  assert.equal(radial.layout,'radial');
  await page.screenshot({path:path.join(out,'radial.png'),fullPage:true});
  await change(()=>page.locator('#modules').click());
  assert.ok((await diag()).visible<initial.nodes);
  await change(()=>page.locator('#search').fill('ruiki.chat'));
  assert.ok((await diag()).visible>0);
  await change(()=>page.locator('#matches button').first().click());
  assert.ok((await page.locator('#detail').innerText()).includes('AST static'));
  await change(()=>page.locator('#focus').click());
  assert.equal(await page.locator('#search').inputValue(),'');
  await change(()=>page.locator('#reset').click());
  assert.equal((await diag()).visible,initial.nodes);
  await change(()=>page.locator('#cluster').click());
  await page.locator('#graph').hover();await change(()=>page.mouse.wheel(0,-160));
  const before=await diag();await page.waitForTimeout(300);const after=await diag();
  assert.equal(before.drawCount,after.drawCount,'idle redraw');
  await page.setViewportSize({width:390,height:844});
  await waitForDraw(after.drawCount);
  await page.screenshot({path:path.join(out,'mobile.png'),fullPage:true});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,'mobile overflow');
  assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
  const last=await diag(),samples=last.samples.slice().sort((a,b)=>a-b);
  fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({
   scope:'CI_HEADLESS_BROWSER_ONLY',nodes:last.nodes,edges:last.edges,
   draws:last.drawCount,cpu_draw_submission_ms:{min:samples[0],median:samples[Math.floor(samples.length/2)],max:samples.at(-1)},
   idle_window_ms:300,idle_redraws:after.drawCount-before.drawCount,
   external_requests:requests.length,page_errors:errors.length,
   visual_review:'NOT_ASSESSED',owner_gpu:'NOT_RUN'
  },null,2));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});

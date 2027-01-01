// Makes the PDFs and share images from the built site. Run after build.py: node _src/render.js
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');const D=path.join(__dirname,'..'),only=process.argv[2];
(async()=>{const b=await chromium.launch(),c=await b.newContext({ignoreHTTPSErrors:true});
await c.route(u=>u.host==='site.test',r=>{let f=D+new URL(r.request().url()).pathname;if(f.endsWith('/'))f+='index.html';fs.existsSync(f)?r.fulfill({path:f}):r.fulfill({status:404})});
const reps=[...fs.readdirSync(D+'/studies').filter(x=>fs.existsSync(`${D}/studies/${x}/index.html`)).map(x=>[`studies/${x}/`,x]),['ai-assessment-of-student-work/report/','ai-assessment-of-student-work']];
if(only!=='share')await Promise.all(reps.map(async([p,n])=>{const g=await c.newPage();await g.setViewportSize({width:720,height:1000});await g.goto('http://site.test/'+p,{waitUntil:'load'});
await g.evaluate(()=>{document.querySelectorAll('details').forEach(d=>d.open=true);const t=document.createElement('p');t.style.cssText='font-size:9.5pt;margin-top:6px';t.textContent='Timothy Gallagher, AlignED Studies. alignedstudies.org'+location.pathname;document.querySelector('.hd .sub').after(t)});await g.emulateMedia({media:'print'});await g.waitForTimeout(1500);
await g.pdf({path:`${D}/${p}${n}.pdf`,format:'A4',preferCSSPageSize:true,printBackground:true,displayHeaderFooter:true,headerTemplate:'<span></span>',footerTemplate:'<div style="font:8pt Arial;width:100%;text-align:center"><span class="pageNumber"></span></div>',margin:{top:'17mm',bottom:'17mm',left:'16mm',right:'16mm'},tagged:true,outline:true});console.log(n,Math.round(fs.statSync(`${D}/${p}${n}.pdf`).size/1024)+' KB');await g.close()}));
if(only!=='pdf'){fs.mkdirSync(D+'/assets/share',{recursive:true});const g=await c.newPage();await g.setViewportSize({width:1200,height:630});
const ps=JSON.parse(fs.readFileSync(__dirname+'/order.json')).flatMap(x=>x[1]);
for(const s of [...ps,'home']){await g.goto('http://site.test/'+(s==='home'?'':s+'/'),{waitUntil:'load'});
await g.addStyleTag({content:'.top,.tag,.w>.body,.nx,.fine,section,.acts{display:none!important}.hd{height:630px;border:0!important}.hd .w{height:630px;max-width:none;padding:0 70px;grid-template-columns:1.35fr 1fr;align-items:center}.hd h1{font-size:92px;margin:0}.hd .sub{display:none}.hd .w>div::after{content:"AlignED Studies, by Timothy Gallagher";display:block;font-size:27px;margin-top:34px}.home{padding:150px 70px 0;max-width:none}.home h1{font-size:170px}.home .lead{font-size:40px;max-width:none}'});
await g.evaluate(()=>document.fonts.ready);await g.screenshot({path:`${D}/assets/share/${s}.png`})}}
await b.close()})()

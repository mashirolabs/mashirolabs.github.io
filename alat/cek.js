// Memeriksa semua laman: tautan putus, galat, lebar, gambar, area sentuh. node alat/cek.js [folder potret]
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path'),A=path.resolve(__dirname,'..'),P=process.argv[2];
const T={html:'text/html',css:'text/css',svg:'image/svg+xml',webp:'image/webp',woff2:'font/woff2',png:'image/png'};
const sedia=(d)=>new Promise(k=>{const s=http.createServer((q,r)=>{let f=A+'/'+d+decodeURI(q.url.split('?')[0]);if(f.endsWith('/'))f+='index.html';if(!fs.existsSync(f)||fs.statSync(f).isDirectory()){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':T[f.split('.').pop()]||'text/plain'});r.end(fs.readFileSync(f))}).listen(0,()=>k(s.address().port))});
(async()=>{const b=await chromium.launch();let salah=0;const lapor=(...a)=>{salah++;console.log(...a)};
for(const d of['keluaran','contoh-rilis'].filter(d=>fs.existsSync(A+'/'+d))){const R='http://localhost:'+await sedia(d);
 const p=await b.newPage();const antre=[R+'/'],ada=new Set(antre);p.on('response',r=>r.status()>=400&&lapor(r.status(),r.url()));
 for(const u of antre){await p.goto(u);JSON.parse(await p.locator('script[type="application/ld+json"]').textContent());
  const jangkar=await p.evaluate(()=>[...document.links].filter(a=>a.hash&&a.pathname===location.pathname&&!document.querySelector(a.hash)).map(a=>a.hash));if(jangkar.length)lapor(u,jangkar);
  for(const a of await p.evaluate(()=>[...document.links].map(a=>a.href.split('#')[0])))if(a.startsWith(R)&&!ada.has(a)){ada.add(a);antre.push(a)}}
 console.log(d,antre.length,'laman terjangkau');
 await Promise.all([[320,'light'],[360,'light'],[390,'dark'],[768,'light'],[1024,'dark'],[1280,'light'],[1600,'light']].map(async([w,m])=>{const c=await b.newContext({viewport:{width:w,height:800},colorScheme:m,reducedMotion:'reduce'}),q=await c.newPage();q.on('pageerror',e=>lapor(w,e.message));
  for(const u of antre){await q.goto(u);await q.evaluate(async()=>{for(const i of document.images){i.loading='eager';await i.decode().catch(()=>{})}});
   const r=await q.evaluate(()=>({lebar:document.documentElement.scrollWidth,img:[...document.images].filter(i=>!i.naturalWidth).length,kecil:[...document.querySelectorAll('a,summary')].filter(a=>{const r=a.getBoundingClientRect();return r.width&&r.height<44&&!a.closest('p')&&!a.classList.contains('lewati')}).map(a=>a.textContent)}));
   if(r.lebar>w||r.img||r.kecil.length)lapor(w,u,JSON.stringify(r));
   if(P)await q.screenshot({path:`${P}/${d}-${w}-${new URL(u).pathname.replace(/\W+/g,'_')}.png`,fullPage:true})}}))}
await b.close();console.log(salah?salah+' masalah':'Semua lolos');process.exit(salah?1:0)})()

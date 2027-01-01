// Membuat gambar bagikan 1200x630 dan ikon PNG. Jalankan setelah bangun.py: node alat/bagikan.js
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),A=path.resolve(__dirname,'..');
const esc=t=>t.replace(/&/g,'&amp;');
(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1200,height:630}});
const pot=async(h,f,w,t,o)=>{await p.setViewportSize({width:w,height:t});fs.writeFileSync(A+'/aset/_x.html',`<style>@font-face{font-family:J;font-weight:700;src:url(huruf/jakarta-700.woff2)}@font-face{font-family:J;font-weight:500;src:url(huruf/jakarta-500.woff2)}*{box-sizing:border-box}body{margin:0;font-family:J;color:#17191c}svg,img{display:block}</style>${h}`);await p.goto('file://'+A+'/aset/_x.html');await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:A+'/aset/'+f,omitBackground:!!o})};
const {bahasa,aplikasi}=JSON.parse(fs.readFileSync(A+'/situs.json'));
const ubin=aplikasi.map(a=>`<img src="${a}/ikon.svg" width=300 style="border-radius:72px;box-shadow:0 20px 50px #00565b40">`)[0];
const kartu=(j,s,kanan,bg,w,arah)=>`<div dir="${arah}" style="display:flex;height:630px;background:${bg};color:${w};padding:0;padding-inline-start:72px;align-items:center;gap:40px;overflow:hidden"><div style="flex:1"><h1 style="font-size:66px;line-height:1.06;letter-spacing:-.025em;margin:0 0 26px">${esc(j)}</h1><p style="font-size:29px;line-height:1.4;font-weight:500;margin:0 0 40px">${esc(s)}</p><b style="font-size:26px">MasHIRO Labs</b></div>${kanan}</div>`;
for(const k of bahasa){const t=JSON.parse(fs.readFileSync(`${A}/isi/${k}.json`));
 await pot(kartu(t.beranda.judul,t.beranda.janji[2][1],`<div style="padding-inline-end:90px">${ubin}</div>`,'#cfe9e8','#17191c',t.arah),`bagikan-beranda-${k}.png`,1200,630);
 for(const a of aplikasi){const x=JSON.parse(fs.readFileSync(`${A}/aplikasi/${a}/${k}.json`)).laman;
  await pot(kartu(x.judul,x.pembuka,`<img src="${a}/beranda-${fs.existsSync(`${A}/aset/${a}/beranda-${k}-720.webp`)?k:'en'}-720.webp" style="width:390px;margin-top:110px;margin-inline-end:72px;border-radius:36px;align-self:flex-start;box-shadow:0 0 0 8px #0d1516">`,'#00565b','#fff',t.arah),`bagikan-${a}-${k}.png`,1200,630)}}
for(const a of aplikasi)await pot(`<img src="${a}/ikon.svg" width=512>`,a+'/ikon-512.png',512,512);
for(const n of[192,512])await pot(`<img src="logo.svg" width=${n}>`,`logo-${n}.png`,n,n,1);
fs.unlinkSync(A+'/aset/_x.html');await b.close()})()

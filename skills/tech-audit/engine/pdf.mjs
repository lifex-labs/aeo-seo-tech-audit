// usage: node pdf.mjs in.html out.pdf [chromePath] ; also: node pdf.mjs --dom URL
import puppeteer from 'puppeteer-core';
const a=process.argv.slice(2),dom=a[0]==='--dom';
const b=await puppeteer.launch({executablePath:process.env.CHROME_PATH,headless:true,args:[...JSON.parse(process.env.GX_CHROME_FLAGS||'[]'),'--getxeo-run='+(process.env.GX_MARK||'pdf')],timeout:60000});
const kill=setTimeout(()=>{try{b.process()?.kill('SIGKILL')}catch{};process.exit(3)},dom?60000:150000);
try{const p=await b.newPage();
if(dom){await p.setUserAgent('Mozilla/5.0 (compatible; GetXEOTechAuditBot/1.0)');await p.goto(a[1],{waitUntil:'networkidle2',timeout:45000}).catch(()=>{});process.stdout.write(await p.content())}
else{await p.goto('file://'+a[0],{waitUntil:'load',timeout:60000});await p.evaluate(()=>document.fonts.ready);await p.pdf({path:a[1],format:'A4',printBackground:true,preferCSSPageSize:true})}}
finally{clearTimeout(kill);await b.close().catch(()=>{})}

// Usage: node shot.js report.html out.png  (preinstalled Playwright)
const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage({deviceScaleFactor:2,viewport:{width:1100,height:800}});
await p.goto('file://'+require('path').resolve(process.argv[2]));await p.waitForTimeout(800);await (await p.$('#r')).screenshot({path:process.argv[3]});await b.close();})();

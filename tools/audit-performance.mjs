/** Repeated cold-profile Lighthouse checks. See README.md for preview setup. */
import fs from 'node:fs';
import path from 'node:path';
import {createRequire} from 'node:module';
import {parseArgs} from 'node:util';
import {pathToFileURL} from 'node:url';

const require=createRequire(new URL('./performance/package.json',import.meta.url));
const {default:lighthouse}=await import(pathToFileURL(require.resolve('lighthouse')));
const lighthouseRoot=path.dirname(path.dirname(require.resolve('lighthouse')));
const {default:desktopConfig}=await import(pathToFileURL(path.join(lighthouseRoot,'core/config/desktop-config.js')));
const chromeLauncher=await import(pathToFileURL(require.resolve('chrome-launcher')));
const {values}=parseArgs({options:{
  url:{type:'string'}, output:{type:'string',default:'/tmp/nikki-lighthouse'},
  runs:{type:'string',default:'3'}, browser:{type:'string',default:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'},
  representative:{type:'boolean',default:false}, 'ignore-certificate-errors':{type:'boolean',default:false},
}});
if (!values.url) throw new Error('Supply --url https://your-preview-origin');
const runs=Number(values.runs);
if (!Number.isInteger(runs) || runs<1) throw new Error('--runs must be a positive integer.');
const output=path.resolve(values.output);
fs.mkdirSync(output,{recursive:true});
const routes=['/'];
if(values.representative) routes.push('/about-us','/business-setup-uae','/saudi-arabia','/bahrain',
  '/pricing','/contact-us','/accounting-bookkeeping','/dmcc-company-formation',
  '/blogs','/blog/saudi-ai-market-entry');
const summary={lighthouse_version:null,base_url:values.url,kind:'Local or live laboratory audit; not a PageSpeed-hosted result.',
  started_at:new Date().toISOString(),minimum_score:91,results:[]};
for(const route of routes) for(const device of ['desktop','mobile']) {
  for(let run=1;run<=(route==='/'?runs:1);run++) {
    const chrome=await chromeLauncher.launch({chromePath:values.browser,chromeFlags:[
      '--headless=new','--no-first-run','--no-default-browser-check',
      ...values['ignore-certificate-errors']?['--ignore-certificate-errors']:[],
    ]});
    try {
      const url=new URL(route,values.url).href;
      const {lhr}=await lighthouse(url,{port:chrome.port,output:'json',logLevel:'error',
        onlyCategories:['performance','accessibility','best-practices','seo']},device==='desktop'?desktopConfig:undefined);
      if(lhr.configSettings.formFactor!==device || lhr.runtimeError) throw new Error(JSON.stringify(lhr.runtimeError||'Device configuration mismatch'));
      summary.lighthouse_version=lhr.lighthouseVersion;
      const label=(route==='/'?'home':route.slice(1).replaceAll('/','--'))+'-'+device+'-'+run;
      fs.writeFileSync(path.join(output,label+'.json'),JSON.stringify(lhr));
      const item={route,device,run,scores:Object.fromEntries(Object.entries(lhr.categories).map(([key,value])=>[key,Math.round(value.score*100)])),
        metrics:Object.fromEntries(['first-contentful-paint','largest-contentful-paint','speed-index','total-blocking-time','cumulative-layout-shift'].map(key=>[key,lhr.audits[key].numericValue])),
        throttling:lhr.configSettings.throttling,warnings:lhr.runWarnings};
      summary.results.push(item);
      fs.writeFileSync(path.join(output,'summary.json'),JSON.stringify(summary,null,2)+'\n');
      console.log(JSON.stringify(item));
    } finally {await chrome.kill();}
  }
}
summary.finished_at=new Date().toISOString();
summary.pass=summary.results.every(item=>item.scores.performance>=91 && item.scores.accessibility>90 && item.scores['best-practices']>90 && item.scores.seo>90);
fs.writeFileSync(path.join(output,'summary.json'),JSON.stringify(summary,null,2)+'\n');
console.log('Performance gate:',summary.pass?'PASS':'FAIL');
if(!summary.pass)process.exitCode=1;

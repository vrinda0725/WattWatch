// Offline DOM/canvas logic test for all six pages. A real browser visual check is separate.
const fs=require('fs'), vm=require('vm'), path=require('path'), assert=require('assert');
const html=fs.readFileSync(path.join(__dirname,'../app/dashboard.html'),'utf8');
const script=html.split('<script>')[1].split('</script>')[0];
const elements={}; let downloads=[],blobs=[];
function elem(){return {value:'',textContent:'',innerHTML:'',children:[],hidden:false,className:'',clientWidth:960,clientHeight:310,attrs:{},setAttribute(k,v){this.attrs[k]=v},append(x){this.children.push(x)},replaceChildren(){this.children=[]},click(){downloads.push(this.download)},getContext(){return new Proxy({}, {get:(o,k)=>o[k]||(()=>{}),set:(o,k,v)=>(o[k]=v,true)})}}}
for(let k of ['model','sort','direction'])elements[k]=elem(); elements.model.value='if';elements.sort.value='score';elements.direction.value='all';
const document={getElementById:(k)=>elements[k]??(elements[k]=elem()),createElement:()=>elem()};
const sandbox={document,window:{devicePixelRatio:1},Blob,URL:{createObjectURL:(b)=>(blobs.push(b),'blob:mock'),revokeObjectURL(){}},setTimeout:fn=>fn(),console};
vm.createContext(sandbox);vm.runInContext(script,sandbox);
const pageNames=['overview','energy','anomalies','comparison','review','about'];
function nav(p){elements['nav-'+p].onclick();assert.equal(elements['nav-'+p].attrs['aria-current'],'page');for(let q of pageNames)assert.equal(elements['page-'+q].hidden,q!==p)}
assert.equal(elements.hours.textContent,'2,952');assert.equal(elements.flags.textContent,'169');
nav('energy');elements.start.value='2025-05-05';elements.end.value='2025-05-10';elements.start.onchange();assert.equal(elements.hours.textContent,'144');assert.equal(elements['daily-rows'].children.length,6);
nav('anomalies');elements.model.value='baseline';elements.model.onchange();assert(elements.rows.children.length>0);
elements.direction.value='high';elements.direction.onchange();assert(elements.rows.children.length>0);elements.download.onclick();
nav('comparison');assert(elements.eval.innerHTML.includes('Precision@50'));assert(elements.confusion.innerHTML.includes('TN'));assert(elements['metric-bars'].innerHTML.includes('False alarms/month'));
nav('review');assert.equal(elements['reviewed-count'].textContent,'0');assert(Number(elements['candidate-count'].textContent.replaceAll(',',''))>0);
elements['save-review'].onclick();assert.equal(elements['reviewed-count'].textContent,'0');assert(elements['review-status'].textContent.includes('provide'));
elements.review.onclick();
elements['review-label'].value='uncertain';elements.reviewer.value='Synthetic test reviewer';elements['review-note'].value='Test only; not actual evidence.';elements['save-review'].onclick();
assert.equal(elements['reviewed-count'].textContent,'1');assert.equal(elements['review-uncertain'].textContent,'1');elements.review.onclick();
elements['clear-review'].onclick();assert.equal(elements['reviewed-count'].textContent,'0');
nav('about');assert(elements['split-table'].innerHTML.includes('Training'));
nav('overview');elements.direction.value='all';elements.reset.onclick();assert.equal(elements.hours.textContent,'2,952');
(async()=>{assert.deepEqual(downloads,['visible_alerts.csv','review_candidates.csv','reviewed.csv']);
const blank=await blobs[1].text(),filled=await blobs[2].text();
assert(!blank.includes('Synthetic test reviewer'));assert(filled.includes('Synthetic test reviewer'));assert(filled.includes('Test only; not actual evidence.'));
console.log('Dashboard JS test passed: all six pages, date filters, daily aggregates, anomaly filters, metrics, review input/clear and CSV exports.');
})().catch(e=>{console.error(e);process.exit(1)});

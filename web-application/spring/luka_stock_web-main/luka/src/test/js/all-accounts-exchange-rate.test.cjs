const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('luka/src/main/webapp/resources/js/page/all-accounts.js','utf8');
const quote={price:1451.75,currency:'KRW',asOf:'2026-11-04T01:23:45Z',source:'한국투자증권 Open API · USD/KRW 환율 (지연 가능)'};
function row(extra={}){return {region:'해외',currency:'USD',exchangeRate:'',state:'new',...extra};}
function setup(items,fetch){
  const elements={'aa-exchange-at':{textContent:'',title:''},'aa-exchange-rate':{textContent:'',title:''}},inputs=items.map(r=>({value:r.exchangeRate,style:{}})),statuses=[];
  const context={rows:items,exchangeQuote:null,exchangePromise:null,exchangeError:'',exchangeAttemptAt:0,exchangeReceivedAt:0,
    savingHoldings:false,saleBusy:false,api:'/api/stock-accounts/holdings',fetch,Date,Number,Intl,Promise,
    $:id=>elements[id],jsonResponse:r=>r.json(),renderStatus:i=>statuses.push(i),updateQuoteDisplay:()=>{},
    document:{querySelector:selector=>inputs[Number(selector.match(/data-index="(\d+)"/)[1])]},
    quoteTime:value=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}).format(new Date(value))};
  vm.createContext(context);
  vm.runInContext(source.slice(source.indexOf('  function usesUsdExchange('),source.indexOf('  function initExchangeInfo(')),context);
  return {context,elements,inputs,statuses};
}
const response=(data=quote,ok=true)=>({ok,json:async()=>data});
test('one request fills all empty overseas USD rates and shows provider time in Korea',async()=>{
  const rows=[row(),row(),row({region:'국내',currency:'KRW',exchangeRate:'1'}),row({currency:'JPY',exchangeRate:'9.5'})],urls=[];
  const {context:c,elements,inputs}=setup(rows,async url=>{urls.push(url);return response();});
  const first=c.requestExchangeRate();assert.equal(c.requestExchangeRate(),first);await first;
  assert.deepEqual(urls,['/api/exchange-rates/usd-krw']);assert.equal(rows[0].exchangeRate,'1451.75');assert.equal(inputs[0].value,'1451.75');assert.equal(rows[1].exchangeRate,'1451.75');assert.equal(rows[0].state,'dirty');
  assert.equal(rows[2].exchangeRate,'1');assert.equal(rows[3].exchangeRate,'9.5');assert.match(elements['aa-exchange-at'].textContent,/2026-11-04 10:23:45/);
  assert.equal(elements['aa-exchange-rate'].textContent,'$1 = 1,451.75원');
  assert.equal(inputs[0].style.width,'calc(7ch + 16px)');
});
test('existing saved rates and manual overrides survive first lookup and periodic refresh',async()=>{
  const rows=[row({exchangeRate:'1300',state:'saved'}),row({exchangeRate:'1499',fxManual:true,state:'dirty'})];
  const {context:c}=setup(rows,async()=>response());await c.requestExchangeRate();await c.requestExchangeRate(true);
  assert.equal(rows[0].exchangeRate,'1300');assert.equal(rows[0].state,'saved');assert.equal(rows[1].exchangeRate,'1499');
});
test('typing a manual rate while a lookup is pending prevents replacement',async()=>{
  let finish;const r=row(),{context:c}=setup([r],()=>new Promise(resolve=>finish=resolve));
  const request=c.requestExchangeRate();await Promise.resolve();r.fxManual=true;r.exchangeRate='1488.25';finish(response());await request;
  assert.equal(r.exchangeRate,'1488.25');
});
test('a late USD result cannot affect a changed currency or removed holding',async()=>{
  let finish;const r=row(),{context:c}=setup([r],()=>new Promise(resolve=>finish=resolve));
  const request=c.requestExchangeRate();await Promise.resolve();r.currency='KRW';c.resetExchangeRate(r);finish(response());await request;
  assert.equal(r.exchangeRate,'1');assert.equal(r.fxAsOf,null);
});
test('unavailable or invalid FX leaves the rate empty and allows the user to type one',async()=>{
  for(const data of [{message:'환율 조회 실패'}, {...quote,currency:'USD'}, {...quote,asOf:''}, {...quote,price:0}]){
    const r=row(),{context:c,elements}=setup([r],async()=>response(data,!data.message));await c.requestExchangeRate();
    assert.equal(r.exchangeRate,'');assert.match(elements['aa-exchange-at'].textContent,/미확인/);assert.ok(c.exchangeError);
    r.exchangeRate='1500';r.fxManual=true;await c.requestExchangeRate(true);assert.equal(r.exchangeRate,'1500');
  }
});
test('cached references fill new USD rows without more requests, while existing rates stay fixed',async()=>{
  let calls=0;const r=row(),{context:c}=setup([r],async()=>{calls++;return response();});
  await c.requestExchangeRate();const added=row();c.rows.push(added);await c.requestExchangeRate();
  assert.equal(calls,1);assert.equal(added.exchangeRate,'1451.75');r.exchangeRate='1470';r.fxManual=true;await c.requestExchangeRate();assert.equal(r.exchangeRate,'1470');
});
test('the latest reference is preloaded even before a USD holding is added',async()=>{
  let requests=0;const r=row({region:'국내',currency:'KRW',exchangeRate:'1'}),{context:c,elements}=setup([r],async()=>{requests++;return response();});
  await c.requestExchangeRate();assert.equal(requests,1);assert.match(elements['aa-exchange-at'].textContent,/2026-11-04 10:23:45/);
  assert.match(elements['aa-exchange-rate'].textContent,/1,451.75원/);assert.equal(r.exchangeRate,'1');
  r.region='해외';r.currency='USD';c.resetExchangeRate(r);
  assert.equal(r.exchangeRate,'1451.75');assert.equal(r.fxAsOf,quote.asOf);
  await c.requestExchangeRate();assert.equal(requests,1);
});
test('USD exchange cells show the numeric rate without repeated info buttons',()=>{
  const c={};vm.createContext(c);vm.runInContext(source.slice(source.indexOf('  function n(v)'),source.indexOf('  function complete(')),c);
  const html=c.input(row({exchangeRate:'1451.75'}),'exchangeRate',2,'inputmode="decimal"');
  assert.match(html,/<input[^>]*value="1451.75"/);assert.doesNotMatch(html,/<button|data-exchange-info/);
  assert.match(html,/width:calc\(7ch \+ 16px\)/);
  assert.doesNotMatch(c.input(row({currency:'KRW',region:'국내',exchangeRate:'1'}),'exchangeRate',0,''),/data-exchange-info/);
});
test('a missing foreign exchange rate cannot be saved as an invented rate of one',()=>{
  const c={n:value=>Number(value)||0};vm.createContext(c);vm.runInContext(source.slice(source.indexOf('  function complete('),source.indexOf('  function ledgerCode(')),c);
  const r={...row(),broker:'토스',ticker:'',name:'아이온큐',qty:'1',avg:'28.88'};
  assert.equal(c.complete(r),false);r.exchangeRate='1451.75';assert.equal(c.complete(r),true);
});
test('actual region and rate input handlers start automatic lookup and protect subsequent typing',async()=>{
  let finish;const r=row({region:'국내',currency:'KRW',exchangeRate:'1'}),{context:c}=setup([r],()=>new Promise(resolve=>finish=resolve)),handlers={};
  const originalDollar=c.$;
  c.$=id=>id==='aa-body'?{addEventListener:(type,fn)=>handlers[type]=fn}:originalDollar(id);
  c.saveRow=()=>{};c.render=()=>c.requestExchangeRate();c.updateSummary=()=>{};
  vm.runInContext(source.slice(source.indexOf('  $("aa-body").addEventListener("input"'),source.indexOf('  $("aa-body").addEventListener("click"')),c);
  handlers.change({target:{dataset:{index:'0',field:'region'},value:'해외'}});
  assert.equal(r.currency,'USD');assert.equal(r.exchangeRate,'');const request=c.exchangePromise;await Promise.resolve();
  handlers.input({target:{dataset:{index:'0',field:'exchangeRate'},value:'1478.25'}});
  assert.equal(r.fxManual,true);finish(response());await request;assert.equal(r.exchangeRate,'1478.25');
});

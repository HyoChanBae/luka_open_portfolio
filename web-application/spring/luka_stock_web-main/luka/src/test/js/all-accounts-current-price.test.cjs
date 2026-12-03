const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('luka/src/main/webapp/resources/js/page/all-accounts.js','utf8');
function setup(fetch){
  const row={region:'해외',ticker:'',name:'아이온큐',currency:'USD',qty:'30',avg:'28.88',price:''};
  const context={gridDisplayCurrency:null,rows:[row],api:'/api/stock-accounts/holdings',fetch,Intl,Date,Number,encodeURIComponent,
    jsonResponse:r=>r.json(),n:v=>Number(v)||0,money:(v,c)=>`${v} ${c}`,esc:s=>String(s),updates:0};
  vm.createContext(context);
  vm.runInContext(source.slice(source.indexOf('  function n(v)'),source.indexOf('  function esc(')),context);
  vm.runInContext(source.slice(source.indexOf('  function quoteKey('),source.indexOf('  function render(){',source.indexOf('  function quoteKey('))),context);
  vm.runInContext('updateQuoteDisplay=function(){updates++;};',context);
  return {context,row};
}
const flush=()=>new Promise(resolve=>setImmediate(resolve));
test('current quote calculates both amounts and converts provider time to Korea time',async()=>{
  let url;
  const {context:c,row:r}=setup(async u=>{url=u;return {ok:true,json:async()=>({symbol:'IONQ',price:31,currency:'USD',asOf:'2026-11-03T20:00:00Z',source:'test'})};});
  c.requestCurrentPrices();await flush();
  assert.match(url,/name=/);assert.equal(r.quoteState,'ready');assert.equal(r.price,'31');
  assert.match(c.quoteCells(r,0),/\$930/);assert.match(c.quoteCells(r,0),/\+\$63.6/);
  assert.match(c.quoteCells(r,0),/aa-profit-percent positive">\(\+7\.34%\)/);
  assert.equal(c.quoteTime(r.quoteAt),'2026-11-04 05:00:00');
  assert.equal(r.quoteSymbol,'IONQ');assert.equal(r.quoteSymbolKey,c.quoteKey(r));
});
test('a failed or wrong-currency quote keeps the price unknown and values the holding at purchase cost',async()=>{
  for(const response of [{ok:false,json:async()=>({message:'조회 실패'})},{ok:true,json:async()=>({price:100,currency:'KRW',asOf:'2026-11-03T20:00:00Z'})}]){
    const {context:c,row:r}=setup(async()=>response);c.requestCurrentPrices();await flush();
    assert.equal(r.quoteState,'error');assert.equal(c.quoted(r),false);assert.match(c.quoteCells(r,0),/미확인/);assert.doesNotMatch(c.quoteCells(r,0),/-866/);assert.match(c.quoteCells(r,0),/평균단가 기준/);assert.match(c.quoteCells(r,0),/866.4/);assert.equal(c.holdingValuation(r).profit,0);
  }
});
test('overseas holdings entered in KRW request converted prices without rewriting purchase cost or currency',async()=>{
  let url;
  const {context:c,row:r}=setup(async u=>{url=u;return {ok:true,json:async()=>({symbol:'IONQ',price:43400,currency:'KRW',asOf:'2026-11-03T20:00:00Z',source:'test · USD/KRW 원화 환산'})};});
  Object.assign(r,{currency:'KRW',avg:'40000',exchangeRate:'1',state:'saved'});
  c.requestCurrentPrices();await flush();
  const query=new URL(url,'http://localhost').searchParams;
  assert.equal(query.get('currency'),'KRW');assert.equal(query.get('market'),'OVERSEAS');
  assert.equal(r.quoteState,'ready');assert.equal(r.price,'43400');
  assert.equal(r.currency,'KRW');assert.equal(r.avg,'40000');assert.equal(r.exchangeRate,'1');assert.equal(r.state,'saved');
  assert.equal(c.holdingValuation(r).value,1302000);assert.equal(c.holdingValuation(r).profit,102000);
  assert.match(c.quoteCells(r,0),/43,400원/);assert.match(c.quoteCells(r,0),/\+102,000원/);
  assert.doesNotMatch(c.quoteCells(r,0),/평균단가 기준/);
});
test('editing a stock while a request is pending ignores its old price',async()=>{
  let resolve;const {context:c,row:r}=setup(()=>new Promise(r=>resolve=r));
  c.requestCurrentPrices();r.name='오클로';
  resolve({ok:true,json:async()=>({symbol:'IONQ',price:31,currency:'USD',asOf:'2026-11-03T20:00:00Z'})});await flush();
  assert.equal(c.quoted(r),false);assert.equal(r.price,'');
  assert.equal(r.quoteSymbol,undefined);
});
test('same stock renders do not repeat a request and quotes do not mark holdings dirty',async()=>{
  let calls=0;const {context:c,row:r}=setup(async()=>{calls++;return {ok:true,json:async()=>({price:31,currency:'USD',asOf:'2026-11-03T20:00:00Z'})};});r.state='saved';
  c.requestCurrentPrices();c.requestCurrentPrices();await flush();c.requestCurrentPrices();await flush();
  assert.equal(calls,1);assert.equal(r.state,'saved');
});

test('profit cells switch signs and color classes with updated prices and remain neutral at zero',()=>{
  const {context:c,row:r}=setup();
  Object.assign(r,{qty:'3',avg:'10',quoteState:'ready',quoteAt:'2026-11-03T20:00:00Z',quoteSource:'test'});
  r.quoteKey=c.quoteKey(r);
  for(const [price,text,tone,rate] of [['12','+$6','positive','+20.00'],['8','-$6','negative','-20.00'],['10','$0','','0.00']]){
    r.price=price;
    const html=c.quoteCells(r,0),profit=html.slice(html.indexOf('data-quote-profit='));
    assert.ok(profit.includes('>'+text+'</span>'));
    assert.ok(profit.includes('class="aa-profit-value'+(tone?' '+tone:'')+'"'));
    assert.ok(profit.includes('</span><span class="aa-profit-percent'+(tone?' '+tone:'')+'">('+rate+'%)</span>'));
    assert.ok(!html.includes('달러'));
  }
  r.currency='KRW';r.price='12';r.quoteKey=c.quoteKey(r);
  assert.match(c.quoteCells(r,0),/aa-profit-value positive">\+6원/);
  assert.match(c.quoteCells(r,0),/\(\+20\.00%\)/);
});

test('profit percentages use each purchase lot cost, including fractional quantities',()=>{
  const {context:c,row:r}=setup();
  Object.assign(r,{qty:'30',avg:'28.88',price:'26.43',quoteState:'ready',quoteAt:'2026-11-03T20:00:00Z'});
  r.quoteKey=c.quoteKey(r);
  assert.match(c.quoteCells(r,0),/\(-8\.48%\)/);
  r.avg='28.71';r.qty='0.5';
  assert.match(c.quoteCells(r,0),/\(-7\.94%\)/);
  r.currency='KRW';r.avg='333,500';r.price='315500';r.qty='1';r.quoteKey=c.quoteKey(r);
  assert.match(c.quoteCells(r,0),/\(-5\.40%\)/);
});

test('zero or missing purchase cost omits percentages and cost fallback stays at zero percent',()=>{
  const {context:c,row:r}=setup();
  for(const cost of [0,null,undefined,NaN,Infinity])assert.doesNotMatch(c.profitCellValue(10,'USD',cost),/%/);
  assert.equal(c.profitCellValue(null,'USD',100),'미확인');
  assert.match(c.profitCellValue(-0.001,'USD',100),/\(0\.00%\)/);
  r.quoteState='error';
  assert.match(c.quoteCells(r,0),/평균단가 기준/);
  assert.match(c.quoteCells(r,0),/\(0\.00%\)/);
});

test('sub-cent gains and losses display neutral zero without a misleading signed zero',()=>{
  const {context:c}=setup();
  for(const value of [0.004,-0.004,0,-0])assert.equal(c.profitCellValue(value,'USD'),'<span class="aa-profit-value">$0</span>');
  assert.match(c.profitCellValue(0.01,'USD'),/positive">\+\$0.01/);
  assert.match(c.profitCellValue(-0.01,'USD'),/negative">-\$0.01/);
  assert.equal(c.profitCellValue(null,'USD'),'미확인');
});

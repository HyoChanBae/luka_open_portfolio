const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const {test}=require('node:test');
const source=fs.readFileSync(path.join(__dirname,'../../main/webapp/resources/js/page/all-accounts.js'),'utf8');

function setup(pageDiv='REAL'){
  const elements={'aa-body':{innerHTML:'',addEventListener(type,handler){this[type]=handler;}},'aa-term-filter':{value:''},'aa-visible':{}};
  const calls=[],rows=[
    {name:'삼성전자',ticker:'005930',region:'국내',currency:'KRW',term:'장기',state:'saved'},
    {name:'아이온큐',ticker:'IONQ',region:'해외',currency:'USD',term:'장기',state:'saved'},
  ];
  const ctx=vm.createContext({pageDiv,integrated:!pageDiv,regionFilter:'all',rows,elements,$:id=>elements[id],n:Number,
    hideExchangeInfo(){},updateSummary(){},fillBotAccounts(){},requestCurrentPrices(){},requestExchangeRate(){},updateQuoteDisplay(){},
    gridAverageContent:(r,i)=>`<input data-index="${i}" data-field="avg">`,ledgerLabel:()=> '실제',opts:()=>'',brokerCell:()=> '토스',input:(r,f,i)=>`<input data-index="${i}" data-field="${f}">`,quoteCells:()=>'<td></td><td></td><td></td>',
    openHistory:(stock,view)=>calls.push({stock,view}),notice:message=>calls.push({message})});
  vm.runInContext(source.slice(source.indexOf('  function esc('),source.indexOf('  function opts(')),ctx);
  vm.runInContext(source.slice(source.indexOf('  function gridChartCell('),source.indexOf('  function fillBotAccounts(')),ctx);
  const events=source.indexOf('  initProfitInfo($("aa-compare-view"))');
  vm.runInContext(source.slice(source.indexOf('  $("aa-body").addEventListener("click",function(e){',events),source.indexOf('  $("aa-pairs").addEventListener',events)),ctx);
  return {ctx,elements,calls};
}

test('actual-account rows place an accessible chart icon between exchange rate and purchase price',()=>{
  const {ctx,elements}=setup();ctx.regionFilter='해외';ctx.render();
  const html=elements['aa-body'].innerHTML;
  assert.match(html,/data-grid-chart="1"/);assert.match(html,/aria-label="아이온큐 차트 보기"/);
  assert.ok(html.indexOf('data-field="exchangeRate"')<html.indexOf('data-grid-chart'));
  assert.ok(html.indexOf('data-grid-chart')<html.indexOf('data-field="avg"'));
  assert.equal((html.match(/<td[ >]/g)||[]).length,17);
  elements['aa-body'].click({target:{closest:()=>({dataset:{gridChart:'1'}})}});
  assert.equal(ctx.rows[1].ticker,'IONQ');
});

test('chart clicks use the current underlying row even after filtering, and open the market tab',()=>{
  const {ctx,elements,calls}=setup();ctx.regionFilter='해외';ctx.render();
  ctx.rows[1].ticker='AAPL';ctx.rows[1].name='애플';
  elements['aa-body'].click({target:{closest:()=>({dataset:{gridChart:'1'}})}});
  assert.equal(calls[0].stock.ticker,'AAPL');assert.equal(calls[0].view,'market');
  ctx.rows[1].ticker='MSFT';assert.equal(calls[0].stock.ticker,'AAPL');
  elements['aa-body'].click({target:{closest:()=>null}});assert.equal(calls.length,1);
});

test('blank stock rows ask for a stock rather than opening an unrelated chart',()=>{
  const {ctx,elements,calls}=setup();ctx.rows[0].name='';ctx.rows[0].ticker='';
  elements['aa-body'].click({target:{closest:()=>({dataset:{gridChart:'0'}})}});
  assert.match(calls[0].message,/종목명 또는 종목코드/);assert.equal(calls[0].view,undefined);
});

test('the optional chart column keeps empty rows and other account layouts aligned',()=>{
  for(const [division,count] of [['REAL',17],['SCENARIO',16],['',17]]){
    const {ctx,elements}=setup(division);ctx.render();
    assert.equal((elements['aa-body'].innerHTML.match(/data-grid-chart=/g)||[]).length,division==='REAL'?2:0);
    ctx.rows=[];ctx.render();assert.match(elements['aa-body'].innerHTML,new RegExp('colspan="'+count+'"'));
  }
});

test('registration dates remain readonly and show pending or unknown states honestly',()=>{
  const {ctx,elements}=setup();
  ctx.rows=[
    {name:'기존 종목',holdingId:1,registeredDate:'2026-11-06 09:34:56',state:'saved'},
    {name:'새 종목',state:'new'},
    {name:'과거 종목',holdingId:2,state:'saved'},
  ];
  ctx.render();
  const cells=[...elements['aa-body'].innerHTML.matchAll(/<td class="aa-holding-date"[^>]*>(.*?)<\/td>/g)].map(m=>m[1]);
  assert.deepEqual(cells,['2026-11-06 09:34:56','저장 전','—']);
});

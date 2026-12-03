const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('luka/src/main/webapp/resources/js/page/all-accounts.js','utf8');
const lot=(extra={})=>{const row={holdingId:1,broker:'토스',ledger:'실제',region:'해외',term:'장기',ticker:'SMR',name:'뉴스케일파워',
  currency:'KRW',qty:'2.5',avg:'14000',price:'12600',exchangeRate:'1',memo:'',state:'saved',quoteState:'ready',quoteAt:'2026-11-12T01:00:00Z',...extra};row.quoteKey=[row.region,row.ticker,row.name,row.currency].join('|');return row;};
function setup(rows=[lot()]){
  const buttons=['KRW','USD'].map(currency=>({dataset:{gridCurrency:currency},attributes:{},setAttribute(k,v){this.attributes[k]=v;}}));
  const handlers={},elements={'aa-grid-currency':{querySelectorAll:()=>buttons},'aa-grid-currency-note':{},
    'aa-body':{querySelectorAll:()=>[],addEventListener:(name,fn)=>handlers[name]=fn}};
  const c=vm.createContext({rows,gridDisplayCurrency:'KRW',stockSummaryCurrency:'USD',exchangeQuote:{price:1400,asOf:'2026-11-12T01:00:00Z'},
    exchangePromise:null,exchangeError:'',savingHoldings:false,saleBusy:false,document:{querySelector:()=>null},$:id=>elements[id],
    updateSummary(){},setTimeout});
  vm.runInContext(source.slice(source.indexOf('  function n(v)'),source.indexOf('  function holdingsUrl(')),c);
  vm.runInContext(source.slice(source.indexOf('  function quoteKey('),source.indexOf('  var quoteQueue=')),c);
  vm.runInContext(source.slice(source.indexOf('  function stockSummaryMoney('),source.indexOf('  function updateStockSummaryCurrency(')),c);
  c.initGridCurrency();return {c,buttons,elements,handlers};
}

test('grid dollars convert every overseas KRW amount and toggle without changing editable data or save payload',()=>{
  const row=lot(),{c,buttons,elements}=setup([row]),before=JSON.stringify(row),payload=JSON.stringify(c.payload(row));
  assert.match(c.gridAverageContent(row,0),/data-field="avg"/);
  buttons[1].onclick();
  const display=c.gridHoldingDisplay(row);
  assert.equal(display.currency,'USD');assert.equal(display.average,10);assert.equal(display.price,9);
  assert.equal(display.value,22.5);assert.equal(display.profit,-2.5);
  assert.match(c.gridAverageContent(row,0),/\$10<small>KRW로 수정/);
  assert.doesNotMatch(c.gridAverageContent(row,0),/data-field="avg"/);
  const html=c.quoteCells(row,0);assert.match(html,/\$9/);assert.match(html,/\$22\.5/);assert.match(html,/-\$2\.5/);assert.match(html,/\(-10\.00%\)/);
  assert.equal(buttons[1].attributes['aria-pressed'],'true');assert.match(elements['aa-grid-currency-note'].textContent,/달러 표시/);
  assert.equal(c.stockSummaryCurrency,'USD');
  buttons[0].onclick();assert.match(c.quoteCells(row,0),/12,600원/);assert.match(c.gridAverageContent(row,0),/value="14,000"/);
  assert.equal(JSON.stringify(row),before);assert.equal(JSON.stringify(c.payload(row)),payload);
});

test('won view converts native dollars but domestic and other currency inputs remain in original currency',()=>{
  const {c,buttons}=setup();
  const usd=lot({currency:'USD',avg:'10',price:'12',qty:'2',exchangeRate:'999'});
  assert.equal(c.gridHoldingDisplay(usd).average,14000);assert.equal(c.gridHoldingDisplay(usd).value,33600);
  assert.match(c.gridAverageContent(usd,0),/USD로 수정/);
  buttons[1].onclick();assert.equal(c.gridHoldingDisplay(usd).value,24);assert.match(c.gridAverageContent(usd,0),/data-field="avg"/);
  const domestic=lot({region:'국내'});assert.equal(c.gridHoldingDisplay(domestic).currency,'KRW');assert.match(c.quoteCells(domestic,0),/12,600원/);
  const euro=lot({currency:'EUR'});assert.equal(c.gridHoldingDisplay(euro).currency,'EUR');assert.match(c.gridAverageContent(euro,0),/유로/);
});

test('missing FX keeps converted values unknown and original average editable, then refreshes on valid FX',()=>{
  const row=lot(),{c,buttons,elements}=setup([row]);buttons[1].onclick();
  for(const price of [null,0,-1,NaN,Infinity]){
    c.exchangeQuote=price===null?null:{price};c.updateQuoteDisplay();
    assert.equal(c.gridHoldingDisplay(row).price,null);
    assert.match(c.gridAverageContent(row,0),/data-edit-average="0"[^>]*>미확인/);
    assert.doesNotMatch(c.quoteCells(row,0),/\$|NaN|Infinity/);
    assert.match(elements['aa-grid-currency-note'].textContent,/환율 미확인/);
  }
  c.exchangeQuote={price:1400};c.updateQuoteDisplay();assert.equal(c.gridHoldingDisplay(row).value,22.5);
  c.exchangeQuote={price:1500};c.updateQuoteDisplay();assert.equal(c.gridHoldingDisplay(row).value,21);
  c.exchangeError='offline';c.updateQuoteDisplay();assert.match(elements['aa-grid-currency-note'].textContent,/마지막 조회값 적용/);
  assert.equal(row.avg,'14000');assert.equal(row.currency,'KRW');
});

test('blank purchase amount and unavailable current quote never become zero dollar prices',()=>{
  const {c,buttons}=setup();buttons[1].onclick();
  const blank=lot({avg:'',price:'',qty:'',quoteState:'error'});
  assert.equal(c.gridHoldingDisplay(blank).average,null);assert.equal(c.gridHoldingDisplay(blank).value,null);
  assert.match(c.gridAverageContent(blank,0),/data-edit-average=/);assert.doesNotMatch(c.quoteCells(blank,0),/\$0/);
  const fallback=lot({price:'',quoteState:'error'});
  assert.equal(c.gridHoldingDisplay(fallback).value,25);assert.equal(c.gridHoldingDisplay(fallback).profit,0);
  assert.match(c.quoteCells(fallback,0),/평균단가 기준/);assert.match(c.quoteCells(fallback,0),/\(0\.00%\)/);
});

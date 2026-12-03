const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const source=fs.readFileSync(path.join(__dirname,'../../main/webapp/resources/js/page/all-accounts.js'),'utf8');
function view(rows=[]){
  const ids=['aa-stock-summary-body','aa-stock-summary-description','aa-stock-summary-count','aa-stock-summary-all','aa-stock-summary-domestic','aa-stock-summary-overseas','aa-stock-summary-scroll','aa-history-dialog','aa-purchase-history-body','aa-purchase-history-count','aa-total-value','aa-domestic-value','aa-overseas-value','aa-profit','aa-profit-rate','aa-total-count','aa-domestic-count','aa-overseas-count','aa-count-all','aa-count-domestic','aa-count-overseas'];
  const elements=Object.fromEntries(ids.map(id=>[id,{textContent:'',innerHTML:''}]));
  const buttons=['all','국내','해외'].map(value=>({dataset:{summaryFilter:value},attributes:{},classList:{toggle(name,enabled){this[name]=enabled;}},setAttribute(name,value){this.attributes[name]=value;}}));
  elements['aa-stock-summary-filters']={querySelectorAll:()=>buttons};
  const currencyButtons=['KRW','USD'].map(value=>({dataset:{summaryCurrency:value},attributes:{},classList:{toggle(name,enabled){this[name]=enabled;}},setAttribute(name,value){this.attributes[name]=value;}}));
  elements['aa-stock-summary-currency']={querySelectorAll:()=>currencyButtons};
  const opened=[];
  const c=vm.createContext({rows,stockSummaryFilter:'all',stockSummaryCurrency:'USD',exchangeQuote:null,exchangePromise:null,exchangeError:'',purchaseHistoryLots:null,integrated:false,regionFilter:'all',elements,$:id=>elements[id],document:{querySelector:()=>null},renderPrincipal(){},openHistory:(...args)=>opened.push(args)});
  vm.runInContext(source.slice(source.indexOf('  function n(v)'),source.indexOf('  function opts(')),c);
  vm.runInContext(source.slice(source.indexOf('  function quoteKey('),source.indexOf('  var quoteQueue=')),c);
  vm.runInContext(source.slice(source.indexOf('  function updateSummary('),source.indexOf('  var principal=')),c);
  vm.runInContext(source.slice(source.indexOf('  function normalizeMarketSymbol('),source.indexOf('  function historyMarketSymbol(')),c);
  elements['aa-stock-summary-body'].addEventListener=function(type,handler){this[type]=handler;};
  const events=source.indexOf('  initProfitInfo($("aa-compare-view"))');
  vm.runInContext(source.slice(source.indexOf('  $("aa-stock-summary-body").addEventListener',events),source.indexOf('  $("aa-body").addEventListener("click",function(e){',events)),c);
  c.initStockSummaryFilters();
  c.initStockSummaryCurrency();
  return {c,elements,buttons,currencyButtons,opened};
}
const lot=(props={})=>({name:'아이온큐',ticker:'IONQ',region:'해외',currency:'USD',qty:'30',avg:'28.88',price:'26.43',exchangeRate:'1300',quoteState:'ready',quoteAt:'2026-11-06T00:00:00Z',...props});
const near=(actual,expected)=>assert.ok(Math.abs(actual-expected)<1e-8,`${actual} != ${expected}`);

test('multiple purchases combine quantities, weighted purchase prices, valuation and profit',()=>{
  const {c,elements}=view([lot(),lot({qty:'5',avg:'28.71',broker:'다른 증권사',term:'단기'})]);
  const [s]=c.stockSummaryRows(c.rows);
  assert.equal(c.stockSummaryRows(c.rows).length,1);assert.equal(s.quantity,35);
  near(s.cost,1009.95);near(s.average,1009.95/35);near(s.value,925.05);near(s.profit,-84.9);
  c.updateQuoteDisplay();
  const html=elements['aa-stock-summary-body'].innerHTML;
  assert.equal(elements['aa-stock-summary-count'].textContent,'1개 종목');
  assert.match(html,/>35<\/td>/);assert.match(html,/\$28\.8557/);assert.match(html,/\$925\.05/);
  assert.match(html,/-\$84\.9/);assert.match(html,/\(-8\.41%\)/);
});

test('current price uses the latest quote instead of averaging prices while amounts sum grid rows',()=>{
  const rows=[lot({region:'국내',currency:'KRW',name:'삼성전자',ticker:'005930',qty:'10',avg:'100',price:'110'}),
    lot({region:'국내',currency:'KRW',name:'삼성전자',ticker:'005930',qty:'1',avg:'200',price:'120',quoteAt:'2026-11-06T00:01:00Z'})];
  const {c}=view(rows);const [s]=c.stockSummaryRows(rows);
  assert.equal(s.price,120);assert.equal(s.quoteAt,'2026-11-06T00:01:00Z');
  assert.equal(s.quantity,11);near(s.average,1200/11);assert.equal(s.value,1220);assert.equal(s.profit,20);
  assert.equal(c.stockSummaryRows([...rows].reverse())[0].price,120);
});

test('stock aliases and unambiguous names join but markets, conflicting codes and currencies stay separate',()=>{
  const {c}=view();
  const rows=[lot({ticker:'NASDAQ:IONQ'}),lot({ticker:'',name:' 아이 온 큐 ',qty:'0.5'}),lot({currency:'KRW'}),lot({region:'국내'})];
  const groups=c.stockSummaryRows(rows);assert.equal(groups.length,3);assert.equal(groups[0].quantity,30.5);
  assert.equal(c.stockSummaryRows([lot({ticker:'GOOG',name:'Alphabet'}),lot({ticker:'GOOGL',name:'Alphabet'}),lot({ticker:'',name:'Alphabet'})]).length,3);
  assert.equal(c.stockSummaryRows([lot({region:'국내',ticker:'A005930'}),lot({region:'국내',ticker:'005930.KS'})]).length,1);
});

test('unavailable quotes retain purchase-cost valuation and missing costs or zero quantity never invent a return',()=>{
  const {c,elements}=view([lot({name:'미확인 종목',ticker:'',qty:'3',avg:'134.17',price:'999',quoteState:'error'})]);
  const [s]=c.stockSummaryRows(c.rows);assert.equal(s.price,null);assert.equal(s.fallbackCount,1);near(s.value,402.51);assert.equal(s.profit,0);
  c.updateQuoteDisplay();assert.match(elements['aa-stock-summary-body'].innerHTML,/평균단가 기준 1건 포함/);assert.match(elements['aa-stock-summary-body'].innerHTML,/\(0\.00%\)/);
  c.rows=[lot(),lot({avg:'',qty:'2'})];
  const [missing]=c.stockSummaryRows(c.rows);assert.equal(missing.average,null);assert.equal(missing.profit,null);near(missing.value,32*26.43);
  c.rows=[lot({qty:'0'})];c.updateQuoteDisplay();assert.doesNotMatch(elements['aa-stock-summary-body'].innerHTML,/NaN|Infinity|%/);
});

test('edits, quote refreshes and removals update summary without mutating lots',()=>{
  const rows=[lot(),lot({qty:'5',avg:'28.71'})],{c,elements}=view(rows);
  const before=JSON.stringify(rows);c.updateQuoteDisplay();assert.equal(JSON.stringify(rows),before);
  rows[0].qty='10';rows[1].price='30';rows[1].quoteAt='2026-11-06T00:02:00Z';
  c.updateQuoteDisplay();assert.match(elements['aa-stock-summary-body'].innerHTML,/>15<\/td>/);assert.match(elements['aa-stock-summary-body'].innerHTML,/\$30/);
  rows.pop();c.updateQuoteDisplay();assert.match(elements['aa-stock-summary-body'].innerHTML,/>10<\/td>/);
  c.rows=[lot({name:'',ticker:'',qty:''})];c.updateQuoteDisplay();assert.match(elements['aa-stock-summary-body'].innerHTML,/아래에 보유 내역/);assert.equal(elements['aa-stock-summary-count'].textContent,'0개 종목');
});

test('summary escapes stock names and labels each currency',()=>{
  const {c,elements}=view([lot({name:'<img src=x onerror=alert(1)>',currency:'EUR'})]);c.updateQuoteDisplay();
  assert.doesNotMatch(elements['aa-stock-summary-body'].innerHTML,/<img/);assert.match(elements['aa-stock-summary-body'].innerHTML,/&lt;img/);
  assert.match(elements['aa-stock-summary-body'].innerHTML,/해외 · EUR/);assert.match(elements['aa-stock-summary-body'].innerHTML,/유로/);
});

const displayedNames=elements=>[...elements['aa-stock-summary-body'].innerHTML.matchAll(/class="aa-stock-detail-link"[^>]*>(.*?)<\/button><small>/g)].map(match=>match[1]);
test('summary tabs filter independently and keep Korean alphabetical order and unique-stock counts',()=>{
  const rows=[lot({name:'퍼스트솔라',ticker:'FSLR'}),lot({name:'삼성전자',ticker:'005930',region:'국내',currency:'KRW'}),
    lot(),lot({name:'레인보우로보틱스',ticker:'277810',region:'국내',currency:'KRW'}),lot({qty:'5',avg:'28.71'}),lot({name:'코그넥스',ticker:'CGNX'})];
  const before=JSON.stringify(rows),{c,elements,buttons}=view(rows);
  c.updateQuoteDisplay();
  assert.deepEqual(displayedNames(elements),['레인보우로보틱스','삼성전자','아이온큐','코그넥스','퍼스트솔라']);
  assert.equal(elements['aa-stock-summary-all'].textContent,5);assert.equal(elements['aa-stock-summary-domestic'].textContent,2);assert.equal(elements['aa-stock-summary-overseas'].textContent,3);
  elements['aa-stock-summary-scroll'].scrollTop=200;
  buttons[1].onclick();
  assert.deepEqual(displayedNames(elements),['레인보우로보틱스','삼성전자']);assert.equal(elements['aa-stock-summary-count'].textContent,'2개 종목');
  assert.equal(elements['aa-stock-summary-scroll'].scrollTop,0);assert.equal(buttons[1].attributes['aria-pressed'],'true');assert.equal(buttons[0].classList.active,false);
  buttons[2].onclick();
  assert.deepEqual(displayedNames(elements),['아이온큐','코그넥스','퍼스트솔라']);assert.equal(elements['aa-stock-summary-count'].textContent,'3개 종목');
  assert.equal(c.regionFilter,'all');assert.equal(elements['aa-count-all'].textContent,5);assert.equal(JSON.stringify(rows),before);
  c.regionFilter='국내';c.updateQuoteDisplay();
  assert.deepEqual(displayedNames(elements),['아이온큐','코그넥스','퍼스트솔라']);assert.equal(buttons[2].attributes['aria-pressed'],'true');
  buttons[0].onclick();assert.equal(displayedNames(elements).length,5);
});

test('selected summary tab persists through quotes and edits and shows an empty message when its last stock is removed',()=>{
  const {c,elements,buttons}=view([lot()]);
  buttons[1].onclick();assert.match(elements['aa-stock-summary-body'].innerHTML,/등록된 국내 종목이 없습니다/);assert.equal(elements['aa-stock-summary-count'].textContent,'0개 종목');
  c.rows.push(lot({name:'삼성전자',ticker:'005930',region:'국내',currency:'KRW'}));c.updateQuoteDisplay();
  assert.deepEqual(displayedNames(elements),['삼성전자']);assert.equal(elements['aa-stock-summary-domestic'].textContent,1);
  c.rows[1].name='가나다';c.rows[1].price='30';c.updateQuoteDisplay();assert.deepEqual(displayedNames(elements),['가나다']);
  c.rows.pop();c.updateQuoteDisplay();assert.match(elements['aa-stock-summary-body'].innerHTML,/등록된 국내 종목이 없습니다/);
  assert.equal(buttons[1].classList.active,true);assert.equal(elements['aa-stock-summary-domestic'].textContent,0);
});

test('summary links open the exact grouped purchase lots after filtering and sorting',()=>{
  const rows=[lot(),lot({name:'삼성전자',region:'국내',ticker:'005930',currency:'KRW'}),lot({ticker:'',name:' 아이 온 큐 ',qty:'5',avg:'28.71',state:'dirty'}),lot({currency:'KRW'}),lot({ticker:'OTHER',name:'다른 종목'})];
  const {c,elements,buttons,opened}=view(rows);buttons[2].onclick();
  const index=c.stockSummaryEntries.findIndex(s=>s.lots.includes(rows[2]));
  assert.match(elements['aa-stock-summary-body'].innerHTML,/aria-haspopup="dialog"/);
  elements['aa-stock-summary-body'].click({target:{closest:()=>({dataset:{stockDetail:String(index)}})}});
  assert.equal(opened[0][1],'purchases');assert.equal(opened[0][0].ticker,'IONQ');
  assert.deepEqual(Array.from(opened[0][2]),[rows[0],rows[2]]);
  opened[0][0].name='변경';assert.equal(rows[0].name,'아이온큐');
  assert.equal(c.regionFilter,'all');
  elements['aa-stock-summary-body'].click({target:{closest:()=>null}});assert.equal(opened.length,1);
});

test('same display names with distinct codes open separate purchase histories and chart symbols',()=>{
  const rows=[lot({name:'Alphabet',ticker:'GOOG'}),lot({name:'Alphabet',ticker:'GOOGL'})],{c,opened}=view(rows);
  c.renderStockSummary();
  c.stockSummaryEntries.forEach((s,i)=>{
    c.openStockSummaryDetails(i);
    assert.equal(opened[i][2].length,1);assert.equal(opened[i][0].ticker,s.lots[0].ticker);
  });
  assert.notEqual(opened[0][0].ticker,opened[1][0].ticker);
});

test('name-only purchases reuse a valid resolved chart code from their group without changing holdings',()=>{
  const rows=[lot({ticker:'',quoteSymbol:'IONQ',quoteSymbolKey:'해외||아이온큐|USD'}),lot({ticker:'',qty:'5'})];
  const {c,opened}=view(rows);const before=JSON.stringify(rows);c.renderStockSummary();c.openStockSummaryDetails(0);
  assert.equal(opened[0][0].ticker,'IONQ');assert.equal(opened[0][2].length,2);assert.equal(JSON.stringify(rows),before);
  rows[0].quoteSymbolKey='outdated';c.renderStockSummary();c.openStockSummaryDetails(0);assert.equal(opened[1][0].ticker,'');
});

test('purchase details retain individual prices, dates, notes and save state with cost fallback and safe text',()=>{
  const rows=[lot({broker:'토스',state:'saved',registeredDate:'2026-11-04 12:54:38'}),lot({broker:'키움',qty:'5',avg:'28.71',memo:'<img src=x onerror=alert(1)>',state:'dirty',quoteState:'error'})];
  const {c,elements}=view(rows),before=JSON.stringify(rows);c.purchaseHistoryLots=rows.slice();c.renderPurchaseHistory();
  const html=elements['aa-purchase-history-body'].innerHTML;
  assert.equal(elements['aa-purchase-history-count'].textContent,'2건의 구매내역');
  assert.equal((html.match(/<tr>/g)||[]).length,2);assert.match(html,/\$28\.88/);assert.match(html,/\$28\.71/);
  assert.match(html,/2026-11-04 12:54:38/);assert.match(html,/저장 전/);assert.match(html,/미저장/);
  assert.match(html,/평균단가 기준/);assert.match(html,/\(0\.00%\)/);assert.match(html,/\(-8\.48%\)/);
  assert.match(html,/&lt;img/);assert.doesNotMatch(html,/<input|<select|<img/);assert.equal(JSON.stringify(rows),before);
});

test('open purchase details refresh quotes and exclude removed lots while preserving selection',()=>{
  const rows=[lot({qty:'2',avg:'10'})],{c,elements}=view(rows);
  c.purchaseHistoryLots=rows.slice();elements['aa-history-dialog'].open=true;c.updateQuoteDisplay();
  rows[0].price='30';c.updateQuoteDisplay();assert.match(elements['aa-purchase-history-body'].innerHTML,/\$60/);
  c.rows=[];c.updateQuoteDisplay();assert.match(elements['aa-purchase-history-body'].innerHTML,/구매내역이 없습니다/);
  assert.equal(elements['aa-purchase-history-count'].textContent,'0건의 구매내역');
});

test('won toggle converts every USD amount using the displayed reference without changing holdings or returns',()=>{
  const rows=[lot({qty:'2.5',avg:'10.25',price:'12.75',exchangeRate:'999',state:'saved'}),
    lot({name:'삼성전자',ticker:'005930',region:'국내',currency:'KRW',qty:'2',avg:'100.49',price:'105.5',exchangeRate:'1'})];
  const before=JSON.stringify(rows),{c,elements,currencyButtons}=view(rows);
  c.exchangeQuote={price:1400.5,asOf:'2026-11-09T01:00:00Z',currency:'KRW'};
  c.updateQuoteDisplay();const dollars=elements['aa-stock-summary-body'].innerHTML;
  currencyButtons[0].onclick();const won=elements['aa-stock-summary-body'].innerHTML;
  assert.match(won,/>14,355원<\/td>/);assert.match(won,/>17,856원<\/td>/);
  assert.match(won,/>44,641원<\/td>/);assert.match(won,/>\+8,753원<\/span>/);
  assert.match(won,/\(\+24\.39%\)/);assert.match(dollars,/\(\+24\.39%\)/);
  assert.match(won,/국내 · KRW/);assert.match(won,/>100원<\/td>/);assert.match(won,/>106원<\/td>/);
  assert.doesNotMatch(won,/\$|\d\.\d+원/);assert.match(won,/>2\.5<\/td>/);
  assert.equal(currencyButtons[0].attributes['aria-pressed'],'true');assert.equal(currencyButtons[1].attributes['aria-pressed'],'false');
  assert.match(elements['aa-stock-summary-description'].textContent,/당일 적용환율 \$1 = 1,400\.5원/);
  assert.equal(JSON.stringify(rows),before);assert.equal(c.stockSummaryEntries.find(s=>s.lots.includes(rows[0])).currency,'USD');
  currencyButtons[1].onclick();assert.equal(elements['aa-stock-summary-body'].innerHTML,dollars);
  assert.equal(currencyButtons[1].attributes['aria-pressed'],'true');assert.equal(JSON.stringify(rows),before);
});

test('won rounding handles negative halves and suppresses signed zero',()=>{
  const {c,elements,currencyButtons}=view([lot({qty:'1',avg:'2',price:'1.5'})]);
  c.exchangeQuote={price:1,asOf:'2026-11-09T01:00:00Z'};currencyButtons[0].onclick();
  assert.match(elements['aa-stock-summary-body'].innerHTML,/>-1원<\/span>/);
  c.rows[0].price='1.6';c.updateQuoteDisplay();
  assert.match(elements['aa-stock-summary-body'].innerHTML,/class="aa-profit-value">0원<\/span>/);
  assert.doesNotMatch(elements['aa-stock-summary-body'].innerHTML,/-0원|\+0원/);
  c.rows[0].price='2.5';c.updateQuoteDisplay();
  assert.match(elements['aa-stock-summary-body'].innerHTML,/>\+1원<\/span>/);
});

test('dollar toggle converts overseas KRW holdings in all money columns and preserves domestic/native USD amounts',()=>{
  const rows=[lot({name:'뉴스케일파워',ticker:'SMR',currency:'KRW',qty:'2.5',avg:'14000',price:'12600',exchangeRate:'1',state:'saved'}),
    lot({name:'삼성전자',ticker:'005930',region:'국내',currency:'KRW',qty:'2',avg:'14000',price:'12600',exchangeRate:'1'}),
    lot({name:'아이온큐',ticker:'IONQ',qty:'1',avg:'10',price:'12'})];
  const before=JSON.stringify(rows),{c,elements,currencyButtons,opened}=view(rows);
  c.exchangeQuote={price:1400,asOf:'2026-11-12T01:00:00Z',currency:'KRW'};
  c.updateQuoteDisplay();
  const html=elements['aa-stock-summary-body'].innerHTML;
  const smr=html.match(/<tr><th[^>]*><button[^>]*>뉴스케일파워[\s\S]*?<\/tr>/)[0];
  assert.match(smr,/해외 · USD/);assert.match(smr,/>\$10<\/td>/);assert.match(smr,/>\$9<\/td>/);
  assert.match(smr,/>\$22\.5<\/td>/);assert.match(smr,/>-\$2\.5<\/span>/);assert.match(smr,/\(-10\.00%\)/);
  assert.doesNotMatch(smr,/원/);assert.match(html,/국내 · KRW/);assert.match(html,/>12,600원<\/td>/);
  assert.match(html,/>\$12<\/td>/);assert.match(elements['aa-stock-summary-description'].textContent,/달러로 환산/);
  currencyButtons[0].onclick();
  const won=elements['aa-stock-summary-body'].innerHTML;
  assert.match(won,/>14,000원<\/td>/);assert.match(won,/>31,500원<\/td>/);assert.match(won,/>-3,500원<\/span>/);
  currencyButtons[1].onclick();assert.equal(elements['aa-stock-summary-body'].innerHTML,html);
  c.openStockSummaryDetails(c.stockSummaryEntries.findIndex(s=>s.name==='뉴스케일파워'));
  assert.equal(opened[0][0].currency,'KRW');assert.deepEqual(Array.from(opened[0][2]),[rows[0]]);
  assert.equal(JSON.stringify(rows),before);
});

test('default dollar view waits for valid FX then updates KRW holdings without changing the selected currency',()=>{
  const rows=[lot({currency:'KRW',qty:'2',avg:'14000',price:'12600',exchangeRate:'1'})];
  const {c,elements,currencyButtons}=view(rows),before=JSON.stringify(rows);
  for(const price of [null,0,-1,NaN,Infinity]){
    c.exchangeQuote=price===null?null:{price,asOf:'2026-11-12T01:00:00Z'};c.updateQuoteDisplay();
    assert.match(elements['aa-stock-summary-body'].innerHTML,/해외 · USD/);
    assert.doesNotMatch(elements['aa-stock-summary-body'].innerHTML,/\$|\d원|NaN|Infinity/);
    assert.match(elements['aa-stock-summary-description'].textContent,/달러 환산을 위한 환율 미확인/);
  }
  c.exchangePromise=Promise.resolve();c.updateQuoteDisplay();
  assert.match(elements['aa-stock-summary-description'].textContent,/환율 조회 중/);
  c.exchangePromise=null;c.exchangeQuote={price:1400,asOf:'2026-11-12T01:00:00Z'};c.updateQuoteDisplay();
  assert.match(elements['aa-stock-summary-body'].innerHTML,/>\$18<\/td>/);
  c.exchangeQuote={price:1500,asOf:'2026-11-12T01:01:00Z'};c.updateQuoteDisplay();
  assert.match(elements['aa-stock-summary-body'].innerHTML,/>\$16\.8<\/td>/);
  c.exchangeError='offline';c.updateQuoteDisplay();
  assert.match(elements['aa-stock-summary-description'].textContent,/마지막 조회값 적용/);
  assert.equal(currencyButtons[1].attributes['aria-pressed'],'true');assert.equal(JSON.stringify(rows),before);
});

test('missing FX stays unknown until a valid reference arrives and keeps the selected currency through updates',()=>{
  const {c,elements,currencyButtons}=view([lot({qty:'1',avg:'10',price:'12'})]);
  currencyButtons[0].onclick();
  assert.match(elements['aa-stock-summary-description'].textContent,/환율 미확인/);
  assert.doesNotMatch(elements['aa-stock-summary-body'].innerHTML,/\$|\d원|NaN|Infinity/);
  for(const price of [0,-1,NaN,Infinity]){
    c.exchangeQuote={price,asOf:'2026-11-09T01:00:00Z'};c.updateQuoteDisplay();
    assert.doesNotMatch(elements['aa-stock-summary-body'].innerHTML,/\d원|NaN|Infinity/);
  }
  c.exchangeQuote={price:1400,asOf:'2026-11-09T01:00:00Z'};c.updateQuoteDisplay();
  assert.match(elements['aa-stock-summary-body'].innerHTML,/>16,800원<\/td>/);
  c.exchangeQuote={price:1500,asOf:'2026-11-09T01:01:00Z'};c.rows[0].price='13';c.updateQuoteDisplay();
  assert.match(elements['aa-stock-summary-body'].innerHTML,/>19,500원<\/td>/);
  assert.equal(currencyButtons[0].attributes['aria-pressed'],'true');
  c.exchangeError='offline';c.updateQuoteDisplay();
  assert.match(elements['aa-stock-summary-description'].textContent,/마지막 조회값 적용/);
  assert.match(elements['aa-stock-summary-body'].innerHTML,/>19,500원<\/td>/);
});

test('currency toggle preserves regional filters, native non-USD currencies and exact detail lots',()=>{
  const rows=[lot(),lot({qty:'5',avg:'29'}),lot({currency:'EUR',ticker:'EURO',name:'유럽 종목'}),
    lot({region:'국내',currency:'KRW',ticker:'005930',name:'삼성전자'})];
  const {c,elements,buttons,currencyButtons,opened}=view(rows);
  c.exchangeQuote={price:1400,asOf:'2026-11-09T01:00:00Z'};
  buttons[2].onclick();elements['aa-stock-summary-scroll'].scrollTop=120;currencyButtons[0].onclick();
  assert.equal(c.stockSummaryFilter,'해외');assert.equal(elements['aa-stock-summary-scroll'].scrollTop,120);
  assert.match(elements['aa-stock-summary-body'].innerHTML,/해외 · EUR/);assert.match(elements['aa-stock-summary-body'].innerHTML,/유로/);
  assert.doesNotMatch(elements['aa-stock-summary-body'].innerHTML,/삼성전자/);
  c.openStockSummaryDetails(c.stockSummaryEntries.findIndex(s=>s.currency==='USD'));
  assert.deepEqual(Array.from(opened[0][2]),rows.slice(0,2));assert.equal(opened[0][0].currency,'USD');
  buttons[1].onclick();assert.match(elements['aa-stock-summary-body'].innerHTML,/삼성전자/);
  assert.equal(currencyButtons[0].attributes['aria-pressed'],'true');
});

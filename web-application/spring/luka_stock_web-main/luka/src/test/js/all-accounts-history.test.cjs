const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');
const source = fs.readFileSync(path.join(__dirname, '../../main/webapp/resources/js/page/all-accounts.js'), 'utf8');
function setup(fetch) {
  function viewButton(){return {attributes:{},setAttribute(name,value){this.attributes[name]=value;}};}
  const elements = {
    'aa-history-content': {innerHTML:'', textContent:''},
    'aa-history-tabs': {hidden:false,children:[],insertBefore(child,before){
      const current=this.children.indexOf(child);if(current!==-1)this.children.splice(current,1);
      this.children.splice(before==null?this.children.length:this.children.indexOf(before),0,child);
    }},
    'aa-history-quantity': {checked:true},
    'aa-history-price': {checked:true},
    'aa-history-price-status': {textContent:''},
    'aa-history-price-retry': {hidden:true},
    'aa-quantity-title': {textContent:''},
    'aa-history-quantity-options': {hidden:false},
    'aa-history-quantity-view': viewButton(),
    'aa-history-purchases-view': viewButton(),
    'aa-history-chart-view': viewButton(),
    'aa-purchase-history': {hidden:true},
    'aa-history-dialog': {scrollTop:100,classList:{toggle(){}},events:{},
      addEventListener(type,handler){this.events[type]=handler;},close(){this.open=false;this.events.close?.();}},
    'aa-quantity-history': {hidden:false},
    'aa-market-history': {hidden:false},
    'aa-history-empty': {hidden:true},
  };
  elements['aa-history-tabs'].children=['aa-history-purchases-view','aa-history-quantity-view','aa-history-chart-view'].map(id=>elements[id]);
  const ctx = vm.createContext({fetch, elements});
  vm.runInContext(`
    var historyCache=new Map(),snapshotApi='/snapshots',historyPoints=[],historySnapshots=[],historyRequest=0,marketStock=null,rows=[],historyView='quantity',historyMarketFirst=false,historyQuantityStarted=true,purchaseHistoryLots=null,api='/api/stock-accounts/holdings';
    var purchaseRenders=0;function renderPurchaseHistory(){purchaseRenders++;}
    var historyPrices=[],historyPriceCurrency='',historyPriceSource='',historyPriceError='',historyPriceLoading=false,historyPriceRequest=0,historyWindow=null,historyLoading=false,historyError='',historyTooltipPoint=null;
    function $(id){return elements[id];}
    function n(v){return Number(v)||0;}
    function money(v){return String(Math.round(v))+'원';}
    function esc(v){return String(v).replace(/[&<>\"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
    async function jsonResponse(res){return res.json();}
    ${source.slice(source.indexOf('  function qtyText('), source.indexOf('  function meta('))}
    ${source.slice(source.indexOf('  function historyPoint('), source.indexOf('  async function openHistory('))}
  `, ctx);
  ctx.historyWindow=ctx.snapshotHistoryWindow([{snapshotAt:'2026-10-21 09:00:00'}],Date.parse('2026-11-03T00:00:00Z'));
  return {ctx, elements};
}
const stock = {ticker:'IONQ',name:'아이온큐',region:'해외'};
function popup(fetch) {
  const {ctx,elements}=setup(fetch);
  let mounted=false,mountCalls=0;
  for(const id of ['aa-history-title','aa-market-symbol','aa-market-symbol-settings','aa-history-description'])elements[id]={};
  elements['aa-market-ranges']={querySelectorAll:()=>[]};
  elements['aa-market-widget']={hasChildNodes:()=>mounted};
  elements['aa-purchase-history-body']={replaceChildren(){}};
  elements['aa-history-dialog'].showModal=function(){this.open=true;};
  ctx.clearMarketWidget=()=>{mounted=false;};ctx.mountMarketWidget=()=>{mounted=true;mountCalls++;};
  ctx.historyRequest=0;ctx.historySnapshots=[{snapshotId:1,snapshotAt:'2026-11-01 09:00:00'}];ctx.pageDiv='REAL';
  vm.runInContext(source.slice(source.indexOf('  async function openHistory('),source.indexOf('  initProfitInfo($("aa-compare-view"))')),ctx);
  const closeStart=source.indexOf('  $("aa-history-dialog").addEventListener("close",');
  vm.runInContext(source.slice(closeStart,source.indexOf('\n',closeStart)),ctx);
  return {ctx,elements,mounted:()=>mounted,mountCalls:()=>mountCalls};
}

test('opening and reopening a snapshot chart selects both series and automatically fetches prices', async () => {
  const requests=[];
  const {ctx,elements}=popup(async url=>{
    requests.push(url);
    return {ok:true,json:async()=>url.includes('/stock-prices/history')?{currency:'USD',prices:[{date:'2026-11-02',close:30}]}:{snapshotAt:'2026-11-01 09:00:00',lines:[line()]}};
  });
  for(let i=0;i<2;i++){
    elements['aa-history-quantity'].checked=false;elements['aa-history-price'].checked=false;
    await ctx.openHistory(stock);
    assert.equal(elements['aa-history-dialog'].open,true);
    assert.equal(elements['aa-history-quantity'].checked,true);assert.equal(elements['aa-history-price'].checked,true);
    assert.equal(ctx.historyView,'quantity');assert.equal(ctx.historyPrices[0].close,30);
    assert.match(elements['aa-history-content'].innerHTML,/주식가격 USD/);
  }
  assert.equal(requests.filter(url=>url.includes('/stock-prices/history')).length,2);
  assert.ok(requests.some(url=>url.includes('symbol=IONQ&market=OVERSEAS&from=2026-11-01')));
});

test('grid entry shows the market tab first with quantity available and defers its data requests', async () => {
  const requests=[];
  const {ctx,elements,mounted}=popup(async url=>{requests.push(url);throw new Error('Snapshots unavailable');});
  await ctx.openHistory({...stock,ticker:'AAPL',name:'애플'},'market');
  assert.equal(elements['aa-history-dialog'].open,true);assert.equal(mounted(),true);
  assert.equal(ctx.marketSymbol,'AAPL');assert.equal(ctx.historyView,'market');
  assert.equal(elements['aa-quantity-history'].hidden,true);assert.equal(elements['aa-market-history'].hidden,false);
  assert.equal(elements['aa-history-tabs'].hidden,false);assert.equal(elements['aa-history-quantity-view'].hidden,false);
  assert.equal(elements['aa-history-chart-view'].textContent,'차트');
  assert.equal(elements['aa-history-tabs'].children.indexOf(elements['aa-history-chart-view'])+1,elements['aa-history-tabs'].children.indexOf(elements['aa-history-quantity-view']));
  assert.equal(elements['aa-history-chart-view'].attributes['aria-pressed'],'true');
  assert.equal(elements['aa-history-quantity-view'].attributes['aria-pressed'],'false');
  assert.equal(elements['aa-history-title'].textContent,'애플 · 주가 차트');
  assert.equal(requests.length,0);assert.equal(ctx.historyLoading,false);
});

test('first grid quantity selection fetches the current account snapshots and renders their complete history',async()=>{
  const requests=[],headers=[{snapshotId:2,snapshotAt:'2026-11-02 10:00:00'},{snapshotId:1,snapshotAt:'2026-11-01 09:00:00'}];
  const {ctx,elements}=popup(async url=>{
    requests.push(url);
    if(url==='/snapshots?div=REAL')return {ok:true,json:async()=>headers};
    if(url.includes('/stock-prices/history'))return {ok:true,json:async()=>({currency:'USD',prices:[{date:'2026-11-02',close:32.62}]})};
    if(url==='/snapshots/1')return {ok:true,json:async()=>({...headers[1],lines:[line({quantity:30}),line({quantity:5}),line({stockName:'다른 종목',shortCode:'OTHER',quantity:100})]})};
    if(url==='/snapshots/2')return {ok:true,json:async()=>({...headers[0],lines:[line({quantity:38})]})};
    throw new Error('Unexpected request '+url);
  });
  ctx.historySnapshots=[];
  await ctx.openHistory(stock,'market');assert.equal(requests.length,0);
  await ctx.setHistoryView('quantity');
  assert.equal(ctx.historyView,'quantity');assert.equal(ctx.historyLoading,false);
  assert.equal(elements['aa-history-quantity-options'].hidden,false);
  assert.equal(elements['aa-quantity-history'].hidden,false);assert.equal(elements['aa-market-history'].hidden,true);
  assert.equal(elements['aa-history-quantity-view'].attributes['aria-pressed'],'true');
  assert.deepEqual(Array.from(ctx.historyPoints,p=>p.qty),[35,38]);
  assert.equal(ctx.historyWindow.from,'2026-11-01');
  assert.match(elements['aa-history-content'].innerHTML,/35주/);assert.match(elements['aa-history-content'].innerHTML,/38주/);
  assert.match(elements['aa-history-content'].innerHTML,/주식가격 USD/);
  assert.ok(requests.includes('/api/stock-prices/history?symbol=IONQ&market=OVERSEAS&from=2026-11-01'));
  assert.equal(requests.filter(url=>url==='/snapshots?div=REAL').length,1);
});

test('grid tabs reuse loaded quantities, price data, chart widget and checkbox selections',async()=>{
  const requests=[],{ctx,elements,mountCalls}=popup(async url=>{
    requests.push(url);
    return {ok:true,json:async()=>url==='/snapshots?div=REAL'?[{snapshotId:1,snapshotAt:'2026-11-01 09:00:00'}]:
      url.includes('/stock-prices/history')?{currency:'USD',prices:[{date:'2026-11-02',close:30}]}:
      {snapshotAt:'2026-11-01 09:00:00',lines:[line()]}};
  });
  await ctx.openHistory(stock,'market');await ctx.setHistoryView('quantity');
  const points=ctx.historyPoints,prices=ctx.historyPrices,count=requests.length;
  elements['aa-history-price'].checked=false;ctx.updateHistoryVisibility();
  for(let i=0;i<2;i++){await ctx.setHistoryView('market');await ctx.setHistoryView('quantity');}
  assert.equal(ctx.historyPoints,points);assert.equal(ctx.historyPrices,prices);assert.equal(requests.length,count);
  assert.equal(mountCalls(),1);assert.equal(elements['aa-history-price'].checked,false);
  assert.equal(elements['aa-history-quantity'].checked,true);
  assert.match(elements['aa-history-content'].innerHTML,/10주/);
  assert.ok(!elements['aa-history-content'].innerHTML.includes('stroke="#b45309"'));
});

test('repeated quantity selections while snapshots are pending perform only one load',async()=>{
  let release;const requests=[];
  const {ctx}=popup(url=>{
    requests.push(url);
    if(url==='/snapshots?div=REAL')return new Promise(resolve=>release=resolve);
    return Promise.resolve({ok:true,json:async()=>url.includes('/stock-prices/history')?{currency:'USD',prices:[]}:
      {snapshotAt:'2026-11-01 09:00:00',lines:[line()]}});
  });
  await ctx.openHistory(stock,'market');const pending=ctx.setHistoryView('quantity');
  for(let i=0;i<3;i++){ctx.setHistoryView('market');ctx.setHistoryView('quantity');}
  assert.equal(ctx.historyLoading,true);assert.deepEqual(requests,['/snapshots?div=REAL']);
  release({ok:true,json:async()=>[{snapshotId:1,snapshotAt:'2026-11-01 09:00:00'}]});await pending;
  assert.equal(ctx.historyLoading,false);assert.equal(ctx.historyPoints[0].qty,10);
  assert.equal(requests.filter(url=>url==='/snapshots/1').length,1);
  assert.equal(requests.filter(url=>url.includes('/stock-prices/history')).length,1);
});

test('closing the popup ignores a delayed snapshot list before it can fetch details or prices',async()=>{
  let release;const requests=[];
  const {ctx,elements}=popup(url=>{requests.push(url);return new Promise(resolve=>release=resolve);});
  await ctx.openHistory(stock,'market');const pending=ctx.setHistoryView('quantity');
  elements['aa-history-dialog'].close();
  const before=elements['aa-history-content'].innerHTML;
  release({ok:true,json:async()=>[{snapshotId:1,snapshotAt:'2026-11-01 09:00:00'}]});await pending;
  assert.deepEqual(requests,['/snapshots?div=REAL']);
  assert.equal(elements['aa-history-dialog'].open,false);assert.equal(ctx.marketStock,null);
  assert.equal(ctx.historyPoints.length,0);assert.equal(elements['aa-history-content'].innerHTML,before);
});

test('a delayed snapshot list for the previous stock cannot overwrite the current quantity chart',async()=>{
  let release;const requests=[];let lists=0;
  const apple={ticker:'AAPL',name:'애플',region:'해외'};
  const {ctx,elements}=popup(url=>{
    requests.push(url);
    if(url==='/snapshots?div=REAL'){
      if(++lists===1)return new Promise(resolve=>release=resolve);
      return Promise.resolve({ok:true,json:async()=>[{snapshotId:2,snapshotAt:'2026-11-02 10:00:00'}]});
    }
    return Promise.resolve({ok:true,json:async()=>url.includes('/stock-prices/history')?{currency:'USD',prices:[{date:'2026-11-02',close:200}]}:
      {snapshotAt:'2026-11-02 10:00:00',lines:[line({shortCode:'AAPL',stockName:'애플',quantity:50})]}});
  });
  await ctx.openHistory(stock,'market');const stale=ctx.setHistoryView('quantity');
  await ctx.openHistory(apple,'market');await ctx.setHistoryView('quantity');
  const before=elements['aa-history-content'].innerHTML;
  release({ok:true,json:async()=>[{snapshotId:1,snapshotAt:'2026-11-01 09:00:00'}]});await stale;
  assert.equal(ctx.marketStock,apple);assert.equal(ctx.historyPoints[0].qty,50);assert.equal(ctx.historyPrices[0].close,200);
  assert.equal(elements['aa-history-content'].innerHTML,before);assert.ok(!requests.includes('/snapshots/1'));
  assert.equal(requests.filter(url=>url.includes('/stock-prices/history')).length,1);
});

test('a failed snapshot list remains visible as an error and quantity selection can retry it',async()=>{
  let lists=0;const requests=[];
  const {ctx,elements}=popup(async url=>{
    requests.push(url);
    if(url==='/snapshots?div=REAL')return ++lists===1?{ok:false,json:async()=>({message:'스냅샷 목록 연결 실패'})}:
      {ok:true,json:async()=>[{snapshotId:1,snapshotAt:'2026-11-01 09:00:00'}]};
    return {ok:true,json:async()=>url.includes('/stock-prices/history')?{currency:'USD',prices:[]}:
      {snapshotAt:'2026-11-01 09:00:00',lines:[line()]}};
  });
  await ctx.openHistory(stock,'market');await ctx.setHistoryView('quantity');
  assert.equal(ctx.historyLoading,false);assert.equal(ctx.historyQuantityStarted,false);
  assert.match(elements['aa-history-price-status'].textContent,/스냅샷 목록 연결 실패/);
  assert.deepEqual(requests,['/snapshots?div=REAL']);
  await ctx.setHistoryView('market');await ctx.setHistoryView('quantity');
  assert.equal(lists,2);assert.equal(ctx.historyQuantityStarted,true);assert.equal(ctx.historyError,'');
  assert.match(elements['aa-history-content'].innerHTML,/10주/);
});

test('an empty snapshot list renders an honest empty quantity chart and uses an unfiltered URL for integrated accounts',async()=>{
  const requests=[],{ctx,elements}=popup(async url=>{
    requests.push(url);return {ok:true,json:async()=>url==='/snapshots'?[]:{currency:'USD',prices:[]}};
  });
  ctx.pageDiv='';ctx.historySnapshots=[];
  await ctx.openHistory(stock,'market');await ctx.setHistoryView('quantity');
  assert.equal(requests[0],'/snapshots');assert.equal(ctx.historyPoints.length,0);assert.equal(ctx.historyLoading,false);
  assert.match(elements['aa-history-content'].innerHTML,/보유 수량을 확인할 스냅샷이 없습니다/);
  assert.ok(!elements['aa-history-content'].innerHTML.includes('NaN'));
  const count=requests.length;await ctx.setHistoryView('market');await ctx.setHistoryView('quantity');
  assert.equal(requests.length,count);
});

test('summary details open purchases first and mount the correct chart only when its tab is selected', async()=>{
  const requests=[],{ctx,elements,mounted}=popup(async url=>{requests.push(url);throw new Error('Should not request snapshots');});
  const lots=[{qty:'30',avg:'28.88'},{qty:'5',avg:'28.71'}];
  await ctx.openHistory(stock,'purchases',lots);
  assert.equal(ctx.historyView,'purchases');assert.equal(ctx.purchaseHistoryLots,lots);assert.equal(ctx.purchaseRenders,1);
  assert.equal(elements['aa-history-dialog'].open,true);assert.equal(elements['aa-purchase-history'].hidden,false);
  assert.equal(elements['aa-history-purchases-view'].hidden,false);assert.equal(elements['aa-history-quantity-view'].hidden,true);
  assert.equal(elements['aa-history-tabs'].hidden,false);assert.equal(elements['aa-history-quantity-options'].hidden,true);
  assert.equal(elements['aa-history-title'].textContent,'아이온큐 · 종목 상세');assert.equal(mounted(),false);
  ctx.setHistoryView('market');assert.equal(mounted(),true);assert.equal(ctx.marketSymbol,'IONQ');
  assert.equal(elements['aa-purchase-history'].hidden,true);assert.equal(elements['aa-market-history'].hidden,false);
  ctx.setHistoryView('purchases');assert.equal(ctx.purchaseRenders,2);assert.equal(ctx.purchaseHistoryLots,lots);
  assert.equal(elements['aa-history-purchases-view'].attributes['aria-pressed'],'true');
  assert.equal(elements['aa-market-history'].hidden,true);assert.equal(requests.length,0);
  await ctx.openHistory({name:'삼성전자',ticker:'005930',region:'국내'},'purchases',[{qty:'1'}]);
  assert.equal(mounted(),false);ctx.setHistoryView('market');assert.equal(ctx.marketSymbol,'KRX:005930');
});

test('purchase details do not leak into existing grid or snapshot chart entry points',async()=>{
  const {ctx,elements}=popup(async()=>({ok:true,json:async()=>({currency:'USD',prices:[],lines:[]})}));
  await ctx.openHistory(stock,'purchases',[{qty:'1'}]);await ctx.openHistory(stock,'market');
  assert.equal(ctx.purchaseHistoryLots,null);assert.equal(elements['aa-purchase-history'].hidden,true);
  assert.equal(elements['aa-history-tabs'].hidden,false);assert.equal(elements['aa-history-purchases-view'].hidden,true);
  await ctx.openHistory(stock,'purchases',[{qty:'2'}]);await ctx.openHistory(stock);
  assert.equal(ctx.purchaseHistoryLots,null);assert.equal(elements['aa-history-tabs'].hidden,false);
  assert.equal(elements['aa-history-quantity-view'].hidden,false);assert.equal(elements['aa-history-purchases-view'].hidden,true);
  assert.equal(ctx.historyView,'quantity');
});

test('a slow price request does not delay the available holding quantity history', async () => {
  let release;
  const {ctx,elements}=popup(async url=>{
    if(url.includes('/stock-prices/history'))return new Promise(resolve=>release=resolve);
    return {ok:true,json:async()=>({snapshotAt:'2026-11-01 09:00:00',lines:[line()]})};
  });
  await ctx.openHistory(stock);
  assert.equal(ctx.historyLoading,false);assert.equal(ctx.historyPriceLoading,true);
  assert.match(elements['aa-history-content'].innerHTML,/10주/);
  release({ok:true,json:async()=>({currency:'USD',prices:[{date:'2026-11-02',close:30}]})});
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(ctx.historyPriceLoading,false);assert.equal(ctx.historyPrices[0].close,30);
});

test('snapshot entry restores its original tab order and default series after a grid popup', async () => {
  const {ctx,elements}=popup(async()=>({ok:true,json:async()=>({currency:'USD',prices:[],lines:[]})}));
  await ctx.openHistory(stock,'market');
  await ctx.openHistory(stock);
  assert.equal(elements['aa-history-tabs'].hidden,false);
  assert.equal(elements['aa-history-title'].textContent,'아이온큐 · 주가 / 보유 수량');
  assert.equal(ctx.historyView,'quantity');
  assert.equal(elements['aa-history-chart-view'].textContent,'차트');
  assert.equal(elements['aa-history-tabs'].children.indexOf(elements['aa-history-quantity-view'])+1,elements['aa-history-tabs'].children.indexOf(elements['aa-history-chart-view']));
  assert.equal(elements['aa-history-quantity'].checked,true);assert.equal(elements['aa-history-price'].checked,true);
});
function line(overrides = {}) {
  return {shortCode:'IONQ',stockName:'아이온큐',marketScope:'OVERSEAS',quantity:10,currentPrice:20,currencyCode:'USD',exchangeRate:1400,...overrides};
}
test('snapshot quantity sums matching accounts by stock name or code', () => {
  const {ctx} = setup();
  const p = ctx.historyPoint({snapshotAt:'2026-11-01 09:00:00',lines:[line(),line({shortCode:'DIFFERENT',quantity:30,currentPrice:40}),line({shortCode:'OTHER',stockName:'다른 종목',quantity:100})]},stock);
  assert.equal(p.qty,40);
  assert.equal(p.price,undefined);
  assert.equal(p.date,'2026-11-01 09:00:00');
});
test('missing positions show zero quantity without inventing historical prices', () => {
  const {ctx} = setup();
  const p = ctx.historyPoint({lines:[]},stock);
  assert.equal(p.qty,0);
  assert.equal(p.price,undefined);
});
test('snapshot window starts at the oldest snapshot without a two-week or one-month cutoff', () => {
  const {ctx}=setup();
  const range=ctx.snapshotHistoryWindow([
    {snapshotAt:'2026-10-20 10:00:00'},
    {snapshotAt:'2024-12-31 15:00:00'},
    {snapshotAt:'2026-10-19 09:00:00'},
  ],Date.parse('2026-11-03T00:00:00Z'));
  assert.equal(range.from,'2024-12-31');
  assert.equal(range.to,'2026-11-03');
  assert.equal(range.dates[0],'2024-12-31');
  assert.equal(range.dates.at(-1),'2026-11-03');
  assert.ok(range.dates.length>365);
});
test('snapshot timeline carries known levels, retains intraday changes, and leaves missing prices empty', () => {
  const {ctx}=setup();
  const range=ctx.snapshotHistoryWindow([{snapshotAt:'2026-10-19 09:00:00'}],Date.parse('2026-11-03T00:00:00Z'));
  const timeline=ctx.snapshotHistoryTimeline([
    {date:'2026-10-19 09:00:00',qty:340},
    {date:'2026-10-19 10:00:00',qty:0},
    {date:'2026-10-19 12:00:00',qty:514},
    {date:'2026-10-20 09:00:00',qty:340},
    {date:'2026-11-04 12:00:00',qty:999},
  ],[{date:'2026-10-19',close:20},{date:'2026-10-20',close:22}],range);
  assert.equal(timeline[0].date,'2026-10-19 09:00:00');
  assert.equal(timeline[0].qty,340);
  assert.deepEqual(Array.from(timeline.filter(p=>p.date.includes(' ')),p=>p.qty),[340,0,514,340]);
  assert.equal(timeline.find(p=>p.date==='2026-10-19').qty,514);
  assert.equal(timeline.at(-1).qty,340);
  assert.equal(timeline.find(p=>p.date==='2026-10-21').price,null);
  assert.equal(timeline.find(p=>p.date==='2026-10-19').price,20);
});
test('window uses Korea date and handles empty, future-only and same-day snapshots', () => {
  const {ctx}=setup();
  assert.equal(ctx.snapshotHistoryWindow([],Date.parse('2026-11-02T16:00:00Z')).to,'2026-11-03');
  assert.equal(ctx.snapshotHistoryWindow([],Date.parse('2026-11-02T14:59:00Z')).to,'2026-11-02');
  const empty=ctx.snapshotHistoryWindow([{snapshotAt:'2026-11-04 09:00:00'},{snapshotAt:'invalid'}],Date.parse('2026-11-03T00:00:00Z'));
  assert.equal(empty.from,'2026-11-03');
  assert.equal(empty.dates.length,1);
  ctx.historyWindow=empty;ctx.historyPoints=[];ctx.renderHistory();
  assert.ok(!ctx.elements['aa-history-content'].innerHTML.includes('NaN'));
});
test('long histories and same-day snapshots render without overlapping date labels or invalid coordinates', () => {
  const {ctx,elements}=setup();
  for(const points of [
    [{date:'2024-12-31 09:00:00',qty:10},{date:'2026-11-03 09:00:00',qty:20}],
    [{date:'2026-11-03 09:00:00',qty:10},{date:'2026-11-03 10:00:00',qty:20}],
  ]) {
    ctx.historyPoints=points;
    ctx.historyWindow=ctx.snapshotHistoryWindow(points,Date.parse('2026-11-03T00:00:00Z'));
    ctx.renderHistory();
    const html=elements['aa-history-content'].innerHTML;
    assert.ok(!html.includes('NaN'));
    assert.ok(!html.includes('Infinity'));
    assert.ok((html.match(/y="244"/g)||[]).length<=6);
    assert.ok(html.includes('10주'));
    assert.ok(html.includes('20주'));
  }
});
test('quantity and stock-price checkboxes independently control series and axes on the same timeline', () => {
  const {ctx,elements} = setup();
  ctx.historyPoints=[{date:'2026-10-20 09:00:00',qty:10},{date:'2026-11-03 09:00:00',qty:12}];
  ctx.historyPrices=[{date:'2026-10-21',close:20},{date:'2026-11-03',close:23}];
  ctx.historyPriceCurrency='USD';
  for (const qty of [true,false]) for (const price of [true,false]) {
    elements['aa-history-quantity'].checked=qty;
    elements['aa-history-price'].checked=price;
    ctx.renderHistory();
    if(!qty&&!price){assert.ok(elements['aa-history-content'].textContent.includes('선택'));continue;}
    const html=elements['aa-history-content'].innerHTML;
    assert.equal(html.includes('stroke="#2563eb"'),qty);
    assert.equal(html.includes('stroke="#b45309"'),price);
    assert.equal(html.includes('<th>보유 주식 수</th>'),qty);
    assert.equal(html.includes('<th>주식가격 USD</th>'),price);
    assert.ok(!html.includes('NaN'));
    assert.ok(html.includes('2026-10-21 ~ 2026-11-03'));
    if(qty)assert.ok(html.includes(' H '));
    if(price)assert.ok(html.includes(' L '));
  }
});
test('text view switches keep snapshot-period selections and full-history chart separate', () => {
  const {ctx,elements} = setup();
  for (const qty of [true,false]) for (const price of [true,false]) for(const market of [true,false]) {
    elements['aa-history-quantity'].checked=qty;
    elements['aa-history-price'].checked=price;
    ctx.setHistoryView(market?'market':'quantity');
    assert.equal(elements['aa-quantity-history'].hidden,market||(!qty&&!price));
    assert.equal(elements['aa-market-history'].hidden,!market);
    assert.equal(elements['aa-history-empty'].hidden,qty||price||market);
    assert.equal(elements['aa-history-quantity-options'].hidden,market);
    assert.equal(elements['aa-history-chart-view'].attributes['aria-pressed'],String(market));
    assert.equal(elements['aa-history-quantity-view'].attributes['aria-pressed'],String(!market));
    assert.equal(elements['aa-history-dialog'].scrollTop,0);
  }
});
test('graph points expose date, series label, share precision and price currency for tooltips', () => {
  const {ctx,elements}=setup();
  ctx.historyPoints=[{date:'2026-10-21 09:00:00',qty:2.0917}];
  ctx.historyPrices=[{date:'2026-10-21',close:1234.56}];
  ctx.historyPriceCurrency='USD';
  ctx.renderHistory();
  const html=elements['aa-history-content'].innerHTML;
  assert.ok(html.includes('data-history-date="2026-10-21 09:00:00"'));
  assert.ok(html.includes('data-history-value="보유 주식 수 2.0917주"'));
  assert.ok(html.includes('data-history-value="주식가격 1,234.56 USD"'));
  assert.ok(html.includes('class="aa-history-hit"'));
  assert.ok(html.includes('tabindex="0"'));
  assert.ok(html.includes('role="tooltip" hidden'));
});
test('tooltip anchors stay inside the plot, switch values, and clear on hide or redraw', () => {
  const {ctx,elements}=setup();
  const date={textContent:''},value={textContent:''};
  const tooltip={hidden:true,dataset:{},style:{},offsetWidth:160,offsetHeight:56,querySelector:selector=>selector==='strong'?value:date};
  elements['aa-history-tooltip']=tooltip;
  const graph={clientWidth:320,clientHeight:180,getBoundingClientRect:()=>({left:100,top:50})};
  function point(rect,data) {
    return {dataset:data,attributes:{},closest:()=>graph,getBoundingClientRect:()=>rect,
      setAttribute(name,v){this.attributes[name]=v;},removeAttribute(name){delete this.attributes[name];}};
  }
  const first=point({left:100,right:116,top:50,bottom:66},{historyDate:'2026-10-21 09:00:00',historyValue:'보유 주식 수 2.0917주',historyKind:'qty'});
  ctx.showHistoryTooltip(first);
  assert.equal(tooltip.hidden,false);
  assert.equal(tooltip.style.left,'8px');
  assert.equal(tooltip.style.top,'26px');
  assert.equal(value.textContent,'보유 주식 수 2.0917주');
  const last=point({left:404,right:420,top:190,bottom:206},{historyDate:'2026-11-03',historyValue:'주식가격 123.45 USD',historyKind:'price'});
  ctx.showHistoryTooltip(last);
  assert.equal(first.attributes['aria-describedby'],undefined);
  assert.equal(tooltip.style.left,'152px');
  assert.equal(tooltip.dataset.kind,'price');
  assert.equal(date.textContent,'2026-11-03');
  assert.equal(value.textContent,'주식가격 123.45 USD');
  ctx.hideHistoryTooltip();
  assert.equal(tooltip.hidden,true);
  assert.equal(last.attributes['aria-describedby'],undefined);
  ctx.showHistoryTooltip(first);
  ctx.renderHistory();
  assert.equal(tooltip.hidden,true);
  assert.equal(first.attributes['aria-describedby'],undefined);
});
test('real daily quote request uses the public symbol and keeps account data local', async () => {
  let url;
  const {ctx}=setup(async request=>{
    url=request;
    return {ok:true,json:async()=>({currency:'USD',prices:[{date:'2026-11-02',close:300}]})};
  });
  await ctx.loadHistoryPrices({ticker:'TSM',name:'TSMC(ADR)',region:'해외'});
  assert.equal(url,'/api/stock-prices/history?symbol=TSM&market=OVERSEAS&from=2026-10-21');
  assert.equal(ctx.historyPriceCurrency,'USD');
  assert.equal(ctx.historyPrices[0].close,300);
});
test('quote failure leaves quantity chart visible and offers retry without making up prices', async () => {
  const {ctx,elements}=setup(async()=>({ok:false,json:async()=>({message:'시세 연결 실패'})}));
  ctx.historyPoints=[{date:'2026-10-20 09:00:00',qty:10}];
  await ctx.loadHistoryPrices(stock);
  assert.equal(ctx.historyPrices.length,0);
  assert.equal(elements['aa-history-price-retry'].hidden,false);
  assert.ok(elements['aa-history-price-status'].textContent.includes('시세 연결 실패'));
  assert.ok(elements['aa-history-content'].innerHTML.includes('10주'));
});
test('late quotes from a previous popup do not overwrite a new symbol', async () => {
  const waiting=[];
  const {ctx}=setup(()=>new Promise(resolve=>waiting.push(resolve)));
  const first=ctx.loadHistoryPrices(stock);
  const second=ctx.loadHistoryPrices({...stock,ticker:'TSM'});
  waiting[1]({ok:true,json:async()=>({currency:'USD',prices:[{date:'2026-11-02',close:300}]})});
  await second;
  waiting[0]({ok:true,json:async()=>({currency:'USD',prices:[{date:'2026-11-02',close:20}]})});
  await first;
  assert.equal(ctx.historyPrices[0].close,300);
});
test('market widget loads on first chart view and survives switching back and forth', () => {
  const {ctx,elements}=setup();
  let mounted=false,calls=0;
  elements['aa-market-widget']={hasChildNodes:()=>mounted};
  ctx.marketStock=stock;
  ctx.mountMarketWidget=()=>{calls++;mounted=true;};
  ctx.updateHistoryVisibility();
  assert.equal(calls,0);
  ctx.setHistoryView('market');
  assert.equal(calls,1);
  ctx.setHistoryView('quantity');
  ctx.setHistoryView('market');
  assert.equal(calls,1);
});
test('market symbol resolution supports domestic, overseas and older name-only snapshots', () => {
  const {ctx}=setup();
  assert.equal(ctx.historyMarketSymbol(stock),'IONQ');
  assert.equal(ctx.historyMarketSymbol({...stock,ticker:''}),'NYSE:IONQ');
  assert.equal(ctx.historyMarketSymbol({ticker:'005930',name:'삼성전자',region:'국내'}),'KRX:005930');
  assert.equal(ctx.historyMarketSymbol({ticker:'',name:'알 수 없는 종목',region:'해외'}),'');
  assert.equal(ctx.normalizeMarketSymbol('<script>', '해외'),'');
  assert.equal(ctx.normalizeMarketSymbol('US46222L1089', '해외'),'');
  assert.equal(ctx.normalizeMarketSymbol(' nasdaq:aapl ', '해외'),'NASDAQ:AAPL');
  assert.equal(ctx.normalizeMarketSymbol('BRK/B', '해외'),'BRK/B');
  assert.equal(ctx.normalizeMarketSymbol('NYSE:BRK/B', '해외'),'NYSE:BRK/B');
  assert.equal(ctx.historyQuoteSymbol({ticker:'NYSE:BRK/B',region:'해외'}),'NYSE:BRK/B');
  ctx.rows=[{ticker:'XYZ',name:'같은 종목',region:'해외'}];
  assert.equal(ctx.historyMarketSymbol({ticker:'',name:'같은 종목',region:'해외'}),'XYZ');
});

test('charts reuse the current quote symbol only while the holding identity still matches', () => {
  const {ctx}=setup();
  const holding={ticker:'',name:'퍼스트솔라',region:'해외',currency:'USD',quoteSymbol:'FSLR',quoteSymbolKey:'해외||퍼스트솔라|USD'};
  assert.equal(ctx.historyMarketSymbol(holding),'FSLR');
  ctx.rows=[holding];
  assert.equal(ctx.historyMarketSymbol({name:'퍼스트솔라',region:'해외'}),'FSLR');
  holding.name='새 종목';
  assert.equal(ctx.historyMarketSymbol(holding),'');
  for(const code of ['277810.KQ','A277810','KOSDAQ:277810'])assert.equal(ctx.normalizeMarketSymbol(code,'국내'),'KRX:277810');
});

test('name-only snapshots resolve a public ticker before loading daily prices', async () => {
  const urls=[];
  const {ctx}=setup(async url=>{
    urls.push(url);
    return {ok:true,json:async()=>url.includes('/latest?')?{symbol:'FSLR',currency:'USD'}:{currency:'USD',prices:[{date:'2026-11-02',close:200}]}};
  });
  await ctx.loadHistoryPrices({ticker:'',name:'퍼스트솔라',region:'해외',currency:'USD'});
  assert.match(urls[0],/\/latest\?symbol=&name=/);
  assert.match(urls[1],/symbol=FSLR&market=OVERSEAS/);
  assert.equal(ctx.historyPrices[0].close,200);
});

test('a previous popup cannot fetch prices after its delayed name lookup completes', async () => {
  let release;const urls=[];
  const {ctx}=setup(url=>{urls.push(url);return new Promise(resolve=>release=resolve);});
  const pending=ctx.loadHistoryPrices({name:'퍼스트솔라',region:'해외'});
  ctx.historyPriceRequest++;
  release({ok:true,json:async()=>({symbol:'FSLR',currency:'USD'})});await pending;
  assert.equal(urls.length,1);assert.equal(ctx.historyPrices.length,0);
});
test('domestic and overseas full charts use the local price service with their original exchange', async () => {
  const {ctx,elements}=setup(),mounts=[];
  Object.assign(ctx,{marketWidgetGeneration:0,marketWidgetTimer:null,marketLocalChart:null,marketRange:'ALL',
    app:{dataset:{chartLibraryUrl:'/resources/js/charting_library/'}},
    window:{clearTimeout(){},QuietAlpha:{StockMarketChart:{mount(host,options){mounts.push(options);options.onReady('한국투자증권 KIS · '+options.symbol);return {destroy(){}};}}}}});
  elements['aa-market-widget']={replaceChildren(){}};
  for(const id of ['aa-market-status','aa-market-retry','aa-market-external','aa-market-ranges'])elements[id]={};
  for(const [symbol,region,market] of [['NYSE:IONQ','해외','OVERSEAS'],['KRX:005930','국내','DOMESTIC']]){
    ctx.marketSymbol=symbol;ctx.marketStock={region,name:symbol};await ctx.mountMarketWidget();
    const options=mounts.at(-1);
    assert.equal(options.symbol,symbol);assert.equal(options.market,market);assert.equal(options.range,'ALL');
    assert.equal(options.historyUrl,'/api/stock-prices/history');assert.match(elements['aa-market-status'].textContent,/한국투자증권/);
  }
  assert.equal(ctx.historyQuoteSymbol({ticker:'NASDAQ:AAPL',region:'해외'}),'NASDAQ:AAPL');
});
test('snapshot requests are cached and failed requests can be retried', async () => {
  let calls=0;
  const {ctx}=setup(async () => {
    calls++;
    return {ok:calls>1,json:async () => calls===1?{message:'실패'}:{lines:[]}};
  });
  await assert.rejects(ctx.loadHistorySnapshot({snapshotId:1}),/실패/);
  await Promise.all([ctx.loadHistorySnapshot({snapshotId:1}),ctx.loadHistorySnapshot({snapshotId:1})]);
  assert.equal(calls,2);
});

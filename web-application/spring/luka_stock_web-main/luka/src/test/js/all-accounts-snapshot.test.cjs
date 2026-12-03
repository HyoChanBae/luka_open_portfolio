const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');

// Exercise the page's actual comparison functions without a browser or server.
const source = fs.readFileSync(path.join(__dirname, '../../main/webapp/resources/js/page/all-accounts.js'), 'utf8');
const helpers = source.slice(source.indexOf('  function stockCode('), source.indexOf('  function meta('));
const pairing = source.slice(source.indexOf('  function pairHoldings('), source.indexOf('  function renderCompare('));
const quantityFormatting = source.slice(source.indexOf('  function qtyText('), source.indexOf('  function stockCode('));
const quantityDisplay = source.slice(source.indexOf('  function quantityChange('), source.indexOf('  function lineBox('));
function compare(current, snapshots) {
  const context = vm.createContext({ rows: current });
  vm.runInContext(`
    function n(v){return Number(v)||0;}
    function won(r,v){return r.currency==='KRW'?v:v*n(r.exchangeRate);}
    ${source.slice(source.indexOf('  function holdingValuation('),source.indexOf('  function esc('))}
    ${helpers}
    ${pairing}
  `, context);
  return context.pairHoldings(snapshots);
}
function holding(overrides = {}) {
  return {broker:'토스증권', account:'토스', region:'국내', term:'장기', ticker:'005930', name:'삼성전자', qty:4, price:216500, avg:220000, currency:'KRW', ...overrides};
}
function snapshot(overrides = {}) {
  return {brokerName:'토스증권', accountName:'토스', marketScope:'DOMESTIC', investmentTerm:'LONG', shortCode:'', stockName:'삼성전자', quantity:2, marketValueKrw:446000, profitKrw:-28000, ...overrides};
}
function comparisonView(accounts) {
  const elements=Object.fromEntries(['aa-now-cards','aa-snap-cards','aa-delta','aa-pairs','aa-current-principal','aa-snapshot-principal'].map(id=>[id,{innerHTML:'',textContent:''}]));
  const context=vm.createContext({elements,rows:[holding()],registeredAccounts:structuredClone(accounts),chartStocks:[]});
  vm.runInContext(`
    function $(id){return elements[id];}
    ${source.slice(source.indexOf('  function n(v)'),source.indexOf('  function opts('))}
    ${source.slice(source.indexOf('  function registeredPrincipalTotals('),source.indexOf('  function selectedRegisteredAccount('))}
    ${source.slice(source.indexOf('  function currentTotals('),source.indexOf('  function historyPoint('))}
  `,context);
  return {context,elements};
}
function snapshotSelectionView() {
  const {context,elements}=comparisonView([{principalKrw:1000000}]);
  for(const id of ['aa-compare','aa-compare-close','aa-compare-view','aa-snapshot-pick'])elements[id]={hidden:false,innerHTML:'',textContent:'',value:''};
  const classes=new Set(['comparing']),pending=new Map();
  context.app={classList:{add:name=>classes.add(name),remove:name=>classes.delete(name),contains:name=>classes.has(name)}};
  context.api='/api/stock-accounts/holdings';context.pageDiv='REAL';
  context.fetch=url=>new Promise((resolve,reject)=>pending.set(url,{resolve,reject}));
  vm.runInContext(`
    ${source.slice(source.indexOf('  var chartStocks='),source.indexOf('  function currentTotals('))}
    async function jsonResponse(res){return res.json();}
    ${source.slice(source.indexOf('  function renderSnapshotStatus('),source.indexOf('  $("aa-download").onclick='))}
  `,context);
  function request(id){
    const result=pending.get('/api/stock-accounts/snapshots/'+id);
    assert.ok(result,'expected snapshot request '+id);return result;
  }
  function respond(id,data,ok=true){request(id).resolve({ok,json:async()=>data});}
  return {context,elements,respond,request,classes};
}

test('comparison renders current and captured snapshot principal independently', () => {
  const {context,elements}=comparisonView([{principalKrw:1000000},{principalKrw:2000000}]);
  const captured={principalKrw:2500000,totalValueKrw:4500000,totalCostKrw:4000000,holdingCount:0,lines:[]};
  const original=structuredClone(captured);
  context.renderCompare(captured);
  assert.ok(elements['aa-current-principal'].textContent.includes('3,000,000원'));
  assert.ok(elements['aa-snapshot-principal'].textContent.includes('2,500,000원'));
  context.registeredAccounts[0].principalKrw=4000000;
  context.renderComparePrincipals();
  assert.ok(elements['aa-current-principal'].textContent.includes('6,000,000원'));
  assert.ok(elements['aa-snapshot-principal'].textContent.includes('2,500,000원'));
  assert.deepEqual(captured,original);
});

test('comparison accepts zero principal for both current and captured amounts', () => {
  const {context,elements}=comparisonView([{principalKrw:0}]);
  context.renderCompare({principalKrw:0,totalCostKrw:8888888,lines:[]});
  assert.ok(elements['aa-current-principal'].textContent.includes('0원'));
  assert.ok(elements['aa-snapshot-principal'].textContent.includes('0원'));
  assert.ok(!elements['aa-current-principal'].textContent.includes('미등록'));
  assert.ok(!elements['aa-snapshot-principal'].textContent.includes('기록 없음'));
});

test('legacy snapshots never infer principal from current amount or acquisition cost', () => {
  const {context,elements}=comparisonView([{principalKrw:5000000}]);
  for(const principalKrw of [undefined,null]){
    const captured={totalCostKrw:8888888,totalValueKrw:9999999,lines:[]};
    if(principalKrw!==undefined)captured.principalKrw=principalKrw;
    context.renderCompare(captured);
    assert.ok(elements['aa-current-principal'].textContent.includes('5,000,000원'));
    assert.ok(elements['aa-snapshot-principal'].textContent.includes('기록 없음'));
    assert.ok(!elements['aa-snapshot-principal'].textContent.includes('5,000,000원'));
    assert.ok(!elements['aa-snapshot-principal'].textContent.includes('8,888,888원'));
    assert.ok(!elements['aa-snapshot-principal'].textContent.includes('9,999,999원'));
  }
  context.renderCompare(null);
  assert.ok(elements['aa-current-principal'].textContent.includes('5,000,000원'));
  assert.ok(elements['aa-snapshot-principal'].textContent.includes('스냅샷 없음'));
});

test('comparison marks current principal unregistered when any broker amount is missing', () => {
  for(const accounts of [[],[{principalKrw:null}],[{principalKrw:1000000},{principalKrw:null}]]){
    const {context,elements}=comparisonView(accounts);
    context.renderCompare({principalKrw:2000000,lines:[]});
    assert.ok(elements['aa-current-principal'].textContent.includes('미등록'));
    assert.ok(elements['aa-snapshot-principal'].textContent.includes('2,000,000원'));
  }
});

test('snapshot selection ignores a slower old response after the latest snapshot renders', async () => {
  const {context,elements,respond}=snapshotSelectionView();
  const first=context.showSnapshot(1),latest=context.showSnapshot(2);
  assert.ok(elements['aa-snapshot-principal'].textContent.includes('불러오는 중'));
  respond(2,{snapshotId:2,principalKrw:2000000,totalValueKrw:2200000,lines:[]});await latest;
  const principal=elements['aa-snapshot-principal'].textContent,cards=elements['aa-snap-cards'].innerHTML;
  assert.ok(principal.includes('2,000,000원'));assert.ok(cards.includes('2,200,000원'));
  respond(1,{snapshotId:1,principalKrw:3000000,totalValueKrw:3300000,lines:[]});await first;
  assert.equal(elements['aa-snapshot-principal'].textContent,principal);
  assert.equal(elements['aa-snap-cards'].innerHTML,cards);
  assert.equal(context.historyCache.has('1'),false);
});

test('latest snapshot failure clears the old principal and ignores an older request failure', async () => {
  const {context,elements,respond,request}=snapshotSelectionView();
  context.renderCompare({principalKrw:9000000,lines:[]});
  const first=context.showSnapshot(1),latest=context.showSnapshot(2);
  assert.ok(!elements['aa-snapshot-principal'].textContent.includes('9,000,000원'));
  respond(2,{message:'선택한 스냅샷 조회 실패'},false);await latest;
  const principal=elements['aa-snapshot-principal'].textContent,cards=elements['aa-snap-cards'].innerHTML;
  assert.ok(principal.includes('조회 실패'));assert.ok(cards.includes('선택한 스냅샷 조회 실패'));
  assert.ok(!principal.includes('9,000,000원'));
  request(1).reject(new Error('오래된 요청 오류'));await first;
  assert.equal(elements['aa-snapshot-principal'].textContent,principal);
  assert.equal(elements['aa-snap-cards'].innerHTML,cards);
  assert.ok(!cards.includes('오래된 요청 오류'));
});

test('closing comparison prevents a pending snapshot from changing hidden content', async () => {
  const {context,elements,respond,classes}=snapshotSelectionView();
  const loading=context.showSnapshot(1);
  elements['aa-compare-close'].onclick();
  assert.equal(elements['aa-compare-view'].hidden,true);assert.equal(classes.has('comparing'),false);
  const principal=elements['aa-snapshot-principal'].textContent,cards=elements['aa-snap-cards'].innerHTML;
  respond(1,{snapshotId:1,principalKrw:7000000,totalValueKrw:7700000,lines:[]});await loading;
  assert.equal(elements['aa-snapshot-principal'].textContent,principal);
  assert.equal(elements['aa-snap-cards'].innerHTML,cards);
  assert.equal(context.historyCache.has('1'),false);
});

test('missing snapshot code matches by name and preserves comparison amounts', () => {
  const pairs = compare([holding()], [snapshot()]);
  assert.equal(pairs.length, 1);
  assert.equal(pairs[0].status, 'keep');
  assert.equal(pairs[0].current.qty - pairs[0].snapshot.qty, 2);
  assert.equal(pairs[0].current.value - pairs[0].snapshot.value, 420000);
});
test('name fallback works with missing current code or both codes missing', () => {
  for (const shortCode of ['', '005930']) {
    assert.equal(compare([holding({ticker:''})], [snapshot({shortCode})])[0].status, 'keep');
  }
});
test('code matches despite a changed name and ignores code case and outer spaces', () => {
  const pairs = compare([holding({ticker:' ionq ', name:'아이온큐', region:'해외'})], [snapshot({shortCode:'IONQ', stockName:'IonQ Inc.', marketScope:'OVERSEAS'})]);
  assert.equal(pairs.length, 1);
  assert.equal(pairs[0].status, 'keep');
});
test('name fallback normalizes spacing and case', () => {
  assert.equal(compare([holding({name:'ACE KRX금현물'})], [snapshot({stockName:' ace  krx금현물 '})])[0].status, 'keep');
});
test('same name matches even when both codes exist and differ', () => {
  const pairs = compare([holding()], [snapshot({shortCode:'000660'})]);
  assert.equal(pairs.length, 1);
  assert.equal(pairs[0].status, 'keep');
});
test('different markets do not match by name', () => {
  const pairs = compare([holding()], [snapshot({marketScope:'OVERSEAS'})]);
  assert.equal(pairs.length, 2);
  assert.equal(pairs[0].status, 'new');
  assert.equal(pairs[1].status, 'closed');
});
test('same broker is preferred when the stock exists at multiple brokers', () => {
  const pairs = compare([holding(), holding({broker:'다른 증권사'})], [snapshot({brokerName:'다른 증권사', quantity:10}), snapshot()]);
  assert.equal(pairs.length, 2);
  pairs.forEach(p => {
    assert.equal(p.status, 'keep');
    assert.equal(p.current.broker, p.snapshot.broker);
  });
});

test('historical account-name differences do not mark a stock as moved', () => {
  for (const shortCode of ['', '005930']) {
    const pairs = compare([holding({account:''})], [snapshot({accountName:'이전 계좌명', shortCode})]);
    assert.equal(pairs.length, 1);
    assert.equal(pairs[0].status, 'keep');
  }
});
test('unique moved stock matches by code or name even with differing codes', () => {
  for (const shortCode of ['', '005930', '000660']) {
    const pairs = compare([holding({account:'새 계좌', term:'단기'})], [snapshot({shortCode})]);
    assert.equal(pairs.length, 1);
    assert.equal(pairs[0].status, 'move');
  }
});
test('ambiguous name fallback never consumes a snapshot arbitrarily', () => {
  const pairs = compare([holding(), holding({ticker:'000660'})], [snapshot()]);
  assert.equal(pairs.length, 3);
  assert.equal(pairs.filter(p => p.status === 'new').length, 2);
  assert.equal(pairs.filter(p => p.status === 'closed').length, 1);
});
test('exact code match takes priority over a missing-code name match', () => {
  const pairs = compare([holding({ticker:''}), holding()], [snapshot({shortCode:'005930'})]);
  assert.equal(pairs.length, 2);
  const kept = pairs.find(p => p.status === 'keep');
  assert.equal(kept.current.ticker, '005930');
});
test('code match across brokers takes priority over a same-broker name match', () => {
  const pairs = compare([holding({ticker:'000660'}), holding({broker:'다른 증권사'})], [snapshot({shortCode:'005930'})]);
  assert.equal(pairs.length, 2);
  const matched = pairs.find(p => p.snapshot);
  assert.equal(matched.status, 'move');
  assert.equal(matched.current.broker, '다른 증권사');
});
test('blank identifiers do not match and empty portfolios compare cleanly', () => {
  assert.equal(compare([holding({ticker:'',name:''})], [snapshot({stockName:''})]).length, 2);
  assert.equal(compare([], []).length, 0);
  assert.equal(compare([holding()], [])[0].status, 'new');
  assert.equal(compare([], [snapshot()])[0].status, 'closed');
});

test('quantity indicators show signed share changes and direction from snapshot to current', () => {
  const context = vm.createContext({});
  vm.runInContext(`function n(v){return Number(v)||0;} ${quantityFormatting} ${quantityDisplay}`, context);
  for (const [current, previous, label, arrow] of [
    [340, 514, '-174주', '→'],
    [9, 4, '+5주', '←'],
    [18, 18, '0주', '↔'],
    [3.3475, 38, '-34.6525주', '→'],
    [0.3, 0.1 + 0.2, '0주', '↔'],
  ]) {
    const change = context.quantityChange({current:{qty:current}, snapshot:{qty:previous}});
    assert.equal(change.label, label);
    const html = context.quantityFlow(change);
    assert.ok(html.includes(label));
    assert.ok(html.includes(arrow));
    assert.ok(html.includes('aria-label='));
  }
  assert.equal(context.quantityChange({current:{qty:4}}).label, '+4주');
  assert.equal(context.quantityChange({snapshot:{qty:5}}).label, '-5주');
});

test('a snapshot keeps quantities and unknown valuation when its current price is unavailable',()=>{
  const pairs=compare([holding()],[{brokerName:'토스증권',accountName:'토스',marketScope:'DOMESTIC',investmentTerm:'LONG',shortCode:'005930',stockName:'삼성전자',quantity:4,currentPrice:null,marketValueKrw:null,profitKrw:null}]);
  assert.equal(pairs.length,1);assert.equal(pairs[0].snapshot.qty,4);assert.equal(pairs[0].snapshot.value,null);assert.equal(pairs[0].snapshot.profit,null);
});

test('name-only lots at different purchase prices remain kept when snapshot order changes',()=>{
 const current=[holding({ticker:'',name:'아이온큐',region:'해외',currency:'USD',avg:28.88,qty:30}),holding({ticker:'',name:'아이온큐',region:'해외',currency:'USD',avg:28.71,qty:5})];
 const saved=[snapshot({shortCode:'',stockName:'아이온큐',marketScope:'OVERSEAS',currencyCode:'USD',avgBuyPrice:28.71,quantity:5}),snapshot({shortCode:'',stockName:'아이온큐',marketScope:'OVERSEAS',currencyCode:'USD',avgBuyPrice:28.88,quantity:30})];
 const pairs=compare(current,saved);assert.equal(pairs.length,2);
 for(const p of pairs){assert.equal(p.status,'keep');assert.equal(p.current.avg,p.snapshot.avg);assert.equal(p.current.qty,p.snapshot.qty);}
});
test('same-price lots use unchanged quantities before falling back to a unique remaining lot',()=>{
 const base={ticker:'',name:'아이온큐',region:'해외',currency:'USD',avg:28.88};
 const prior={shortCode:'',stockName:'아이온큐',marketScope:'OVERSEAS',currencyCode:'USD',avgBuyPrice:28.88};
 const pairs=compare([holding({...base,qty:30}),holding({...base,qty:6})],[snapshot({...prior,quantity:5}),snapshot({...prior,quantity:30})]);
 assert.equal(pairs.length,2);assert.ok(pairs.every(p=>p.status==='keep'));
 assert.equal(pairs.find(p=>p.current.qty===30).snapshot.qty,30);assert.equal(pairs.find(p=>p.current.qty===6).snapshot.qty,5);
});
test('only a removed purchase lot is marked closed',()=>{
 const base={shortCode:'',stockName:'아이온큐',marketScope:'OVERSEAS',currencyCode:'USD'};
 const pairs=compare([holding({ticker:'',name:'아이온큐',region:'해외',currency:'USD',avg:28.88,qty:30})],[snapshot({...base,avgBuyPrice:28.71,quantity:5}),snapshot({...base,avgBuyPrice:28.88,quantity:30})]);
 assert.equal(pairs.length,2);assert.equal(pairs.filter(p=>p.status==='keep').length,1);assert.equal(pairs.find(p=>p.status==='closed').snapshot.avg,28.71);
});
test('a current quote failure uses purchase cost in comparison without inventing a loss',()=>{
 const p=compare([holding({quoteState:'error',price:''})],[snapshot()])[0];
 assert.equal(p.status,'keep');assert.equal(p.current.value,880000);assert.equal(p.current.profit,0);assert.equal(p.current.costFallback,true);
});

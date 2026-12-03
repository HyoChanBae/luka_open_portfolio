const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('luka/src/main/webapp/resources/js/page/all-accounts.js','utf8');
function view(rows=[]){
  const ids=['aa-total-value','aa-domestic-value','aa-overseas-value','aa-profit','aa-profit-rate','aa-total-count','aa-domestic-count','aa-overseas-count','aa-count-all','aa-count-domestic','aa-count-overseas'];
  const elements=Object.fromEntries(ids.map(id=>[id,{textContent:'',className:''}]));
  const c={rows,elements,$:id=>elements[id],renderPrincipal:total=>c.principalValue=total};
  vm.createContext(c);
  vm.runInContext(source.slice(source.indexOf('  function n(v)'),source.indexOf('  function opts(')),c);
  vm.runInContext(source.slice(source.indexOf('  function updateSummary('),source.indexOf('  var principal=')),c);
  return {c,elements};
}
test('missing current price uses quantity times purchase price times the entered FX',()=>{
  const {c}=view();
  const r={region:'해외',currency:'USD',qty:'3',avg:'134.17',price:'999',quoteState:'error',exchangeRate:'1300'};
  const v=c.holdingValuation(r);
  assert.ok(Math.abs(v.value-402.51)<1e-8);assert.ok(Math.abs(v.valueKrw-523263)<1e-8);
  assert.equal(v.profitKrw,0);assert.equal(v.costFallback,true);assert.equal(r.price,'999');
});
test('the summary includes a cost-valued holding alongside the successfully quoted holdings',()=>{
  const rows=[
    {region:'해외',currency:'USD',qty:'30',avg:'28.88',price:'29.99',exchangeRate:'1300'},
    {region:'국내',currency:'KRW',qty:'1',avg:'333,500',price:'343000',exchangeRate:'1'},
    {region:'해외',currency:'USD',qty:'1',avg:'134.17',price:'',quoteState:'error',exchangeRate:'1300'},
    {region:'해외',currency:'USD',qty:'5',avg:'28.71',price:'29.99',exchangeRate:'1300'}
  ];
  const {c,elements}=view(rows);c.updateSummary();
  assert.equal(elements['aa-total-value'].textContent,'1,881,966원');
  assert.equal(elements['aa-overseas-value'].textContent,'1,538,966원');
  assert.equal(elements['aa-domestic-value'].textContent,'343,000원');
  assert.equal(elements['aa-profit'].textContent,'+61,110원');
  assert.match(elements['aa-total-count'].textContent,/평균단가 기준 1개/);
  assert.ok(Math.abs(c.principalValue-1881966)<1e-8);
});
test('KRW fallback and fractional quantities retain purchase value without a fabricated loss',()=>{
  const {c}=view();
  const v=c.holdingValuation({currency:'KRW',qty:'0.5',avg:'333,500',price:''});
  assert.equal(v.valueKrw,166750);assert.equal(v.profitKrw,0);assert.equal(v.costFallback,true);
});
test('fallback does not invent a missing purchase price or an exchange rate',()=>{
  const {c}=view();
  assert.equal(c.holdingValuation({currency:'USD',qty:'1',avg:'134.17',price:'',exchangeRate:''}).valueKrw,null);
  assert.equal(c.holdingValuation({currency:'USD',qty:'1',avg:'',price:'',exchangeRate:'1300'}).valueKrw,null);
});
test('a recovered quote replaces cost valuation and includes the real profit',()=>{
  const {c}=view(),r={region:'해외',currency:'USD',name:'example',ticker:'',qty:'2',avg:'100',price:'',exchangeRate:'1400',quoteState:'error'};
  assert.equal(c.holdingValuation(r).valueKrw,280000);
  r.price='120';r.quoteState='ready';r.quoteKey=[r.region,r.ticker,r.name,r.currency].join('|');
  assert.equal(c.holdingValuation(r).valueKrw,336000);assert.equal(c.holdingValuation(r).profitKrw,56000);assert.equal(c.holdingValuation(r).costFallback,false);
});

test('summary cards and region badges count unique stocks while every purchase lot contributes its value',()=>{
  const names=['아이온큐','레인보우로보틱스','스페이스X','아이온큐','포스코인터내셔널','퍼스트솔라','코그넥스','신성델타테크','뉴스케일파워','퍼스트솔라','코그넥스','퍼스트솔라','뉴스케일파워','스페이스X','캐프리코 테라퓨틱스','SK하이닉스(ADR)'];
  const rows=names.map((name,i)=>{
    const domestic=[1,4,7].includes(i);
    return {name,ticker:'',region:domestic?'국내':'해외',broker:'토스',currency:domestic?'KRW':'USD',qty:'1',avg:domestic?'1000':'100',price:domestic?'1200':'120',exchangeRate:'1000'};
  });
  const {c,elements}=view(rows);c.updateSummary();
  assert.equal(elements['aa-total-count'].textContent,'등록 종목 10개');
  assert.equal(elements['aa-domestic-count'].textContent,'3개 종목');
  assert.equal(elements['aa-overseas-count'].textContent,'7개 종목');
  assert.equal(elements['aa-count-all'].textContent,10);assert.equal(elements['aa-count-domestic'].textContent,3);assert.equal(elements['aa-count-overseas'].textContent,7);
  const totals=c.portfolioTotals(rows);
  assert.equal(totals.total,1563600);assert.equal(totals.cost,1303000);assert.equal(rows.length,16);
});

test('stock counts join code aliases and unambiguous name-only lots across brokers and investment terms',()=>{
  const {c}=view();
  const rows=[
    {region:'국내',ticker:'005930',name:'삼성전자',broker:'토스',term:'장기'},
    {region:'국내',ticker:'KRX:005930',name:'SAMSUNG',broker:'다른 증권사',term:'단기'},
    {region:'국내',ticker:'A005930',name:'삼성 전자'},
    {region:'국내',ticker:'005930.KS',name:'삼성전자'},
    {region:'국내',ticker:'',name:' 삼성 전자 '},
    {region:'해외',ticker:'nasdaq:aapl',name:'애플'},
    {region:'해외',ticker:'AAPL',name:'APPLE'},
    {region:'해외',ticker:'',name:'apple'},
    {region:'해외',ticker:'',name:'삼성전자'},
    {region:'국내',ticker:'',name:'  '},
  ];
  const counts=c.distinctStockCounts(rows);
  assert.equal(counts.total,3);assert.equal(counts.domestic,1);assert.equal(counts.overseas,2);
  assert.deepEqual({...c.distinctStockCounts([...rows].reverse())},{...counts});
  assert.equal(c.distinctStockCounts([]).total,0);
});

test('different codes with an ambiguous common name remain distinct and counts follow edits and removals',()=>{
  const rows=[{region:'해외',ticker:'GOOG',name:'Alphabet'},{region:'해외',ticker:'GOOGL',name:'Alphabet'},{region:'해외',ticker:'',name:'Alphabet'}];
  const {c}=view();
  assert.equal(c.distinctStockCounts(rows).total,3);
  rows[2].ticker='GOOG';assert.equal(c.distinctStockCounts(rows).total,2);
  rows.pop();assert.equal(c.distinctStockCounts(rows).total,2);
  rows[1].ticker='GOOG';assert.equal(c.distinctStockCounts(rows).total,1);
});

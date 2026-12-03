const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('luka/src/main/webapp/resources/js/page/chart.js','utf8');
function setup(){
  const elements={
    tv_chart_container:{dataset:{historyUrl:'/app/api/stock-prices/history',libraryPath:'/app/resources/js/charting_library/'},replaceChildren(){}},
    'kis-chart-form':{dataset:{},addEventListener(type,fn){this[type]=fn;}},
    'kis-chart-symbol':{value:'NASDAQ:AAPL'},'kis-chart-range':{value:'12M',addEventListener(type,fn){this[type]=fn;}},'kis-chart-status':{}
  },mounts=[];
  const window={QuietAlpha:{StockMarketChart:{mount(host,options){const mounted={options,destroyed:false,destroy(){this.destroyed=true;}};mounts.push(mounted);return mounted;}}}};
  vm.runInNewContext(source,{window,document:{getElementById:id=>elements[id],readyState:'complete'}});
  return {elements,mounts,window};
}
test('standalone chart loads KIS history and changing symbol cancels stale output',()=>{
  const {elements,mounts,window}=setup();
  assert.equal(mounts[0].options.symbol,'NASDAQ:AAPL');assert.equal(mounts[0].options.market,'OVERSEAS');
  assert.equal(mounts[0].options.historyUrl,'/app/api/stock-prices/history');
  elements['kis-chart-symbol'].value='277810.KQ';elements['kis-chart-form'].submit({preventDefault(){}});
  assert.equal(mounts[0].destroyed,true);assert.equal(mounts[1].options.symbol,'KRX:277810');assert.equal(mounts[1].options.market,'DOMESTIC');
  mounts[1].options.onReady('한국투자증권 KIS · KRW');mounts[0].options.onError('old response');
  assert.equal(elements['kis-chart-status'].textContent,'한국투자증권 KIS · KRW');
  window.QuietAlpha.Chart.init();assert.equal(mounts.length,2);
  elements['kis-chart-range'].value='ALL';elements['kis-chart-range'].change();assert.equal(mounts[2].options.range,'ALL');
  elements['kis-chart-symbol'].value='NYSE:BRK/B';elements['kis-chart-form'].submit({preventDefault(){}});
  assert.equal(mounts[3].options.symbol,'NYSE:BRK/B');assert.equal(mounts[3].options.market,'OVERSEAS');
});
test('standalone chart shows invalid symbols and provider failures without synthetic data',()=>{
  const {elements,mounts}=setup();
  elements['kis-chart-symbol'].value='<script>';elements['kis-chart-form'].submit({preventDefault(){}});
  assert.equal(mounts.length,1);assert.match(elements['kis-chart-status'].textContent,/6자리/);
  mounts[0].options.onError('인증 오류');assert.match(elements['kis-chart-status'].textContent,/인증 오류/);
});

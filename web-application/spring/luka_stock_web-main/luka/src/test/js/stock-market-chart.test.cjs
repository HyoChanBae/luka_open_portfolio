const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync('luka/src/main/webapp/resources/js/page/stock-market-chart.js','utf8');
function setup(fetch, {vendor = true, document} = {}){
  const widgets=[];
  const window=vendor ? {TradingView:{widget:function(options){
    this.options=options;this.removed=false;
    this.onChartReady=done=>done();this.remove=()=>{this.removed=true;};widgets.push(this);
  }}} : {};
  vm.runInNewContext(source,{window,document,fetch,setTimeout,clearTimeout});
  return {chart:window.QuietAlpha.StockMarketChart,widgets};
}
const candle={date:'2026-11-02',open:100,high:120,low:90,close:110,volume:0};
const options={symbol:'KRX:277810',name:'레인보우로보틱스',range:'ALL',historyUrl:'/api/stock-prices/history',libraryPath:'/resources/js/charting_library/'};
test('daily bars retain OHLC and volume, sort/deduplicate dates and reject malformed prices',()=>{
  const {chart}=setup();
  const bars=chart.priceBars([{...candle,date:'2026-11-03'},candle,{...candle,close:115},
    {...candle,date:'2026-02-30'},{...candle,date:'2026-11-04',close:null}]);
  assert.equal(bars.length,2);assert.equal(bars[0].time,Date.parse('2026-11-02T00:00:00Z'));
  assert.equal(bars[0].close,115);assert.equal(bars[0].open,100);assert.equal(bars[0].volume,0);
  assert.equal(bars[0].candle,true);
});
test('datafeed supplies enough prior bars for zooming without returning future dates',async()=>{
  const {chart}=setup();
  const feed=chart.datafeed(chart.priceBars([1,2,3,4].map(day=>({...candle,date:'2026-11-0'+day}))),options);
  const from=Date.parse('2026-11-03T00:00:00Z')/1000,to=Date.parse('2026-11-04T00:00:00Z')/1000;
  const {bars,meta}=await new Promise(resolve=>feed.getBars({},'1D',{from,to,countBack:3},(bars,meta)=>resolve({bars,meta})));
  assert.equal(bars.length,3);assert.equal(bars[2].time,from*1000);assert.equal(meta.noData,false);
  assert.equal(bars[0].candle,undefined);
  const empty=await new Promise(resolve=>feed.getBars({},'1D',{from:0,to:1,countBack:3},(bars,meta)=>resolve({bars,meta})));
  assert.equal(empty.bars.length,0);assert.equal(empty.meta.noData,true);
});
test('domestic chart requests actual full history once, preserves symbol and reuses data for range changes',async()=>{
  const urls=[],messages=[];
  const {chart,widgets}=setup(async url=>{urls.push(url);return {ok:true,json:async()=>({currency:'KRW',source:'한국투자증권 Open API',prices:[candle]})};});
  const mounted=chart.mount({}, {...options,onReady:message=>messages.push(message),onError:assert.fail});
  await mounted.ready;
  assert.equal(urls[0],'/api/stock-prices/history?symbol=277810&market=DOMESTIC&from=1970-01-02');
  assert.equal(widgets[0].options.symbol,'KRX:277810');
  assert.equal(widgets[0].options.overrides['mainSeriesProperties.style'],2);
  assert.match(messages[0],/KRW/);
  mounted.destroy();assert.equal(widgets[0].removed,true);
  await chart.mount({}, {...options,range:'3M',onReady:()=>{},onError:assert.fail}).ready;
  assert.equal(urls.length,1);assert.equal(widgets[1].options.timeframe,'3M');
  assert.equal(widgets[1].options.overrides['mainSeriesProperties.style'],2);
});
test('close-only data uses a line chart and cannot be mistaken for real candles',async()=>{
  const {chart,widgets}=setup(async()=>({ok:true,json:async()=>({currency:'KRW',prices:[{date:candle.date,close:110}]})}));
  await chart.mount({}, {...options,onReady:()=>{},onError:assert.fail}).ready;
  assert.equal(widgets[0].options.overrides['mainSeriesProperties.style'],2);
  assert.ok(widgets[0].options.disabled_features.includes('header_chart_type'));
});

test('without proprietary assets the chart renders real closes in the selected range', async () => {
  const document = {
    createElement: assert.fail,
    createElementNS(namespace, tag) {
      return {
        tag, children: [], attributes: {}, removed: false,
        setAttribute(name, value) { this.attributes[name] = value; },
        appendChild(child) { this.children.push(child); },
        remove() { this.removed = true; }
      };
    }
  };
  const dates = ['2026-09-30', '2026-10-02', '2026-11-02'];
  const {chart} = setup(async () => ({
    ok: true,
    json: async () => ({currency: 'KRW', prices: dates.map(date => ({...candle, date}))})
  }), {vendor: false, document});
  const host = {appendChild(svg) { this.svg = svg; }};
  const messages = [];
  const mounted = chart.mount(host, {
    ...options, libraryPath: '', range: '1M', onReady: message => messages.push(message), onError: assert.fail
  });

  await mounted.ready;
  assert.equal(host.svg.tag, 'svg');
  assert.match(host.svg.attributes['aria-label'], /2026-10-02부터 2026-11-02 · 종가 110 KRW/);
  assert.equal(host.svg.children.find(node => node.tag === 'polyline').attributes.points.split(' ').length, 2);
  assert.match(messages[0], /KRW · 일별 종가/);
  mounted.destroy();
  assert.equal(host.svg.removed, true);
});
test('closing before a delayed history response cannot create a stale chart',async()=>{
  let release;
  const {chart,widgets}=setup(()=>new Promise(resolve=>release=resolve));
  const mounted=chart.mount({}, {...options,onReady:assert.fail,onError:assert.fail});
  mounted.destroy();release({ok:true,json:async()=>({currency:'KRW',prices:[candle]})});
  await mounted.ready;assert.equal(widgets.length,0);
});
test('failed history can be retried and wrong-market data is never plotted',async()=>{
  let calls=0;const errors=[];
  const {chart,widgets}=setup(async()=>({ok:++calls>1,json:async()=>calls===1?{message:'연결 실패'}:{currency:'USD',prices:[candle]}}));
  for(let i=0;i<2;i++)await chart.mount({}, {...options,onReady:assert.fail,onError:message=>errors.push(message)}).ready;
  assert.equal(calls,2);assert.match(errors[0],/연결 실패/);assert.match(errors[1],/원화 시세/);
  assert.equal(widgets.length,0);
});

test('overseas KIS prices retain exchange, decimals and US trading session metadata',async()=>{
  const urls=[],messages=[],usdCandle={...candle,open:0.1234,high:0.15,low:0.1,close:0.1357};
  const {chart,widgets}=setup(async url=>{urls.push(url);return {ok:true,json:async()=>({currency:'USD',source:'한국투자증권 KIS',prices:[usdCandle]})};});
  await chart.mount({}, {...options,symbol:'NASDAQ:TEST',market:'OVERSEAS',onReady:message=>messages.push(message),onError:assert.fail}).ready;
  assert.match(urls[0],/symbol=NASDAQ%3ATEST&market=OVERSEAS/);
  const feed=widgets[0].options.datafeed,metadata=await new Promise(resolve=>feed.resolveSymbol('NASDAQ:TEST',resolve));
  assert.equal(metadata.currency_code,'USD');assert.equal(metadata.pricescale,10000);
  assert.equal(metadata.session,'0930-1600');assert.equal(metadata.timezone,'America/New_York');assert.equal(metadata.exchange,'NASDAQ');
  const bars=await new Promise(resolve=>feed.getBars({},'1D',{from:0,to:Date.parse('2026-11-03T00:00:00Z')/1000,countBack:1},resolve));
  assert.equal(bars[0].close,0.1357);assert.match(messages[0],/한국투자증권 KIS · USD/);
});

test('ordinary chart windows bound KIS pagination while wider selections fetch and cache older prices',async()=>{
  const urls=[],{chart}=setup(async url=>{urls.push(url);return {ok:true,json:async()=>({currency:'KRW',prices:[candle]})};});
  const mount=range=>chart.mount({}, {...options,range,onReady:()=>{},onError:assert.fail}).ready;
  await mount('12M');
  const first=new URL(urls[0],'http://localhost').searchParams.get('from'),age=(Date.now()-Date.parse(first))/86400000;
  assert.ok(age>=540 && age<=590,'one-year view requests about eighteen months, not fifty years');
  await mount('3M');assert.equal(urls.length,1);
  await mount('60M');assert.equal(urls.length,2);
  const wider=new URL(urls[1],'http://localhost').searchParams.get('from');assert.ok(wider<first);
  await mount('ALL');assert.equal(urls.length,3);assert.match(urls[2],/from=1970-01-02$/);
  await mount('12M');assert.equal(urls.length,3);
});

test('US class-share tickers retain their slash in the KIS request',async()=>{
  const urls=[],{chart}=setup(async url=>{urls.push(url);return {ok:true,json:async()=>({currency:'USD',prices:[candle]})};});
  await chart.mount({}, {...options,symbol:'NYSE:BRK/B',market:'OVERSEAS',range:'12M',onReady:()=>{},onError:assert.fail}).ready;
  assert.equal(new URL(urls[0],'http://localhost').searchParams.get('symbol'),'NYSE:BRK/B');
});

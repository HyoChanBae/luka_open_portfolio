const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {test} = require('node:test');
const source = fs.readFileSync(path.join(__dirname, '../../main/webapp/resources/js/page/bot-summary-stocks.js'), 'utf8');
const botsSource = fs.readFileSync(path.join(__dirname, '../../main/webapp/resources/js/page/bots.js'), 'utf8');
const trade = overrides => ({symbol:'055550', symbolName:'신한지주', buyQty:2, buyPrice:100000, lastPrice:85700, ...overrides});
class Element {
  constructor(tag = 'div') {this.tagName = tag; this.children = []; this.attrs = {}; this.listeners = {}; this.textContent = ''; const names = new Set(); this.classList = {add:n=>names.add(n),remove:n=>names.delete(n),contains:n=>names.has(n)};}
  appendChild(node) {this.children.push(node); return node;}
  replaceChildren(...nodes) {this.children = nodes;}
  setAttribute(k,v) {this.attrs[k] = v;}
  getAttribute(k) {return this.attrs[k];}
  addEventListener(k,handler) {this.listeners[k] = handler;}
  querySelector(selector) {return this.selectors?.[selector] || null;}
  querySelectorAll() {return [];}
  focus() {this.focused = true;}
}
const all = node => [node, ...node.children.flatMap(all)];
function harness() {
  const pending = [], container = new Element();
  const context = vm.createContext({window:{QuietAlpha:{}}, AbortController, document:{createElement:tag=>new Element(tag)},
    fetch:(url, options)=>new Promise((resolve,reject)=>pending.push({url,options,resolve,reject}))});
  context.QuietAlpha = context.window.QuietAlpha;
  vm.runInContext(source,context);
  return {api:context.QuietAlpha.BotSummaryStocks,context,pending,container};
}
test('multiple purchases aggregate quantities, purchase cost and current valuation by stock', () => {
  const {api} = harness();
  const rows = api.aggregate([trade(),trade({buyQty:3,buyPrice:110000}),trade({symbol:'028260',symbolName:'삼성물산',buyQty:1,buyPrice:366000,lastPrice:309500})]);
  assert.equal(rows.length,2);
  assert.equal(rows[0].name,'신한지주');
  assert.equal(rows[0].quantity,5);
  assert.equal(rows[0].buyAmount,530000);
  assert.equal(rows[0].marketValue,428500);
  assert.equal(rows[1].buyAmount,366000);
});
test('fractional quantities and existing API amount fields retain their values', () => {
  const {api} = harness();
  const row = api.aggregate([trade({symbol:'NVDA',buyQty:0.25,buyAmount:25.125,marketValue:30.375}),trade({symbol:'nvda',buyQty:0.125,buyAmount:15.5,marketValue:17.125})])[0];
  assert.equal(row.quantity,0.375);
  assert.equal(row.buyAmount,40.625);
  assert.equal(row.marketValue,47.5);
});
test('code aliases and unique legacy stock names join without combining different tickers', () => {
  const {api} = harness();
  const rows = api.aggregate([trade(),trade({symbol:'A055550'}),trade({symbol:'055550.KS',symbolName:'새 이름'}),trade({symbol:'',symbolName:'신한 지주'})]);
  assert.equal(rows.length,1); assert.equal(rows[0].quantity,8);
  const ambiguous = api.aggregate([trade({symbol:'AAA',symbolName:'동일 이름'}),trade({symbol:'BBB',symbolName:'동일 이름'}),trade({symbol:'',symbolName:'동일 이름'})]);
  assert.equal(ambiguous.length,3);
});
test('missing inputs do not silently produce partial totals; valid zero remains zero', () => {
  const {api} = harness();
  const row = api.aggregate([trade(),trade({lastPrice:null,buyPrice:null})])[0];
  assert.equal(row.quantity,4); assert.equal(row.buyAmount,null); assert.equal(row.marketValue,null);
  const noQty = api.aggregate([trade({buyQty:null})])[0];
  assert.equal(noQty.quantity,null); assert.equal(noQty.buyAmount,null);
  const zero = api.aggregate([trade({buyQty:0,buyPrice:null,lastPrice:null})])[0];
  assert.equal(zero.quantity,0); assert.equal(zero.buyAmount,0); assert.equal(zero.marketValue,0);
});
test('table shows the four requested columns and renders stock labels as text', () => {
  const {api,container} = harness();
  api.render(container,[trade({symbolName:'<img src=x onerror=alert(1)>'}),trade({symbol:'ZERO',buyQty:0}),trade({symbol:'UNKNOWN',lastPrice:null})],'2026-11-03 13:33');
  const nodes = all(container);
  assert.deepEqual(nodes.filter(n=>n.attrs.scope==='col').map(n=>n.textContent),['종목명','종목 수 (주)','총 매수액','총 평가액']);
  assert.ok(nodes.some(n=>n.textContent==='<img src=x onerror=alert(1)>'));
  assert.ok(nodes.some(n=>n.textContent==='미확인'));
  assert.ok(nodes.some(n=>n.textContent==='현재가 업데이트 2026-11-03 13:33'));
  assert.equal(nodes.filter(n=>n.tagName==='img').length,0);
});
test('each bot open queries its own endpoint and late responses cannot replace the selected bot', async () => {
  const {api,container,pending} = harness(), controller = api.bind(container);
  const first = controller.load('/api/bots-scenario/1/trades');
  const second = controller.load('/api/bots-scenario/2/trades');
  assert.equal(pending[0].options.signal.aborted,true);
  assert.equal(pending[1].url,'/api/bots-scenario/2/trades');
  pending[1].resolve({ok:true,json:async()=>({trades:[trade({symbolName:'두 번째 봇 종목'})]})}); await second;
  pending[0].resolve({ok:true,json:async()=>({trades:[trade({symbolName:'이전 봇 종목'})]})}); await first;
  assert.ok(all(container).some(n=>n.textContent==='두 번째 봇 종목'));
  assert.ok(!all(container).some(n=>n.textContent==='이전 봇 종목'));
});
test('empty, failed and cancelled loads are distinct and failed loads can be retried', async () => {
  const {api,container,pending} = harness(), controller = api.bind(container);
  const empty = controller.load('/empty'); pending[0].resolve({ok:true,json:async()=>({trades:[]})}); await empty;
  assert.ok(all(container).some(n=>n.textContent==='아직 매수한 종목이 없습니다.'));
  const failed = controller.load('/failed'); pending[1].resolve({ok:false}); await failed;
  assert.ok(all(container).some(n=>n.attrs.role==='alert'));
  const retry = all(container).find(n=>n.textContent==='다시 시도'); retry.listeners.click();
  assert.equal(pending[2].url,'/failed');
  controller.cancel(); pending[2].resolve({ok:true,json:async()=>({trades:[trade()]})});
  for(let i=0;i<5;i++) await Promise.resolve();
  assert.ok(!all(container).some(n=>n.tagName==='table'));
});
test('summary button loads its own purchases and closing invalidates the request', () => {
  const {context,container} = harness();
  const modal = new Element(), title = new Element(), close = new Element(), opener = new Element('button');
  modal.selectors = {'.bot-summary-stocks':container,'.close':close};
  opener.attrs={'data-bot-name':'선택한 봇','data-trades-url':'/api/bots-scenario/8/trades'};
  context.document.getElementById=id=>({scenarioSummaryModal:modal,scenarioSummaryBot:title})[id];
  context.document.querySelectorAll=()=>[opener];
  const loaded = []; let cancelled = 0;
  context.QuietAlpha.BotSummaryStocks.bind=()=>({load:url=>loaded.push(url),cancel:()=>cancelled++});
  vm.runInContext(botsSource,context); context.QuietAlpha.ScenarioSummary.init();
  opener.listeners.click();
  assert.equal(title.textContent,'선택한 봇');
  assert.deepEqual(loaded,['/api/bots-scenario/8/trades']);
  close.listeners.click(); assert.equal(cancelled,1); assert.equal(modal.classList.contains('on'),false);
});

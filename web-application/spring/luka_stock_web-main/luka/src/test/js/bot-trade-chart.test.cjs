const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');
const source = fs.readFileSync(path.join(__dirname, '../../main/webapp/resources/js/page/bot-trade-chart.js'), 'utf8');
const botsSource = fs.readFileSync(path.join(__dirname, '../../main/webapp/resources/js/page/bots.js'), 'utf8');
const DAY = 86400000;
const at = date => Date.parse(date + 'T00:00:00Z');
const trade = overrides => ({botId: 5, symbol: '055550', symbolName: '신한지주', buyPrice: 100000, buyQty: 1, buyAtDisplay: '2026-09-21 09:30', ...overrides});

function load(extra = {}) {
  const context = vm.createContext({window: {}, URLSearchParams, AbortController, setTimeout, clearTimeout, ...extra});
  context.window.QuietAlpha = {};
  context.QuietAlpha = context.window.QuietAlpha;
  vm.runInContext(source, context);
  return {api: context.QuietAlpha.BotTradeChart, context};
}

test('one purchase opens exactly one calendar week before and after the purchase', () => {
  const model = load().api.timeline(trade(), [trade()]);
  assert.equal(model.from, at('2026-09-14'));
  assert.equal(model.to, at('2026-09-28'));
  assert.equal(model.market, 'DOMESTIC');
});
test('later purchases extend the range and keep each purchase, independent of row order', () => {
  const purchases = [trade({buyAtDisplay: '2026-10-12 09:30'}), trade(), trade({buyAtDisplay: '2026-09-25 09:30'})];
  const model = load().api.timeline(purchases[0], purchases);
  assert.equal(model.from, at('2026-09-14'));
  assert.equal(model.to, at('2026-10-19'));
  assert.equal(model.groups.size, 3);
  assert.equal(model.count, 3);
});
test('only the clicked stock and bot are used, including normalized domestic tickers', () => {
  const model = load().api.timeline(trade(), [trade(), trade({symbol: 'KRX:055550'}), trade({symbol: '028260'}), trade({botId: 9})]);
  assert.equal(model.count, 2);
});
test('overseas ticker is used instead of a common chart default', () => {
  const item = trade({symbol: 'NASDAQ:NVDA', symbolName: '엔비디아'});
  const model = load().api.timeline(item, [item]);
  assert.equal(model.symbol, 'NASDAQ:NVDA');
  assert.equal(model.market, 'OVERSEAS');
});
test('same-day purchases share one date marker without losing time, quantity or price', () => {
  const items = [trade({buyAtDisplay: '2026-09-21 14:30', buyQty: 2}), trade()];
  const model = load().api.timeline(items[0], items);
  assert.equal(model.groups.size, 1);
  assert.equal(model.groups.get(at('2026-09-21'))[0].buyAtDisplay, '2026-09-21 09:30');
  assert.equal(model.groups.get(at('2026-09-21'))[1].buyQty, 2);
});
test('invalid dates are not rolled into another month and missing ticker never falls back to AAPL', () => {
  const api = load().api;
  assert.throws(() => api.timeline(trade({buyAtDisplay: '2026-02-30'}), [trade({buyAtDisplay: '2026-02-30'})]), /매수 날짜/);
  assert.throws(() => api.timeline(trade({symbol: ''}), [trade({symbol: ''})]), /종목코드/);
});
test('name fallback recovers a ticker from another purchase of the same stock', () => {
  assert.equal(load().api.timeline(trade({symbol: '', symbolName: '신한 지주'}), [trade()]).symbol, '055550');
});
test('future one-week padding is preserved without manufacturing future prices or filling holidays', () => {
  const api = load().api;
  const model = api.timeline(trade({buyAtDisplay: '2026-11-03 09:30'}), [trade({buyAtDisplay: '2026-11-03 09:30'})]);
  assert.equal(model.to, at('2026-11-10'));
  const prices = api.pricesFrom({prices: [{date: '2026-10-30', close: 85700}, {date: '2026-11-02', close: 86000}, {date: '2026-11-03', close: null}]});
  assert.equal(prices.length, 2);
  assert.equal(prices[1].time - prices[0].time, 3 * DAY);
});

// Minimal DOM for the real dialog controller: no live account or DB writes.
class Element {
  constructor(tag = 'div') {
    this.tagName = tag; this.children = []; this.attrs = {}; this.listeners = {}; this.style = {}; this.textContent = '';
    this.clientWidth = 1050; this.offsetWidth = 300; this.offsetHeight = 80; this.isConnected = true;
    const names = new Set();
    this.classList = {add: n => names.add(n), remove: n => names.delete(n), contains: n => names.has(n)};
  }
  setAttribute(k, v) {this.attrs[k] = v;}
  getAttribute(k) {return this.attrs[k];}
  appendChild(n) {this.children.push(n); return n;}
  replaceChildren(...nodes) {this.children = nodes;}
  addEventListener(n, fn) {this.listeners[n] = fn;}
  querySelector(selector) {return this.selectors?.[selector] || null;}
  querySelectorAll() {return [];}
  focus() {this.focused = true;}
}
const all = element => [element, ...element.children.flatMap(all)];
function dialogHarness() {
  const popup = new Element(), body = new Element(), heading = new Element(), subtitle = new Element(), close = new Element(), dialog = new Element();
  popup.selectors = {'.bot-chart-body':body, h2:heading, '.bot-chart-subtitle':subtitle, '.close':close, '[role=dialog]':dialog};
  popup.attrs['data-price-url'] = '/api/stock-prices/history';
  const pending = [];
  const document = {body: {style: {overflow: 'auto'}}, createElement: tag => new Element(tag), createElementNS: (_, tag) => new Element(tag)};
  const {api, context} = load({document, fetch: (url, opts) => new Promise((resolve, reject) => pending.push({url, opts, resolve, reject}))});
  return {popup, body, heading, close, document, pending, controller:api.bind(popup), context};
}
const flush = async () => {for (let i = 0; i < 6; i++) await Promise.resolve();};
const history = {source: '한국투자증권 Open API', currency: 'KRW', prices: [{date:'2026-09-21', close:100000}, {date:'2026-09-22', close:101000}]};
test('dialog fetches clicked stock, draws daily prices and purchase circles with hover details', async () => {
  const h = dialogHarness(), item = trade();
  h.controller.open(item, [item], '국내 봇');
  assert.match(h.pending[0].url, /symbol=055550&market=DOMESTIC&from=2026-09-14/);
  h.pending[0].resolve({ok:true, json: async () => history}); await flush();
  const points = all(h.body).filter(e => e.attrs.class === 'bot-chart-buy');
  assert.equal(points.length, 1);
  const point = all(h.body).find(e => e.attrs['aria-label']?.includes('매수 1회'));
  point.listeners.mouseenter();
  const tip = all(h.body).find(e => e.className === 'bot-chart-tooltip');
  assert.equal(tip.hidden, false);
  assert.match(tip.children[1].textContent, /09:30 · 1주 · 매수단가 100,000/);
  point.listeners.mouseleave(); tip.listeners.mouseenter();
  assert.equal(tip.hidden, false); // Can move onto the tooltip to scroll many same-day purchases.
  tip.listeners.mouseleave(); assert.equal(tip.hidden, true);
});
test('purchase on a day without a quote has a distinct marker and no invented price', async () => {
  const h = dialogHarness(), item = trade({buyAtDisplay:'2026-09-20 09:30'});
  h.controller.open(item, [item], '봇');
  h.pending[0].resolve({ok:true, json:async () => history}); await flush();
  assert.equal(all(h.body).filter(e => e.attrs.class === 'bot-chart-buy is-missing').length, 1);
  assert.ok(all(h.body).some(e => e.attrs['aria-label']?.includes('해당일 시세 없음')));
});
test('changing stock ignores stale responses, closing aborts and restores page scroll', async () => {
  const h = dialogHarness();
  h.controller.open(trade(), [trade()], '봇');
  const second = trade({symbol:'028260', symbolName:'삼성물산'});
  h.controller.open(second, [second], '봇');
  assert.equal(h.pending[0].opts.signal.aborted, true);
  h.pending[0].resolve({ok:true, json:async () => history}); await flush();
  assert.equal(h.body.children[0].textContent, '일별 시세를 불러오는 중…');
  assert.match(h.heading.textContent, /삼성물산/);
  h.controller.close();
  h.pending[1].resolve({ok:true, json:async () => history}); await flush();
  assert.equal(h.popup.classList.contains('on'), false);
  assert.equal(h.document.body.style.overflow, 'auto');
});
test('chart click hides the trade-history popup and passes the selected row and bot trades', () => {
  const h = dialogHarness(), modal = new Element(), body = new Element(), title = new Element(), quoteAt = new Element(), tradeBox = new Element();
  modal.selectors = {'.trade-box':tradeBox, '.close':new Element()};
  const elements = {tradeModal:modal, tradeModalBody:body, tradeModalBot:title, tradeModalQuoteAt:quoteAt, tradeChartPopup:h.popup};
  h.context.document.getElementById = id => elements[id];
  h.context.document.querySelectorAll = () => [];
  const calls = [];
  h.context.QuietAlpha.BotTradeChart.bind = () => ({open:(...args) => calls.push(args), close:()=>{}});
  vm.runInContext(botsSource, h.context);
  h.context.QuietAlpha.BotDetail.init();
  modal.classList.add('on'); title.textContent = '국내 봇';
  const item = trade(), row = {tradeRecord:item}, button = {closest:() => row};
  body.listeners.click({target:{closest:()=>button}, preventDefault(){}, stopPropagation(){}});
  assert.equal(modal.classList.contains('on'), false);
  assert.equal(calls[0][0], item);
  assert.equal(calls[0][2], '국내 봇');
});

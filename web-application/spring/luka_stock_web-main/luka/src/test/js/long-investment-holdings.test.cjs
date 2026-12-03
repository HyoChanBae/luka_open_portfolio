const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../../main/webapp/resources/js/page/long-investment-holdings.js'), 'utf8');

class Node {
  constructor(tag = 'div') {
    this.tag = tag; this.children = []; this.attributes = {}; this.listeners = {}; this.style = {};
    this.hidden = false; this.disabled = false; this.value = ''; this._text = ''; this.parentNode = null; this.open = false;
  }
  set textContent(value) { this._text = String(value); this.children = []; }
  get textContent() { return this._text + this.children.map(child => child.textContent).join(''); }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return this.attributes[name] ?? null; }
  appendChild(child) { child.parentNode = this; this.children.push(child); return child; }
  replaceChildren(...children) { this._text = ''; this.children = []; children.forEach(child => this.appendChild(child)); }
  addEventListener(type, listener) { (this.listeners[type] ||= []).push(listener); }
  fire(type, target = this, properties = {}) { return Promise.all((this.listeners[type] || []).map(listener => listener({target, ...properties}))); }
  showModal() { this.open = true; }
  close() { this.open = false; return this.fire('close'); }
  getBoundingClientRect() { return {left: 100, top: 100, right: 600, bottom: 600}; }
  closest(selector) {
    const name = selector.slice(1, -1);
    for (let current = this; current; current = current.parentNode) if (current.getAttribute(name) !== null) return current;
    return null;
  }
}

function setup() {
  const ids = ['holdings', 'max', 'max-open', 'max-dialog', 'max-close', 'max-body', 'max-status', 'sector', 'focus-price', 'add-open', 'goal-years', 'goal-shares', 'years-view', 'shares-view', 'bar', 'progress', 'holdings-status', 'holdings-retry', 'goal-status', 'goal-save'];
  const nodes = Object.fromEntries(ids.map(id => [id, new Node(id === 'holdings' ? 'tbody' : 'div')]));
  const root = new Node(); root.querySelector = selector => nodes[selector.replace('#lt-', '')] || null;
  root.setAttribute('data-long-holdings-url', '/api/long-investment');
  root.setAttribute('data-long-stock-goal-url', '/api/long-investment/goals/stock');
  root.setAttribute('data-long-portfolio-goal-url', '/api/long-investment/goals/portfolio');
  root.setAttribute('data-accounts-url', '/all-accounts?div=REAL');
  const requests = [], navigation = [], documentElement = {style: {overflow: ''}};
  const context = {
    window: {QuietAlpha: {}, location: {assign: url => navigation.push(url)}}, AbortController,
    document: {createElement: tag => new Node(tag), documentElement},
    fetch: (url, options) => new Promise((resolve, reject) => requests.push({url, options, resolve, reject})),
    localStorage: {getItem() { throw new Error('must not read local data'); }, setItem() { throw new Error('must not save local data'); }}
  };
  vm.createContext(context); vm.runInContext(source, context);
  return {root, nodes, requests, navigation, documentElement, controller: context.window.QuietAlpha.LongInvestmentHoldings.create(root)};
}
const holding = override => ({stockKey: 'aapl-usd', stockName: '애플', shortCode: 'AAPL', marketScope: 'OVERSEAS', currencyCode: 'USD', quantity: 12.12345678, averagePrice: 180.1234, currentPrice: 190.2, marketValue: 2305.88, marketValueKrw: 3112938, costValue: 2183.71, profit: 122.17, profitRate: 5.59, quoteAsOf: '2026-11-11 15:30', fallbackCount: 0, maxQuantity: 15.5, maxQuantityAt: '2026-11-01 11:00', maxQuantitySource: 'SNAPSHOT', targetQuantity: 40, targetYears: 5, sector: '기술', memo: '목표 메모', memos: ['계좌 메모'], brokers: ['토스'], ...override});
const body = override => ({accountDiv: 'REAL', investmentTerm: 'LONG', goalSchemaReady: true, goalMessage: '', holdings: [holding()], goal: {targetQuantity: 100, targetYears: 10}, totalQuantity: 12.12345678, maxHistoryAvailable: true, maxHistoryMessage: '현재와 저장된 스냅샷 중 최대 보유 수량입니다.', ...override});
const flush = async () => { for (let i = 0; i < 20; i++) await Promise.resolve(); };
function respond(request, value, ok = true) { request.resolve({ok, json: async () => value}); }
async function loaded(h, value = body()) { const loading = h.controller.activate(); respond(h.requests.at(-1), value); await loading; }
function all(node, predicate) { return [node, ...node.children.flatMap(child => all(child, predicate))].filter(predicate); }
function inputs(h) { return all(h.nodes.holdings, node => node.tag === 'input'); }
function rowSave(h, key = 'aapl-usd') { return all(h.nodes.holdings, node => node.getAttribute('data-lt-goal-save') === key)[0]; }
async function edit(h, field, value, key = 'aapl-usd') {
  const input = inputs(h).find(node => node.getAttribute('data-lt-goal-key') === key && node.getAttribute('data-lt-goal-field') === field);
  input.value = value; await h.nodes.holdings.fire('input', input);
}

test('REAL LONG holdings are readonly, correctly formatted, and render untrusted names and memos as text', async () => {
  const h = setup(); await loaded(h, body({holdings: [holding({stockName: '<img src=x onerror=alert(1)>', memo: '<script>bad()</script>'})]}));
  assert.equal(h.requests[0].url, '/api/long-investment');
  assert.equal(h.requests[0].options.credentials, 'same-origin');
  const row = h.nodes.holdings.children[0];
  assert.equal(row.children.length, 13);
  assert.match(row.children[1].textContent, /<img src=x onerror=alert\(1\)>/);
  assert.match(row.children[2].textContent, /\$190\.20/);
  assert.equal(row.children[3].textContent, '12.12345678');
  assert.equal(row.children[4].textContent, '$180.1234');
  assert.equal(row.children[6].textContent, '+$122.17');
  assert.equal(row.children[7].textContent, '+5.59%');
  assert.match(row.children[8].textContent, /스냅샷 2026-11-01 11:00/);
  assert.equal(inputs(h).length, 2);
  assert.equal(all(row, item => item.tag === 'img' || item.tag === 'script').length, 0);
  assert.match(row.children[11].textContent, /메모 \(2\).*<script>bad\(\)<\/script>/);
  assert.match(h.nodes.progress.textContent, /현재 12.12345678주 \/ 100주 · 12.1%/);
  assert.equal(h.nodes.bar.style.width, '12.12345678%');
  assert.equal(h.nodes['goal-years'].value, '10');
});

test('loading, empty and failed responses never leave demo or stale rows and retry restores data', async () => {
  const h = setup(); const loading = h.controller.activate();
  assert.match(h.nodes.holdings.textContent, /불러오는 중/);
  assert.equal(h.nodes.holdings.children[0].children[0].getAttribute('colspan'), '13');
  assert.equal(h.nodes['focus-price'].disabled, true);
  respond(h.requests[0], body({holdings: [], totalQuantity: 0, goal: {}})); await loading;
  assert.match(h.nodes.holdings.textContent, /전체 탭에서 장기로 분류/);
  assert.equal(h.nodes['shares-view'].textContent, '—');
  assert.match(h.nodes.progress.textContent, /현재 0주 · 목표 주식 수 미설정/);
  const refresh = h.controller.refresh(); respond(h.requests[1], {message: '조회 오류'}, false); await refresh;
  assert.match(h.nodes['holdings-status'].textContent, /조회 오류/);
  assert.equal(h.nodes['holdings-retry'].hidden, false);
  const retry = h.nodes['holdings-retry'].fire('click'); respond(h.requests[2], body()); await retry;
  assert.equal(h.nodes['holdings-retry'].hidden, true);
  assert.match(h.nodes.holdings.textContent, /애플/);
});

test('mismatched account scope and repeated identity are rejected instead of showing unrelated holdings', async () => {
  for (const response of [body({accountDiv: 'VIRTUAL'}), body({investmentTerm: 'MID'}), body({holdings: [holding(), holding()]})]) {
    const h = setup(); await loaded(h, response);
    assert.match(h.nodes['holdings-status'].textContent, /장기 보유 종목 응답/);
    assert.doesNotMatch(h.nodes.holdings.textContent, /애플/);
    assert.equal(h.nodes['goal-save'].disabled, true);
  }
});

test('late responses after horizon switch or newer refresh cannot replace active page data', async () => {
  const h = setup(); const old = h.controller.activate();
  h.controller.deactivate();
  assert.equal(h.requests[0].options.signal.aborted, true);
  for (const id of ['goal-years', 'goal-shares', 'sector', 'focus-price']) assert.equal(h.nodes[id].disabled, false);
  h.nodes.holdings.textContent = '중기 보유 종목'; h.nodes['goal-years'].value = '12';
  respond(h.requests[0], body()); await old;
  assert.equal(h.nodes.holdings.textContent, '중기 보유 종목');
  assert.equal(h.nodes['goal-years'].value, '12');
  const first = h.controller.activate(), second = h.controller.refresh();
  assert.equal(h.requests[1].options.signal.aborted, true);
  respond(h.requests[2], body({holdings: [holding({stockName: '최신'})]})); await second;
  respond(h.requests[1], body({holdings: [holding({stockName: '이전'})]})); await first;
  assert.match(h.nodes.holdings.textContent, /최신/); assert.doesNotMatch(h.nodes.holdings.textContent, /이전/);
});

test('unavailable goal schema keeps holdings visible and disables actual save until refreshed after DDL', async () => {
  const h = setup(); await loaded(h, body({goalSchemaReady: false, goalMessage: 'DDL 반영이 필요합니다.'}));
  assert.match(h.nodes.holdings.textContent, /애플/); assert.match(h.nodes['goal-status'].textContent, /DDL 반영/);
  assert.match(h.nodes['holdings-status'].textContent, /DDL 반영/);
  assert.equal(inputs(h).every(input => input.disabled), true);
  assert.equal(rowSave(h).disabled, true); assert.equal(h.nodes['goal-save'].disabled, true);
  await h.nodes['goal-save'].fire('click'); await h.nodes.holdings.fire('click', rowSave(h));
  assert.equal(h.requests.length, 1);
  const refresh = h.controller.refresh(); respond(h.requests[1], body()); await refresh;
  assert.equal(inputs(h).some(input => input.disabled), false);
});

test('unknown quotes explicitly show fallback, fractional quantities and currency-separated server rows remain intact', async () => {
  const h = setup(); await loaded(h, body({holdings: [
    holding({currentPrice: null, marketValue: 2183.71, profit: 0, profitRate: 0, fallbackCount: 2, quoteAsOf: null, maxQuantitySource: 'CURRENT'}),
    holding({stockKey: 'aapl-krw', currencyCode: 'KRW', currentPrice: 270000, averagePrice: 260000.1234, quantity: 0.00000001, profit: -10000, profitRate: -3.5, maxQuantitySource: 'snapshot'})
  ]}));
  const rows = h.nodes.holdings.children;
  assert.equal(rows.length, 2);
  assert.equal(rows[0].children[2].textContent, '미확인');
  assert.match(rows[0].children[5].textContent, /현재가 미확인 2건 · 평균단가 기준 포함/);
  assert.match(rows[0].children[8].textContent, /현재 보유 기준/);
  assert.equal(rows[1].children[2].children[0].textContent, '270,000원');
  assert.equal(rows[1].children[3].textContent, '0.00000001');
  assert.equal(rows[1].children[4].textContent, '260,000.1234원');
  assert.equal(rows[1].children[6].textContent, '-10,000원');
  assert.equal(rows[1].children[7].textContent, '-3.50%');
  assert.match(rows[1].children[8].textContent, /스냅샷 2026-11-01/);
});

test('quote timestamps convert UTC and offset ISO to KST, retain plain KST, and label invalid values honestly', async () => {
  const times = [
    ['2026-11-11T01:00:00Z', '2026-11-11 10:00:00 (한국시간)'],
    ['2026-11-11T18:30:00Z', '2026-11-12 03:30:00 (한국시간)'],
    ['2026-11-11T10:00:00+09:00', '2026-11-11 10:00:00 (한국시간)'],
    ['2026-11-11 10:00', '2026-11-11 10:00 (한국시간)'],
    ['2026-11-11 10:00:13', '2026-11-11 10:00:13 (한국시간)'],
    ['invalid date', '시세 조회시각 미확인'],
    ['2026-02-30T01:00:00Z', '시세 조회시각 미확인'],
    ['2026-11-11 25:00', '시세 조회시각 미확인'],
    ['2026-11-11T01:00:00+99:00', '시세 조회시각 미확인']
  ];
  const h = setup();
  await loaded(h, body({holdings: times.map(([quoteAsOf], index) => holding({stockKey: String(index), quoteAsOf}))}));
  h.nodes.holdings.children.forEach((row, index) => assert.equal(row.children[2].children[1].textContent, times[index][1]));
  assert.match(h.nodes.max.textContent, /스냅샷 2026-11-01 11:00/);
  assert.match(h.nodes.max.textContent, /AAPL · USD/);
});

test('stock goals save explicitly with preserved metadata, canonical reload and exact decimal payload', async () => {
  const h = setup(); await loaded(h);
  await edit(h, 'targetQuantity', '1,234.12345678'); await edit(h, 'targetYears', '7');
  assert.equal(h.requests.length, 1);
  const saving = h.nodes.holdings.fire('click', rowSave(h));
  assert.equal(h.requests[1].url, '/api/long-investment/goals/stock');
  assert.equal(h.requests[1].options.method, 'POST');
  assert.deepEqual(JSON.parse(h.requests[1].options.body), {targetQuantity: '1234.12345678', targetYears: 7, stockKey: 'aapl-usd', sector: '기술', memo: '목표 메모'});
  assert.equal(inputs(h).every(input => input.disabled), true);
  respond(h.requests[1], {ok: true}); await flush();
  assert.equal(h.requests[2].url, '/api/long-investment');
  respond(h.requests[2], body({holdings: [holding({targetQuantity: 1234.12345678, targetYears: 7})]})); await saving;
  assert.equal(inputs(h)[0].value, '1,234.12345678'); assert.equal(inputs(h)[1].value, '7');
  assert.match(h.nodes.holdings.textContent, /저장되었습니다/);
});

test('failed save and current-price refresh preserve drafts, including across other horizons', async () => {
  const h = setup(); await loaded(h);
  await edit(h, 'targetQuantity', '888.00000001');
  h.nodes['goal-shares'].value = '5,000'; await h.nodes['goal-shares'].fire('input');
  const saving = h.nodes.holdings.fire('click', rowSave(h)); respond(h.requests[1], {message: '일시 오류'}, false); await saving;
  assert.equal(inputs(h)[0].value, '888.00000001'); assert.match(h.nodes['goal-status'].textContent, /일시 오류/);
  const refresh = h.controller.refresh(); respond(h.requests[2], body({holdings: [holding({currentPrice: 200})]})); await refresh;
  assert.equal(inputs(h)[0].value, '888.00000001'); assert.equal(h.nodes['goal-shares'].value, '5,000');
  assert.match(h.nodes.holdings.textContent, /\$200\.00/);
  h.controller.deactivate(); h.nodes['goal-shares'].value = '900'; await h.nodes['goal-shares'].fire('input');
  const reload = h.controller.activate(); respond(h.requests[3], body()); await reload;
  assert.equal(inputs(h)[0].value, '888.00000001'); assert.equal(h.nodes['goal-shares'].value, '5,000');
});

test('portfolio goals accept blank as null and confirmed progress only changes on server reload', async () => {
  const h = setup(); await loaded(h);
  h.nodes['goal-shares'].value = '1,000'; await h.nodes['goal-shares'].fire('input');
  h.nodes['goal-years'].value = ''; await h.nodes['goal-years'].fire('input');
  assert.equal(h.nodes['shares-view'].textContent, '100');
  const saving = h.nodes['goal-save'].fire('click');
  assert.deepEqual(JSON.parse(h.requests[1].options.body), {targetQuantity: '1000', targetYears: null});
  respond(h.requests[1], {ok: true}); await flush();
  respond(h.requests[2], body({goal: {targetQuantity: 1000, targetYears: null}})); await saving;
  assert.equal(h.nodes['shares-view'].textContent, '1,000'); assert.equal(h.nodes['years-view'].textContent, '—');
  assert.equal(h.nodes['goal-years'].value, ''); assert.match(h.nodes.progress.textContent, /\/ 1,000주 · 1.2%/);
});

test('invalid goal bounds, precision, fractional years and malformed grouping are rejected without POST', async () => {
  const h = setup(); await loaded(h);
  for (const value of ['-1', '1.000000001', '1000000000000.00000001', '1000000000001', '1e4', '1,23']) {
    await edit(h, 'targetQuantity', value); await h.nodes.holdings.fire('click', rowSave(h));
    assert.equal(h.requests.length, 1); assert.match(h.nodes['goal-status'].textContent, /목표 주식 수/);
  }
  await edit(h, 'targetQuantity', '');
  for (const value of ['1.5', '101', '-1', 'Infinity']) {
    await edit(h, 'targetYears', value); await h.nodes.holdings.fire('click', rowSave(h));
    assert.equal(h.requests.length, 1); assert.match(h.nodes['goal-status'].textContent, /0~100 사이의 정수/);
  }
  await edit(h, 'targetYears', '0');
  const saving = h.nodes.holdings.fire('click', rowSave(h));
  assert.deepEqual(JSON.parse(h.requests[1].options.body), {targetQuantity: null, targetYears: 0, stockKey: 'aapl-usd', sector: '기술', memo: '목표 메모'});
  respond(h.requests[1], {message: 'test failure'}, false); await saving;
});

test('aborted save cannot update another horizon and its draft is retained for reconciling with the server', async () => {
  const h = setup(); await loaded(h); await edit(h, 'targetQuantity', '55');
  const saving = h.nodes.holdings.fire('click', rowSave(h)); h.controller.deactivate();
  assert.equal(h.requests[1].options.signal.aborted, true);
  h.nodes.holdings.textContent = '중기 데이터'; respond(h.requests[1], {ok: true}); await saving;
  assert.equal(h.nodes.holdings.textContent, '중기 데이터'); assert.equal(h.requests.length, 2);
  const reload = h.controller.activate(); respond(h.requests[2], body()); await reload;
  assert.equal(inputs(h)[0].value, '55'); assert.equal(rowSave(h).disabled, false);
});

test('sector choices only use actual saved sectors and manage link is active only for long holdings', async () => {
  const h = setup(); await loaded(h, body({holdings: [holding(), holding({stockKey: 'second', stockName: '두 번째', sector: null})]}));
  assert.deepEqual(h.nodes.sector.children.map(option => option.textContent), ['전체 섹터', '기술']);
  h.nodes.sector.value = '기술'; await h.nodes.sector.fire('change');
  assert.equal(h.nodes.holdings.children.length, 1); assert.doesNotMatch(h.nodes.holdings.textContent, /두 번째/);
  await h.nodes['add-open'].fire('click'); assert.deepEqual(h.navigation, ['/all-accounts?div=REAL']);
  h.controller.deactivate(); await h.nodes['add-open'].fire('click'); assert.equal(h.navigation.length, 1);
});

function maxRows(h) { return all(h.nodes.max, node => String(node.className || '').split(/\s+/).includes('lt-rowline')); }
function namesIn(nodes, holdings) { return nodes.map(node => holdings.find(row => node.textContent.includes(row.stockName)).stockName); }

test('maximum holdings card shows five ranked by KRW valuation and full popup preserves current and maximum quantities', async () => {
  const holdings = [
    holding({stockKey: 'low', stockName: '작은 국내', currencyCode: 'KRW', marketValue: 1000, marketValueKrw: 1000, quantity: 900, maxQuantity: 1000}),
    holding({stockKey: 'usd-first', stockName: '해외 선두', currencyCode: 'USD', marketValue: 500, marketValueKrw: 700000, quantity: 1.25, maxQuantity: 3.75}),
    holding({stockKey: 'krw-second', stockName: '국내 두 번째', currencyCode: 'KRW', marketValue: 600000, marketValueKrw: 600000}),
    holding({stockKey: 'usd-third', stockName: '해외 세 번째', currencyCode: 'USD', marketValue: 400, marketValueKrw: 500000}),
    holding({stockKey: 'krw-fourth', stockName: '국내 네 번째', currencyCode: 'KRW', marketValue: 400000, marketValueKrw: 400000}),
    holding({stockKey: 'usd-fifth', stockName: '해외 다섯 번째', currencyCode: 'USD', marketValue: 200, marketValueKrw: 300000}),
    holding({stockKey: 'krw-sixth', stockName: '국내 여섯 번째', currencyCode: 'KRW', marketValue: 2000, marketValueKrw: 2000})
  ];
  const originalOrder = holdings.map(row => row.stockKey), h = setup(); await loaded(h, body({holdings}));
  const expected = ['해외 선두', '국내 두 번째', '해외 세 번째', '국내 네 번째', '해외 다섯 번째', '국내 여섯 번째', '작은 국내'];
  assert.deepEqual(namesIn(maxRows(h), holdings), expected.slice(0, 5));
  assert.match(maxRows(h)[0].textContent, /700,000원/);
  assert.match(maxRows(h)[0].textContent, /최대.*3.75/);
  assert.match(maxRows(h)[0].textContent, /현재.*1.25/);
  assert.deepEqual(holdings.map(row => row.stockKey), originalOrder);
  assert.deepEqual(namesIn(h.nodes.holdings.children, holdings), holdings.map(row => row.stockName));
  await edit(h, 'targetQuantity', '99.00000001', 'low'); h.controller.render();
  assert.equal(inputs(h).find(input => input.getAttribute('data-lt-goal-key') === 'low').value, '99.00000001');
  assert.deepEqual(namesIn(h.nodes.holdings.children, holdings), holdings.map(row => row.stockName));
  await h.nodes['max-open'].fire('click');
  assert.equal(h.nodes['max-dialog'].open, true);
  assert.equal(h.requests.length, 1, 'opening the full list reuses the canonical holdings response');
  assert.equal(h.nodes['max-body'].children.length, 7);
  assert.deepEqual(namesIn(h.nodes['max-body'].children, holdings), expected);
  const first = h.nodes['max-body'].children[0];
  assert.equal(first.children.length, 6);
  assert.match(first.children[2].textContent, /700,000원/);
  assert.match(first.children[3].textContent, /1.25/);
  assert.match(first.children[4].textContent, /3.75/);
  assert.match(first.children[5].textContent, /스냅샷 2026-11-01/);
});

test('unknown KRW valuations are excluded from top five but retained last in full list while zero remains ranked', async () => {
  const holdings = [
    holding({stockKey: 'unknown', stockName: '평가금액 없음', marketValueKrw: null, marketValue: 999999999}),
    holding({stockKey: 'zero', stockName: '평가금액 영', marketValueKrw: 0, marketValue: 0}),
    holding({stockKey: 'missing', stockName: '필드 없음', marketValueKrw: undefined}),
    holding({stockKey: 'known', stockName: '평가금액 있음', marketValueKrw: 10000, fallbackCount: 1, currentPrice: null})
  ];
  const h = setup(); await loaded(h, body({holdings}));
  assert.deepEqual(namesIn(maxRows(h), holdings), ['평가금액 있음', '평가금액 영']);
  assert.match(maxRows(h)[1].textContent, /0원/);
  assert.match(maxRows(h)[0].textContent, /평균단가.*기준/);
  await h.nodes['max-open'].fire('click');
  const rows = h.nodes['max-body'].children;
  assert.equal(rows.length, 4);
  assert.deepEqual(namesIn(rows.slice(0, 2), holdings), ['평가금액 있음', '평가금액 영']);
  assert.deepEqual(new Set(namesIn(rows.slice(2), holdings)), new Set(['평가금액 없음', '필드 없음']));
  assert.match(rows[2].children[2].textContent, /—|미확인/);
  assert.match(rows[3].children[2].textContent, /—|미확인/);
  assert.match(h.nodes['max-status'].textContent, /미확인/);
});

test('equal valuation ranks consistently by name then stock key and maximum list ignores sector filtering', async () => {
  const holdings = [
    holding({stockKey: 'tie-b', stockName: '동일 이름', shortCode: 'TIE-B', marketValueKrw: 1000, sector: '바이오'}),
    holding({stockKey: 'last', stockName: '하나 더', marketValueKrw: 500, sector: '바이오'}),
    holding({stockKey: 'tie-a', stockName: '동일 이름', shortCode: 'TIE-A', marketValueKrw: 1000, sector: '기술'}),
    holding({stockKey: 'first', stockName: '가나다', shortCode: 'FIRST', marketValueKrw: 1000, sector: '기술'})
  ];
  const h = setup(); await loaded(h, body({holdings}));
  const before = maxRows(h).map(row => row.textContent);
  assert.match(before[0], /FIRST/); assert.match(before[1], /TIE-A/); assert.match(before[2], /TIE-B/);
  h.nodes.sector.value = '기술'; await h.nodes.sector.fire('change');
  assert.equal(h.nodes.holdings.children.length, 2);
  assert.deepEqual(maxRows(h).map(row => row.textContent), before);
  await h.nodes['max-open'].fire('click');
  assert.equal(h.nodes['max-body'].children.length, 4);
  assert.match(h.nodes['max-body'].children[1].children[1].textContent, /TIE-A/);
  assert.match(h.nodes['max-body'].children[2].children[1].textContent, /TIE-B/);
});

test('native maximum-list dialog restores scrolling on close and deactivation and cannot reopen in other horizons', async () => {
  const h = setup(); h.documentElement.style.overflow = 'scroll'; await loaded(h);
  await h.nodes['max-open'].fire('click');
  assert.equal(h.nodes['max-dialog'].open, true); assert.equal(h.documentElement.style.overflow, 'hidden');
  await h.nodes['max-close'].fire('click');
  assert.equal(h.nodes['max-dialog'].open, false); assert.equal(h.documentElement.style.overflow, 'scroll');
  await h.nodes['max-open'].fire('click'); await h.nodes['max-dialog'].close();
  assert.equal(h.documentElement.style.overflow, 'scroll', 'native Escape close also emits close and restores overflow');
  await h.nodes['max-open'].fire('click'); h.controller.deactivate(); await flush();
  assert.equal(h.nodes['max-dialog'].open, false); assert.equal(h.documentElement.style.overflow, 'scroll');
  await h.nodes['max-open'].fire('click'); assert.equal(h.nodes['max-dialog'].open, false);
  const reloading = h.controller.activate(); respond(h.requests[1], body()); await reloading;
  await h.nodes['max-open'].fire('click'); assert.equal(h.nodes['max-dialog'].open, true);
  await h.nodes['max-close'].fire('click');
});

test('maximum list handles empty/loading/failure without stale data and refresh updates an already open popup', async () => {
  const h = setup(); const loading = h.controller.activate();
  assert.equal(h.nodes['max-open'].disabled, true);
  await h.nodes['max-open'].fire('click'); assert.equal(h.nodes['max-dialog'].open, false);
  respond(h.requests[0], body({holdings: [], totalQuantity: 0})); await loading;
  assert.equal(h.nodes['max-open'].disabled, true); assert.match(h.nodes.max.textContent, /기록이 없습니다/);
  const refresh = h.controller.refresh(); respond(h.requests[1], body()); await refresh;
  await h.nodes['max-open'].fire('click'); assert.equal(h.nodes['max-dialog'].open, true);
  const failed = h.controller.refresh();
  assert.match(h.nodes['max-status'].textContent, /불러오는 중/);
  assert.doesNotMatch(h.nodes['max-body'].textContent, /애플/);
  assert.equal(h.nodes['max-body'].children[0].children[0].getAttribute('colspan'), '6');
  respond(h.requests[2], {message: '시세 조회 실패'}, false); await failed;
  assert.match(h.nodes['max-status'].textContent, /시세 조회 실패/);
  assert.match(h.nodes.max.textContent, /불러오지 못했습니다/);
  assert.equal(h.nodes['max-open'].disabled, true);
  const retry = h.controller.refresh();
  respond(h.requests[3], body({holdings: [holding({stockName: '새 보유 종목'})]})); await retry;
  assert.match(h.nodes['max-body'].textContent, /새 보유 종목/);
  assert.equal(h.nodes['max-dialog'].open, true);
  await h.nodes['max-close'].fire('click'); assert.equal(h.documentElement.style.overflow, '');
});

test('maximum popup keeps all-unknown holdings available and closes only clicks outside native dialog bounds', async () => {
  const h = setup(); await loaded(h, body({holdings: [holding({marketValueKrw: null})]}));
  assert.equal(maxRows(h).length, 0); assert.equal(h.nodes['max-open'].disabled, false);
  assert.match(h.nodes.max.textContent, /평가금액 미확인/);
  await h.nodes['max-open'].fire('click');
  assert.equal(h.nodes['max-body'].children.length, 1); assert.match(h.nodes['max-body'].textContent, /애플/);
  await h.nodes['max-dialog'].fire('click', h.nodes['max-dialog'], {clientX: 300, clientY: 300});
  assert.equal(h.nodes['max-dialog'].open, true);
  await h.nodes['max-dialog'].fire('click', h.nodes['max-body'], {clientX: 10, clientY: 10});
  assert.equal(h.nodes['max-dialog'].open, true);
  await h.nodes['max-dialog'].fire('click', h.nodes['max-dialog'], {clientX: 10, clientY: 10});
  assert.equal(h.nodes['max-dialog'].open, false); assert.equal(h.documentElement.style.overflow, '');
});

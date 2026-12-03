const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../../main/webapp/resources/js/page/long-investment-portfolio.js'), 'utf8');

class Node {
  constructor(tag = 'div') {
    this.tag = tag; this.textContent = ''; this.children = []; this.attributes = {};
    this.hidden = false; this.readOnly = false; this.listeners = {};
    const styles = {}; const classes = new Set();
    this.style = {setProperty: (k, v) => { styles[k] = v; }, removeProperty: k => { delete styles[k]; }, getPropertyValue: k => styles[k]};
    this.classList = {toggle: (k, on) => on ? classes.add(k) : classes.delete(k), remove: k => classes.delete(k), contains: k => classes.has(k)};
  }
  setAttribute(k, v) { this.attributes[k] = String(v); }
  getAttribute(k) { return this.attributes[k] ?? null; }
  removeAttribute(k) { delete this.attributes[k]; }
  replaceChildren(...children) { this.children = children; }
  appendChild(node) { this.children.push(node); return node; }
  addEventListener(event, listener) { this.listeners[event] = listener; }
}

function setup(options = {}) {
  const nodes = {};
  const ids = ['cash', 'principal', 'market', 'profit', 'return', 'return-hero', 'donut', 'weight', 'cash-legend', 'stock-legend', 'high', 'low', 'spark', 'linked-status', 'linked-refresh', 'cash-note', 'snapshot-note', 'snapshot-dates', 'snapshot-empty', 'return-title', 'cash-copy', 'report', 'avoided'];
  ids.forEach(id => { nodes[id] = new Node(id === 'spark' ? 'svg' : 'div'); });
  const root = new Node(); root.querySelector = id => nodes[id.replace('#lt-', '')] || null;
  root.setAttribute('data-summary-url', '/summary'); root.setAttribute('data-snapshots-url', '/snapshots');
  const requests = [];
  const history = {updates: [], closeCount: 0, createCount: 0, retry: null, root: null};
  const quietAlpha = {};
  if (options.history) quietAlpha.LongInvestmentHistory = {
    create: (historyRoot, handlers) => {
      history.createCount++;
      history.root = historyRoot;
      history.retry = handlers.retry;
      return {
        update: (rows, state) => { history.updates.push({rows, state}); },
        close: () => { history.closeCount++; }
      };
    }
  };
  const context = {
    window: {QuietAlpha: quietAlpha}, AbortController,
    document: {createElement: tag => new Node(tag), createElementNS: (_, tag) => new Node(tag)},
    fetch: (url, options) => new Promise((resolve, reject) => requests.push({url, options, resolve, reject}))
  };
  vm.createContext(context); vm.runInContext(source, context);
  const api = context.window.QuietAlpha.LongInvestmentPortfolio;
  return {nodes, root, requests, history, api, controller: api.create(root)};
}
const summary = values => ({plannedAmountKrw: 10000000, purchaseAmountKrw: 6000000, remainingPlanKrw: 4000000, marketValueKrw: 6600000, profitKrw: 600000, profitRate: 10, costFallbackCount: 0, holdingCount: 2, ...values});
const snapshot = (value, date = '2026-11-11 10:00', id = 1, accountDiv = 'REAL') => ({profitRate: value, snapshotAt: date, snapshotId: id, accountDiv});
const flush = async () => { for (let i = 0; i < 12; i++) await Promise.resolve(); };
function respond(request, data, ok = true) { request.resolve({ok, json: async () => data}); }
async function loaded(h, data = summary(), snapshots = []) {
  const loading = h.controller.activate(20); await flush();
  respond(h.requests[0], data); respond(h.requests[1], snapshots); await loading;
}

test('snapshot returns retain zero and losses, exclude invalid dates, missing values and other account divisions, then sort by time and id', () => {
  const h = setup();
  const data = h.api.points([
    snapshot(8, '2026-11-11 10:00', 3), snapshot(0, '2026-11-10 10:00', 2),
    snapshot(-4, '2026-11-09 10:00'), snapshot(6, '2026-11-11 10:00', 2),
    snapshot(null), snapshot(''), snapshot(999, '2026-11-11 10:00', 9, 'SCENARIO'),
    snapshot(50, '2026-02-30 10:00'), snapshot(true), snapshot(7, '2026-11-11 25:00')
  ]);
  assert.deepEqual(Array.from(data, p => p.value), [-4, 0, 6, 8]);
  assert.equal(data[1].time, Date.parse('2026-11-10T10:00:00+09:00'));
});

test('live cards use remaining plan and purchase cost; assumed avoided loss never changes actual profit', async () => {
  const h = setup(); await loaded(h);
  assert.deepEqual(h.requests.map(r => r.url), ['/summary?div=REAL', '/snapshots?div=REAL']);
  assert.equal(h.nodes.cash.value, '4,000,000'); assert.equal(h.nodes.principal.value, '10,000,000');
  assert.equal(h.nodes.cash.readOnly, true); assert.equal(h.nodes.principal.readOnly, true);
  assert.equal(h.nodes.weight.textContent, '40.0%'); assert.equal(h.nodes.donut.style.getPropertyValue('--p'), '40');
  assert.equal(h.nodes['stock-legend'].textContent, '6,000,000원 (60.0%)');
  assert.equal(h.nodes.profit.textContent, '+600,000원'); assert.equal(h.nodes.return.textContent, '+10.00%');
  assert.equal(h.nodes.avoided.textContent, '+800,000원');
  h.controller.render(50);
  assert.equal(h.nodes.avoided.textContent, '+2,000,000원'); assert.equal(h.nodes.profit.textContent, '+600,000원');
  assert.match(h.nodes['cash-copy'].children.map(p => p.textContent).join(''), /실제 수익률에 포함하지 않습니다/);
  assert.match(h.nodes.report.children[0].textContent, /구매금액 대비 수익률은 \+10.00%/);
});

test('chart uses saved cumulative rates without compounding, real extrema and elapsed time spacing', async () => {
  const h = setup();
  await loaded(h, summary(), [snapshot(10, '2026-11-01 00:00', 1), snapshot(-5, '2026-11-02 00:00', 2), snapshot(20, '2026-11-11 00:00', 3)]);
  assert.equal(h.nodes['return-hero'].textContent, '+20.00%');
  assert.equal(h.nodes.high.textContent, '+20.00%'); assert.equal(h.nodes.low.textContent, '-5.00%');
  assert.equal(h.nodes.spark.children.filter(n => n.tag === 'path').length, 1);
  const circles = h.nodes.spark.children.filter(n => n.tag === 'circle');
  assert.equal(Number(circles[0].getAttribute('cx')), 8);
  assert.equal(Number(circles[1].getAttribute('cx')), 28.400000000000002);
  assert.equal(Number(circles[2].getAttribute('cx')), 212);
  assert.match(h.nodes['snapshot-dates'].textContent, /2026-11-01 00:00 ~ 2026-11-11 00:00/);
});

test('a single zero snapshot is a zero dot, while missing rates are excluded and explicitly counted', async () => {
  const h = setup();
  await loaded(h, summary(), [snapshot(0, '2026-11-10 10:00'), snapshot(null, '2026-11-11 10:00', 2)]);
  assert.equal(h.nodes['return-hero'].textContent, '0.00%');
  assert.equal(h.nodes.high.textContent, '0.00%'); assert.equal(h.nodes.low.textContent, '0.00%');
  assert.equal(h.nodes.spark.children.filter(n => n.tag === 'path').length, 0);
  const circle = h.nodes.spark.children[0];
  assert.equal(circle.tag, 'circle'); assert.equal(Number(circle.getAttribute('cx')), 110);
  assert.equal(Number(circle.getAttribute('cy')), 32);
  assert.match(h.nodes['snapshot-note'].textContent, /2026-11-10 10:00/);
  assert.match(h.nodes['snapshot-note'].textContent, /1개는 제외/);
});

test('negative remaining plan stays negative and unknown plan never becomes zero or a misleading donut', async () => {
  const h = setup(); await loaded(h, summary({purchaseAmountKrw: 12000000, remainingPlanKrw: -2000000}));
  assert.equal(h.nodes.cash.value, '-2,000,000'); assert.equal(h.nodes.weight.textContent, '—');
  assert.equal(h.nodes.donut.classList.contains('is-unknown'), true);
  assert.equal(h.nodes.donut.style.getPropertyValue('--p'), undefined);
  assert.match(h.nodes['cash-note'].textContent, /계획금액 초과/);
  assert.equal(h.nodes.avoided.textContent, '0원');
  const reload = h.controller.refresh(); await flush();
  respond(h.requests[2], summary({plannedAmountKrw: null, remainingPlanKrw: null})); respond(h.requests[3], []); await reload;
  assert.equal(h.nodes.principal.value, '—'); assert.equal(h.nodes.cash.value, '—');
  assert.equal(h.nodes['return-hero'].textContent, '—'); assert.equal(h.nodes.spark.children.length, 0);
  assert.equal(h.nodes.spark.getAttribute('hidden'), '');
});

test('partial fetch failure keeps the successful source, shows retry, and refresh clears obsolete values', async () => {
  const h = setup(); const loading = h.controller.activate(20); await flush();
  respond(h.requests[0], {}, false); respond(h.requests[1], [snapshot(7)]); await loading;
  assert.equal(h.nodes.cash.value, '—'); assert.equal(h.nodes['return-hero'].textContent, '+7.00%');
  assert.equal(h.nodes['linked-refresh'].textContent, '다시 시도');
  assert.match(h.nodes['linked-status'].textContent, /계좌 요약 조회 실패/);
  const retry = h.nodes['linked-refresh'].listeners.click(); await flush();
  assert.equal(h.nodes['return-hero'].textContent, '—');
  respond(h.requests[2], summary()); respond(h.requests[3], [], true); await retry;
  assert.equal(h.nodes.cash.value, '4,000,000'); assert.equal(h.nodes['return-hero'].textContent, '—');
  assert.equal(h.nodes['linked-refresh'].disabled, false);
  assert.match(h.nodes['snapshot-empty'].textContent, /저장된 실제 계좌 스냅샷이 없습니다/);
});

test('deactivation restores inputs and stale responses cannot overwrite another horizon or a newer request', async () => {
  const h = setup(); const old = h.controller.activate(20); await flush();
  h.controller.deactivate();
  assert.equal(h.requests[0].options.signal.aborted, true);
  assert.equal(h.nodes.cash.readOnly, false); assert.equal(h.nodes.principal.readOnly, false);
  assert.equal(h.nodes.spark.getAttribute('hidden'), null);
  h.nodes.cash.value = '중기 데이터'; h.nodes['return-hero'].textContent = '중기 수익률';
  respond(h.requests[0], summary()); respond(h.requests[1], [snapshot(999)]); await old;
  assert.equal(h.nodes.cash.value, '중기 데이터'); assert.equal(h.nodes['return-hero'].textContent, '중기 수익률');
  const first = h.controller.activate(20); await flush(); const second = h.controller.refresh(); await flush();
  respond(h.requests[4], summary({remainingPlanKrw: 1234})); respond(h.requests[5], [snapshot(2)]); await second;
  respond(h.requests[2], summary({remainingPlanKrw: 9999})); respond(h.requests[3], [snapshot(99)]); await first;
  assert.equal(h.nodes.cash.value, '1,234'); assert.equal(h.nodes['return-hero'].textContent, '+2.00%');
});

test('history receives the shared full snapshot response and loading state without duplicate requests', async () => {
  const h = setup({history: true});
  const rows = [
    {...snapshot(null), principalKrw: 10000000, totalCostKrw: 6000000},
    {...snapshot(4, '2026-11-10 10:00', 2), principalKrw: null, totalCostKrw: 5000000}
  ];
  const loading = h.controller.activate(20); await flush();
  assert.equal(h.history.createCount, 1);
  assert.equal(h.history.root, h.root);
  assert.equal(h.history.updates.length, 1);
  assert.equal(h.history.updates[0].state, 'loading');
  assert.equal(h.history.updates[0].rows.length, 0);
  assert.deepEqual(h.requests.map(r => r.url), ['/summary?div=REAL', '/snapshots?div=REAL']);
  respond(h.requests[1], rows); await flush();
  assert.equal(h.history.updates.at(-1).state, 'ready');
  assert.equal(h.history.updates.at(-1).rows, rows);
  assert.equal(h.history.updates.at(-1).rows[0].profitRate, null);
  const historyUpdates = h.history.updates.length;
  respond(h.requests[0], summary()); await loading;
  h.controller.render(50);
  assert.equal(h.history.updates.length, historyUpdates);
  assert.equal(h.requests.length, 2);
});

test('history fetch errors are forwarded and the popup retry uses the parent refresh lifecycle', async () => {
  const h = setup({history: true});
  const loading = h.controller.activate(20); await flush();
  respond(h.requests[0], summary()); respond(h.requests[1], {}, false); await loading;
  assert.equal(h.history.updates.at(-1).state, 'error');
  assert.equal(h.history.updates.at(-1).rows.length, 0);
  const retry = h.history.retry(); await flush();
  assert.equal(h.history.updates.at(-1).state, 'loading');
  assert.equal(h.history.updates.at(-1).rows.length, 0);
  assert.equal(h.nodes.cash.value, '—');
  assert.deepEqual(h.requests.slice(2).map(r => r.url), ['/summary?div=REAL', '/snapshots?div=REAL']);
  const rows = [snapshot(8)];
  respond(h.requests[2], summary()); respond(h.requests[3], rows); await retry;
  assert.equal(h.history.updates.at(-1).state, 'ready');
  assert.equal(h.history.updates.at(-1).rows, rows);
  assert.equal(h.nodes.cash.value, '4,000,000');
  assert.equal(h.requests.length, 4);
});

test('leaving the long horizon closes history and prevents stale responses from replacing a new history', async () => {
  const h = setup({history: true});
  const old = h.controller.activate(20); await flush();
  h.controller.deactivate();
  assert.equal(h.history.closeCount, 1);
  assert.equal(h.requests[1].options.signal.aborted, true);
  const updatesAfterLeave = h.history.updates.length;
  h.controller.render(30);
  await h.history.retry();
  assert.equal(h.history.updates.length, updatesAfterLeave);
  assert.equal(h.requests.length, 2);
  const current = h.controller.activate(20); await flush();
  const rows = [snapshot(2)];
  respond(h.requests[2], summary()); respond(h.requests[3], rows); await current;
  const updatesAfterReturn = h.history.updates.length;
  respond(h.requests[0], summary()); respond(h.requests[1], [snapshot(999)]); await old;
  assert.equal(h.history.updates.length, updatesAfterReturn);
  assert.equal(h.history.updates.at(-1).rows, rows);
  assert.equal(h.history.updates.at(-1).state, 'ready');
  assert.equal(h.history.createCount, 1);
});

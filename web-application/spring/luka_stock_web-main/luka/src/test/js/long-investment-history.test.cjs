const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../../main/webapp/resources/js/page/long-investment-history.js'), 'utf8');

class Node {
  constructor(tag, document) {
    this.tag = tag; this.ownerDocument = document; this.children = []; this.parentNode = null;
    this.attributes = {}; this.listeners = {}; this.hidden = false; this.disabled = false;
    this.isConnected = true; this.style = {}; this.rawText = '';
  }
  set textContent(value) { this.rawText = String(value); this.children = []; }
  get textContent() { return this.rawText + this.children.map(child => child.textContent).join(''); }
  setAttribute(name, value) { this.attributes[name] = String(value); if (name === 'hidden') this.hidden = true; }
  getAttribute(name) { return this.attributes[name] ?? null; }
  removeAttribute(name) { delete this.attributes[name]; if (name === 'hidden') this.hidden = false; }
  replaceChildren(...nodes) { this.children = []; this.rawText = ''; nodes.forEach(child => this.appendChild(child)); }
  appendChild(child) { this.children.push(child); child.parentNode = this; return child; }
  addEventListener(name, handler) { (this.listeners[name] ||= []).push(handler); }
  fire(name, values = {}) {
    const event = {target:this, prevented:false, preventDefault() { this.prevented = true; }, ...values};
    (this.listeners[name] || []).forEach(handler => handler(event)); return event;
  }
  getClientRects() { return this.hidden || (this.parentNode && !this.parentNode.getClientRects().length) ? [] : [{}]; }
  contains(target) { return this === target || this.children.some(child => child.contains(target)); }
  focus() {
    this.ownerDocument.activeElement = this;
    this.fire('focus');
    (this.ownerDocument.listeners.focusin || []).forEach(handler => handler({target:this}));
  }
  querySelectorAll(selector) {
    const result = [];
    const matches = node => selector === '[data-lt-history]' ? node.getAttribute('data-lt-history') !== null :
      ['button','input','select','textarea'].includes(node.tag) || node.getAttribute('href') !== null ||
      (node.getAttribute('tabindex') !== null && node.getAttribute('tabindex') !== '-1');
    function visit(node) { node.children.forEach(child => { if (matches(child)) result.push(child); visit(child); }); }
    visit(this); return result;
  }
}

function setup() {
  const document = {listeners:{}, activeElement:null, addEventListener(name, handler) { (this.listeners[name] ||= []).push(handler); }};
  document.createElement = tag => new Node(tag, document);
  document.createElementNS = (_, tag) => new Node(tag, document);
  document.body = new Node('body', document); document.body.style.overflow = 'auto';
  const root = new Node('main', document), nodes = {}, buttons = {};
  document.body.appendChild(root);
  ['cash','plan','weight','return'].forEach(metric => {
    const button = new Node('button', document); button.setAttribute('data-lt-history', metric);
    buttons[metric] = button; root.appendChild(button);
  });
  ['dialog','panel','title','description','close','retry','status','value-header','change-header','body','count','chart','chart-empty','chart-note','point-readout','profit-header','chart-controls','chart-rate','chart-profit'].forEach(name => {
    nodes[name] = new Node(name === 'chart' ? 'svg' : ['close','retry','chart-rate','chart-profit'].includes(name) ? 'button' : name === 'body' ? 'tbody' : 'div', document);
  });
  nodes.dialog.hidden = true; root.appendChild(nodes.dialog); nodes.dialog.appendChild(nodes.panel);
  nodes.panel.setAttribute('tabindex','-1');
  Object.entries(nodes).forEach(([name,node]) => {
    if (['chart-rate','chart-profit'].includes(name)) nodes['chart-controls'].appendChild(node);
    else if (!['dialog','panel'].includes(name)) nodes.panel.appendChild(node);
  });
  root.querySelector = selector => nodes[selector.replace('#lt-history-','')] || null;
  let retries = 0;
  const context = {window:{}, document}; vm.createContext(context); vm.runInContext(source, context);
  const api = context.window.QuietAlpha.LongInvestmentHistory;
  const controller = api.create(root, {retry:() => { retries++; controller.update([], 'loading'); }});
  return {root, document, nodes, buttons, api, controller, retries:() => retries};
}

const snapshot = (id, date, values = {}) => ({snapshotId:id, snapshotAt:date, accountDiv:'REAL', principalKrw:10000000, totalCostKrw:6000000, profitRate:10, costFallbackCount:0, ...values});
const valuesOf = history => Array.from(history.rows, row => row.value);
const descendants = (node, tag) => node.children.flatMap(child => (child.tag === tag ? [child] : []).concat(descendants(child,tag)));

test('each history uses saved real-account fields without borrowing current plans or requiring current prices', () => {
  const h = setup(), rows = [
    snapshot(1,'2026-11-10 09:00',{totalValueKrw:null, profitRate:null}),
    snapshot(2,'2026-11-11 09:00',{principalKrw:null,profitRate:0}),
    snapshot(3,'2026-11-12 09:00',{accountDiv:'SCENARIO'}),
    snapshot(4,'2026-11-13 09:00',{accountDiv:undefined})
  ];
  assert.deepEqual(valuesOf(h.api.buildHistory(rows,'cash')), [4000000,null]);
  assert.deepEqual(valuesOf(h.api.buildHistory(rows,'plan')), [10000000,null]);
  assert.deepEqual(valuesOf(h.api.buildHistory(rows,'weight')), [40,null]);
  assert.deepEqual(valuesOf(h.api.buildHistory(rows,'return')), [null,0]);
  assert.match(h.api.buildHistory(rows,'cash').rows[1].reason,/계획금액 기록 없음/);
  assert.equal(h.api.buildHistory(rows,'unknown'),null);
});

test('zero stays zero; overbudget cash stays negative while undefined percentages and malformed numbers remain unknown', () => {
  const h = setup();
  const rows = [
    snapshot(1,'2026-11-01 09:00',{principalKrw:0,totalCostKrw:0}),
    snapshot(2,'2026-11-02 09:00',{principalKrw:'100',totalCostKrw:'100'}),
    snapshot(3,'2026-11-03 09:00',{principalKrw:100,totalCostKrw:120}),
    snapshot(4,'2026-11-04 09:00',{principalKrw:'',profitRate:true}),
    snapshot(5,'2026-11-05 09:00',{principalKrw:[],profitRate:Infinity}),
    snapshot(6,'2026-11-06 09:00',{totalCostKrw:-1,profitRate:0})
  ];
  assert.deepEqual(valuesOf(h.api.buildHistory(rows,'cash')),[0,0,-20,null,null,null]);
  assert.deepEqual(valuesOf(h.api.buildHistory(rows,'weight')),[null,0,null,null,null,null]);
  assert.deepEqual(valuesOf(h.api.buildHistory(rows,'return')),[10,10,10,null,null,0]);
});

test('history sorts KST timestamps and snapshot ids, keeps missing records, and compares only the immediately previous snapshot', () => {
  const h = setup(), rows = [
    snapshot(5,'2026-11-11 09:00',{profitRate:8}),
    snapshot(3,'2026-11-10 09:00',{profitRate:null}),
    snapshot(2,'2026-11-09 09:00',{profitRate:2}),
    snapshot(4,'2026-11-11 09:00',{profitRate:5}),
    snapshot(1,'2026-02-30 09:00',{profitRate:999})
  ];
  const model = h.api.buildHistory(rows,'return');
  assert.deepEqual(Array.from(model.rows,row => row.id),[1,2,3,4,5]);
  assert.deepEqual(Array.from(model.rows,row => row.change),[null,null,null,null,3]);
  assert.deepEqual(Array.from(model.points,row => row.value),[2,5,8]);
  assert.equal(model.rows[1].time,Date.parse('2026-11-09T09:00:00+09:00'));
  assert.equal(rows[0].snapshotId,5);
});

test('buttons open the matching history with latest rows first, formatted money and percentage-point changes', () => {
  const h = setup();
  h.controller.update([
    snapshot(1,'2026-11-10 09:00'),
    snapshot(2,'2026-11-11 09:00',{principalKrw:11000000,totalCostKrw:6000000,profitRate:12.25})
  ],'ready');
  h.buttons.cash.fire('click');
  assert.equal(h.nodes.dialog.hidden,false); assert.equal(h.nodes.title.textContent,'보유현금(남은 계획금액) 이력');
  assert.deepEqual(h.nodes.body.children[0].children.map(n => n.textContent),['2026-11-11 09:00','5,000,000원','+1,000,000원']);
  h.controller.close(); h.buttons.return.fire('click');
  assert.equal(h.nodes.title.textContent,'누적 수익률 이력');
  assert.equal(h.nodes.body.children[0].children[3].textContent,'+2.25%p');
  assert.match(h.nodes.description.textContent,/복리로 계산하지 않습니다/);
  assert.equal(h.nodes.count.textContent,'스냅샷 2개 · 차트 2개');
});

test('chart spacing follows elapsed time and missing values split paths rather than hiding missing grid records', () => {
  const h = setup();
  h.controller.update([
    snapshot(1,'2026-11-01 09:00',{profitRate:1}),
    snapshot(2,'2026-11-02 09:00',{profitRate:2}),
    snapshot(3,'2026-11-03 09:00',{profitRate:null}),
    snapshot(4,'2026-11-05 09:00',{profitRate:4}),
    snapshot(5,'2026-11-11 09:00',{profitRate:8})
  ],'ready');
  h.controller.open('return',h.buttons.return);
  assert.equal(descendants(h.nodes.chart,'path').length,2);
  const circles = descendants(h.nodes.chart,'circle');
  assert.equal(circles.length,4);
  assert.deepEqual(circles.map(dot => Number(dot.getAttribute('cx'))),[100,152,308,620]);
  assert.equal(h.nodes.body.children.length,5);
  assert.match(h.nodes.body.children[2].textContent,/—수익률 기록 없음—/);
  assert.match(h.nodes['chart-note'].textContent,/1개는 차트에서 제외/);
  assert.match(h.nodes['point-readout'].textContent,/2026-11-11 09:00 · 수익률 \+8.00% · 누적 손익금액 —/);
  circles[0].fire('pointerenter'); assert.match(h.nodes['point-readout'].textContent,/2026-11-01 09:00 · 수익률 \+1.00%/);
  circles[1].focus(); assert.match(h.nodes['point-readout'].textContent,/2026-11-02 09:00 · 수익률 \+2.00%/);
});

test('clustered save times do not produce overlapping date labels and equal timestamps have only one label', () => {
  const h = setup();
  h.controller.update([
    snapshot(1,'2026-11-01 09:00'),snapshot(2,'2026-11-01 09:01'),snapshot(3,'2026-11-01 09:02'),
    snapshot(4,'2026-11-03 09:00'),snapshot(5,'2026-11-06 09:00'),snapshot(6,'2026-11-11 09:00')
  ],'ready'); h.controller.open('plan',h.buttons.plan);
  const labels = descendants(h.nodes.chart,'text').filter(n => /^2026-/.test(n.textContent));
  assert.deepEqual(labels.map(n => n.textContent),['2026-11-01','2026-11-06','2026-11-11']);
  for(let i=1;i<labels.length;i++) assert.ok(Number(labels[i].getAttribute('x'))-Number(labels[i-1].getAttribute('x'))>=130);
  h.controller.update([snapshot(1,'2026-11-11 09:00'),snapshot(2,'2026-11-11 09:00')],'ready');
  assert.equal(descendants(h.nodes.chart,'text').filter(n => /^2026-/.test(n.textContent)).length,1);
});

test('single zero is a visible dot with no invented trend, and unavailable history keeps an honest table and empty chart', () => {
  const h = setup(); h.controller.update([snapshot(1,'2026-11-11 09:00',{profitRate:0})],'ready');
  h.controller.open('return',h.buttons.return);
  assert.equal(h.nodes.chart.hidden,false); assert.equal(h.nodes['chart-empty'].hidden,true);
  assert.equal(descendants(h.nodes.chart,'circle').length,1); assert.equal(descendants(h.nodes.chart,'path').length,0);
  assert.equal(Number(descendants(h.nodes.chart,'circle')[0].getAttribute('cx')),360);
  assert.equal(h.nodes.body.children[0].children[1].textContent,'0.00%');
  h.controller.update([snapshot(1,'2026-11-11 09:00',{principalKrw:null})],'ready');
  h.controller.open('cash',h.buttons.cash);
  assert.equal(h.nodes.chart.hidden,true); assert.match(h.nodes.body.textContent,/계획금액 기록 없음/);
  assert.equal(h.nodes.count.textContent,'스냅샷 1개 · 차트 0개');
});

test('loading and failed refreshes clear prior values; retry uses the shared loader and a closed popup never reopens on updates', () => {
  const h = setup(); h.controller.update([snapshot(1,'2026-11-11 09:00')],'ready');
  h.controller.open('plan',h.buttons.plan);
  assert.match(h.nodes.body.textContent,/10,000,000/);
  h.controller.update([], 'loading');
  assert.doesNotMatch(h.nodes.body.textContent,/10,000,000/);
  assert.equal(h.nodes['point-readout'].textContent,'');
  assert.equal(h.nodes.chart.hidden,true); assert.equal(h.nodes.panel.getAttribute('aria-busy'),'true');
  h.controller.update([], 'error'); assert.equal(h.nodes.retry.hidden,false);
  h.nodes.retry.fire('click'); assert.equal(h.retries(),1); assert.equal(h.nodes.retry.hidden,true);
  h.controller.close(); h.controller.update([snapshot(2,'2026-11-12 09:00')],'ready');
  assert.equal(h.nodes.dialog.hidden,true);
  h.controller.open('plan',h.buttons.plan); assert.match(h.nodes.body.textContent,/2026-11-12/);
  h.controller.update([], 'ready'); assert.match(h.nodes.status.textContent,/저장된 실제계좌 스냅샷이 없습니다/);
});

test('modal traps focus, Escape and backdrop close restore scrolling and focus, and hidden parent-view buttons are not refocused', () => {
  const h = setup(); h.controller.update([snapshot(1,'2026-11-11 09:00')],'ready');
  h.buttons.cash.focus(); h.buttons.cash.fire('click');
  assert.equal(h.document.body.style.overflow,'hidden'); assert.equal(h.document.activeElement,h.nodes.close);
  const firstDot = descendants(h.nodes.chart,'circle')[0];
  let event = h.nodes.dialog.fire('keydown',{key:'Tab',shiftKey:true});
  assert.equal(event.prevented,true); assert.equal(h.document.activeElement,firstDot);
  event = h.nodes.dialog.fire('keydown',{key:'Tab'});
  assert.equal(event.prevented,true); assert.equal(h.document.activeElement,h.nodes.close);
  h.buttons.plan.focus(); assert.equal(h.document.activeElement,h.nodes.panel);
  h.nodes.dialog.fire('keydown',{key:'Escape'});
  assert.equal(h.nodes.dialog.hidden,true); assert.equal(h.document.body.style.overflow,'auto'); assert.equal(h.document.activeElement,h.buttons.cash);
  h.buttons.plan.fire('click'); h.nodes.panel.fire('click'); assert.equal(h.nodes.dialog.hidden,false);
  h.nodes.dialog.fire('click'); assert.equal(h.nodes.dialog.hidden,true); assert.equal(h.document.activeElement,h.buttons.plan);
  h.buttons.weight.fire('click'); h.buttons.weight.hidden = true; h.controller.close();
  assert.notEqual(h.document.activeElement,h.buttons.weight); assert.equal(h.document.body.style.overflow,'auto');
});

test('saved cumulative profit is independent of rate, keeps losses and zero, and never sums snapshots', () => {
  const h = setup(), rows = [
    snapshot(1,'2026-11-01 09:00',{profitKrw:100000,profitRate:1}),
    snapshot(2,'2026-11-02 09:00',{profitKrw:-25000,profitRate:-.25}),
    snapshot(3,'2026-11-03 09:00',{profitKrw:0,profitRate:null}),
    snapshot(4,'2026-11-04 09:00',{profitKrw:'200000',profitRate:2}),
    snapshot(5,'2026-11-05 09:00',{profitKrw:null,profitRate:3}),
    snapshot(6,'2026-11-06 09:00',{profitKrw:'',profitRate:4}),
    snapshot(7,'2026-11-07 09:00',{profitKrw:false,profitRate:5}),
    snapshot(8,'2026-11-08 09:00',{profitKrw:Infinity,profitRate:6})
  ];
  const profits = h.api.buildHistory(rows,'profit');
  assert.deepEqual(valuesOf(profits),[100000,-25000,0,200000,null,null,null,null]);
  assert.deepEqual(Array.from(profits.points,p => p.value),[100000,-25000,0,200000]);
  assert.deepEqual(Array.from(profits.rows,p => p.rate),[1,-.25,null,2,3,4,5,6]);
  assert.equal(profits.points.at(-1).value,200000);
});

test('return grid adds signed saved profit while chart toggle independently selects rate or money and retains both point values', () => {
  const h = setup();
  h.controller.update([
    snapshot(1,'2026-11-01 09:00',{profitRate:-2,profitKrw:-20000,costFallbackCount:1}),
    snapshot(2,'2026-11-02 09:00',{profitRate:0,profitKrw:0}),
    snapshot(3,'2026-11-03 09:00',{profitRate:null,profitKrw:50000}),
    snapshot(4,'2026-11-04 09:00',{profitRate:5,profitKrw:null}),
    snapshot(5,'2026-11-05 09:00',{profitRate:7,profitKrw:null})
  ],'ready'); h.controller.open('return',h.buttons.return);
  assert.equal(h.nodes['profit-header'].hidden,false); assert.equal(h.nodes['chart-controls'].hidden,false);
  assert.equal(h.nodes['chart-rate'].getAttribute('aria-pressed'),'true');
  assert.equal(h.nodes['chart-profit'].getAttribute('aria-pressed'),'false');
  assert.equal(h.nodes['change-header'].textContent,'수익률 증감');
  assert.equal(h.nodes.count.textContent,'스냅샷 5개 · 차트 4개');
  assert.equal(h.nodes.body.children.every(row => row.children.length === 4),true);
  assert.deepEqual(h.nodes.body.children.map(row => row.children[2].textContent),['—','—','+50,000원','0원','-20,000원']);
  assert.equal(h.nodes.body.children[2].children[2].className,'up');
  assert.equal(h.nodes.body.children[3].children[2].className,undefined);
  assert.equal(h.nodes.body.children[4].children[2].className,'down');
  assert.equal(h.nodes.body.children[0].children[3].textContent,'+2.00%p');
  assert.match(h.nodes.description.textContent,/누적액은 저장 당시 보유 종목의 평가손익/);
  assert.match(h.nodes.body.children[4].textContent,/현재가 미확인 1개 평균단가 기준/);
  const tableBefore = h.nodes.body.textContent;
  h.nodes['chart-profit'].fire('click');
  assert.equal(h.nodes['chart-rate'].getAttribute('aria-pressed'),'false');
  assert.equal(h.nodes['chart-profit'].getAttribute('aria-pressed'),'true');
  assert.equal(h.nodes.body.textContent,tableBefore);
  assert.equal(h.nodes.count.textContent,'스냅샷 5개 · 차트 3개');
  assert.equal(descendants(h.nodes.chart,'circle').length,3);
  assert.match(h.nodes.chart.getAttribute('aria-label'),/누적 손익금액/);
  assert.equal(descendants(h.nodes.chart,'text')[0].textContent,'단위: 원');
  assert.match(h.nodes['point-readout'].textContent,/2026-11-03 09:00 · 수익률 — · 누적 손익금액 \+50,000원/);
  const firstDot = descendants(h.nodes.chart,'circle')[0];
  assert.match(firstDot.getAttribute('aria-label'),/수익률 -2.00% · 누적 손익금액 -20,000원/);
  firstDot.focus(); assert.match(h.nodes['point-readout'].textContent,/누적 손익금액 -20,000원/);
  h.nodes['chart-rate'].fire('click');
  assert.equal(h.nodes.count.textContent,'스냅샷 5개 · 차트 4개');
  assert.equal(descendants(h.nodes.chart,'text')[0].textContent,'단위: %');
  assert.match(h.nodes['point-readout'].textContent,/수익률 \+7.00% · 누적 손익금액 —/);
});

test('money history preserves gaps and a zero profit may be plotted even when every rate is missing', () => {
  const h = setup();
  h.controller.update([
    snapshot(1,'2026-11-01 09:00',{profitRate:null,profitKrw:100}),
    snapshot(2,'2026-11-02 09:00',{profitRate:null,profitKrw:null}),
    snapshot(3,'2026-11-03 09:00',{profitRate:null,profitKrw:-100}),
    snapshot(4,'2026-11-04 09:00',{profitRate:null,profitKrw:0})
  ],'ready'); h.controller.open('return',h.buttons.return);
  assert.equal(h.nodes.chart.hidden,true); assert.equal(h.nodes.count.textContent,'스냅샷 4개 · 차트 0개');
  h.nodes['chart-profit'].fire('click');
  assert.equal(h.nodes.chart.hidden,false); assert.equal(h.nodes.count.textContent,'스냅샷 4개 · 차트 3개');
  assert.equal(descendants(h.nodes.chart,'path').length,1);
  assert.equal(descendants(h.nodes.chart,'circle').length,3);
  assert.match(h.nodes['point-readout'].textContent,/수익률 — · 누적 손익금액 0원/);
  h.controller.update([snapshot(1,'2026-11-11 09:00',{profitRate:null,profitKrw:0})],'ready');
  assert.equal(descendants(h.nodes.chart,'circle').length,1); assert.equal(descendants(h.nodes.chart,'path').length,0);
});

test('chart choice resets on each open and other metrics keep their original three-column grids', () => {
  const h = setup(); h.controller.update([snapshot(1,'2026-11-11 09:00',{profitKrw:1000})],'ready');
  h.controller.open('return',h.buttons.return); h.nodes['chart-profit'].fire('click');
  h.controller.close(); h.controller.open('return',h.buttons.return);
  assert.equal(h.nodes['chart-rate'].getAttribute('aria-pressed'),'true');
  assert.equal(descendants(h.nodes.chart,'text')[0].textContent,'단위: %');
  h.nodes['chart-profit'].fire('click');
  h.controller.open('cash',h.buttons.cash);
  assert.equal(h.nodes['profit-header'].hidden,true); assert.equal(h.nodes['chart-controls'].hidden,true);
  assert.equal(h.nodes.body.children[0].children.length,3); assert.equal(h.nodes['change-header'].textContent,'직전 대비');
  assert.equal(h.nodes['chart-rate'].getAttribute('aria-pressed'),'true');
  h.nodes['chart-profit'].fire('click');
  assert.equal(h.nodes['chart-profit'].getAttribute('aria-pressed'),'false');
  h.controller.open('return',h.buttons.return);
  h.controller.update([], 'loading'); assert.equal(h.nodes.body.children[0].children[0].colSpan,4);
  h.nodes['chart-profit'].fire('click'); assert.equal(h.nodes.chart.hidden,true);
  h.controller.update([], 'error'); assert.equal(h.nodes.body.children[0].children[0].colSpan,4);
  assert.equal(h.nodes['point-readout'].textContent,''); assert.equal(h.nodes.retry.hidden,false);
  h.controller.update([], 'ready'); assert.equal(h.nodes.body.children[0].children[0].colSpan,4);
  h.controller.open('plan',h.buttons.plan); assert.equal(h.nodes.body.children[0].children[0].colSpan,3);
});

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const { test } = require('node:test');
const source = fs.readFileSync(path.join(__dirname, '../../main/webapp/resources/js/page/all-accounts.js'), 'utf8');

function setup(accounts = [], failSave = false, holdings = []) {
  // Historical internal accounts remain in the database; the page gets a broker view.
  const server = accounts.map(a => ({...a}));
  const requests = [];
  const elements = Object.fromEntries(['aa-upload-broker','aa-principal','aa-account-save','aa-registered-body','aa-registered-count','aa-registered-note','aa-principal-text','aa-value-vs-principal','aa-total-cost','aa-domestic-cost','aa-overseas-cost','aa-remaining-plan','aa-remaining-plan-note'].map(id => [id,{value:'',textContent:'',innerHTML:'',hidden:false,listeners:{},attributes:{},addEventListener(type,handler){this.listeners[type]=handler;},setAttribute(name,value){this.attributes[name]=value;}}]));
  function view(div = 'REAL') {
    const groups = new Map();
    server.filter(a => a.isActive !== false && (!div || a.accountDiv === div)).forEach(a => {
      const brokerName = a.brokerName.trim(), key = JSON.stringify([brokerName,a.accountDiv]);
      if (!groups.has(key)) groups.set(key,[]);
      groups.get(key).push(a);
    });
    return [...groups.values()].map(group => ({
      accountId:Math.min(...group.map(a => a.accountId)),
      brokerName:group[0].brokerName.trim(), accountDiv:group[0].accountDiv,
      principalKrw:group.some(a => a.principalKrw == null) ? null : group.reduce((sum,a) => sum + Number(a.principalKrw),0),
      registeredAt:group.map(a => a.registeredAt).filter(Boolean).sort().at(-1) || null,
    }));
  }
  function brokerGroup(brokerName,div) {
    return server.filter(a => a.brokerName.trim() === brokerName.trim() && a.accountDiv === div);
  }
  const ctx = vm.createContext({elements, requests, fetch:async(url, options) => {
    const div = new URL(url,'http://localhost').searchParams.get('div');
    if (options && options.method === 'DELETE') {
      requests.push({method:'DELETE',url});
      if (failSave) return {ok:false,json:async()=>({message:'삭제 실패'})};
      const id = Number(url.split('/').pop().split('?')[0]);
      const selected = server.find(a => a.accountId === id && (!div || a.accountDiv === div));
      if (selected) brokerGroup(selected.brokerName,selected.accountDiv).forEach(a => {a.isActive=false;});
      return {ok:true,json:async()=>({ok:true})};
    }
    if (options) {
      const body = JSON.parse(options.body);requests.push(body);
      if (failSave) return {ok:false,json:async()=>({message:'저장 실패'})};
      let group = brokerGroup(body.brokerName,body.accountDiv);
      if (!group.length) {
        const saved = {accountId:Math.max(0,...server.map(a=>a.accountId))+1,brokerName:body.brokerName,accountName:'기본',accountDiv:body.accountDiv,principalKrw:null,registeredAt:'2026-11-03 12:34:56'};
        server.push(saved);group=[saved];
      }
      group.forEach(a => {a.isActive=true;a.registeredAt='2026-11-03 12:34:56';});
      const representative = group.reduce((a,b) => a.accountId < b.accountId ? a : b);
      if (body.updatePrincipal) group.forEach(a => {
        a.principalKrw = a === representative ? (body.principalKrw == null ? null : Number(body.principalKrw)) : 0;
      });
      return {ok:true,json:async()=>({ok:true,accountId:representative.accountId})};
    }
    if (url.includes('/holdings')) return {ok:true,json:async()=>holdings.filter(h => server.some(a => a.accountId === h.accountId && a.isActive !== false && (!div || a.accountDiv === div))).map(({accountName,...h})=>h)};
    return {ok:true,json:async()=>view(div)};
  }});
  vm.runInContext(`
    var registeredAccounts=[],registeredAccountsError='',registeredAccountsRequest=0,registeredAccountsLoaded=true;
    var legacyPrincipal=null,selectedPrincipalKey='',principalInputDirty=false,principal='',pageDiv='REAL',accountsApi='/api/stock-accounts/accounts',rows=[],deletingAccounts=new Set(),saveTimers=new Map(),savingHoldings=false,saleBusy=false;
    var presetKey='test',lastNotice='';
    function $(id){return elements[id];}
    ${source.slice(source.indexOf('  function rowBrokerNames('),source.indexOf('  function n(v)'))}
    ${source.slice(source.indexOf('  function n(v)'),source.indexOf('  function opts('))}
    ${source.slice(source.indexOf('  function purchasePriceText('),source.indexOf('  function purchasePriceUnit('))}
    ${source.slice(source.indexOf('  function complete('),source.indexOf('  function ledgerCode('))}
    ${source.slice(source.indexOf('  function ledgerCode('),source.indexOf('  function fromServer('))}
    ${source.slice(source.indexOf('  function fromServer('),source.indexOf('  function holdingsUrl('))}
    ${source.slice(source.indexOf('  var headerMap='),source.indexOf('  var presetKey='))}
    ${source.slice(source.indexOf('  async function importData('),source.indexOf('  $("aa-file").onchange='))}
    function holdingsUrl(){return '/api/stock-accounts/holdings?div=REAL';}
    function accountReady(){return $('aa-upload-broker').value.trim();}
    function syncAccountSave(){syncSelectedPrincipal(false);}
    function fillBotAccounts(){}
    function writePreset(){}
    function render(){renderPrincipal();}
    function notice(message){lastNotice=message;}
    async function jsonResponse(res){return res.json();}
    ${source.slice(source.indexOf('  function registeredTimeText('),source.indexOf('  function renderRegisteredAccounts('))}
    ${source.slice(source.indexOf('  function renderRegisteredAccounts('),source.indexOf('  async function jsonResponse('))}
    ${source.slice(source.indexOf('  function principalAmount('),source.indexOf('  async function loadPrincipal('))}
    ${source.slice(source.indexOf('  $("aa-account-save").onclick='),source.indexOf('  $("aa-registered-body").onclick='))}
    ${source.slice(source.indexOf('  $("aa-registered-body").onclick='),source.indexOf('  $("aa-principal").addEventListener("input"'))}
    ${source.slice(source.indexOf('  $("aa-principal").addEventListener("input"'),source.indexOf('  function uploadDialog('))}
  `,ctx);
  ctx.registeredAccounts=view();ctx.confirm=()=>true;ctx.clearTimeout=()=>{};
  return {ctx,elements,server,requests,view};
}
const accounts = [
  {accountId:1,brokerName:'토스증권',accountName:'주식계좌',accountDiv:'REAL',principalKrw:600000,registeredAt:'2026-10-20 12:00:01'},
  {accountId:2,brokerName:'토스증권',accountName:'연금',accountDiv:'REAL',principalKrw:400000,registeredAt:'2026-10-19 09:08:07'},
  {accountId:3,brokerName:'다른 증권사',accountName:'연금',accountDiv:'REAL',principalKrw:2000000,registeredAt:'2026-10-21 10:11:12'},
  {accountId:4,brokerName:'토스증권',accountName:'가상계좌',accountDiv:'SCENARIO',principalKrw:500000,registeredAt:'2024-01-01 01:02:03'},
];
function select(elements,account){elements['aa-upload-broker'].value=account.brokerName;}
function savedBroker(ctx,name){return ctx.registeredAccounts.find(a=>a.brokerName===name);}

test('planned amounts format while typing, save exactly and remain formatted after repeated edits', async () => {
  const {ctx,elements}=setup(accounts);select(elements,accounts[0]);ctx.syncSelectedPrincipal(true);
  const input=elements['aa-principal'];
  input.setSelectionRange=function(start,end){this.selectionStart=start;this.selectionEnd=end;};
  for (const amount of ['10500000','1500000','1500000','1234567.25','0']) {
    input.value=amount;input.selectionStart=input.selectionEnd=amount.length;input.listeners.input();
    const formatted=new Intl.NumberFormat('ko-KR',{maximumFractionDigits:2}).format(Number(amount));
    assert.equal(input.value,formatted);assert.equal(input.selectionStart,formatted.length);
    await elements['aa-account-save'].onclick();await ctx.loadRegisteredAccounts();
    assert.equal(savedBroker(ctx,'토스증권').principalKrw,Number(amount));
    assert.equal(input.value,formatted);assert.ok(elements['aa-registered-body'].innerHTML.includes(formatted+'원'));
  }
});

test('saving an amount preserves a newer draft entered for the same broker', async () => {
  const {ctx,elements}=setup(accounts);select(elements,accounts[0]);ctx.syncSelectedPrincipal(true);
  const input=elements['aa-principal'];input.value='1500000';input.listeners.input();
  const originalFetch=ctx.fetch;let release;
  ctx.fetch=async (url,options)=>{if(options?.method==='POST')await new Promise(resolve=>release=resolve);return originalFetch(url,options);};
  const pending=ctx.saveRegisteredAccount(true);
  input.value='2300000';input.listeners.input();release();await pending;
  assert.equal(input.value,'2,300,000');assert.equal(ctx.principalInputDirty,true);
  assert.equal(savedBroker(ctx,'토스증권').principalKrw,1500000);
});

test('purchase cards follow grid quantity, purchase price and each row FX; remaining uses saved plans', () => {
  const {ctx,elements}=setup(accounts);
  ctx.rows=[
    {region:'국내',currency:'KRW',qty:'2',avg:'100,000',price:'110000'},
    {region:'해외',currency:'USD',qty:'2',avg:'100',price:'120',exchangeRate:'1300'},
    {region:'해외',currency:'USD',qty:'3',avg:'50',price:'60',exchangeRate:'1500'},
  ];
  ctx.renderRegisteredAccounts();
  assert.equal(elements['aa-total-cost'].textContent,'685,000원');
  assert.equal(elements['aa-domestic-cost'].textContent,'200,000원');
  assert.equal(elements['aa-overseas-cost'].textContent,'485,000원');
  assert.equal(elements['aa-remaining-plan'].textContent,'2,315,000원');
  ctx.rows[0].qty='3';ctx.rows[2].exchangeRate='2000';ctx.render();
  assert.equal(elements['aa-total-cost'].textContent,'860,000원');
  assert.equal(elements['aa-remaining-plan'].textContent,'2,140,000원');
  ctx.rows[0].avg='200000';ctx.rows[1].price='999';ctx.render();
  assert.equal(elements['aa-total-cost'].textContent,'1,160,000원');
  ctx.rows.pop();ctx.render();
  assert.equal(elements['aa-overseas-cost'].textContent,'260,000원');
  assert.equal(elements['aa-remaining-plan'].textContent,'2,140,000원');
  assert.ok(!elements['aa-value-vs-principal'].textContent.includes('대비'));
});

test('missing costs or plans stay unknown; zero plans and overspending show an actual negative balance', () => {
  const {ctx,elements}=setup([{...accounts[0],principalKrw:0}]);
  ctx.rows=[{region:'해외',currency:'USD',qty:'1',avg:'100',price:'120',exchangeRate:''}];ctx.renderRegisteredAccounts();
  assert.equal(elements['aa-total-cost'].textContent,'미확인');assert.equal(elements['aa-domestic-cost'].textContent,'0원');
  assert.equal(elements['aa-remaining-plan'].textContent,'미확인');
  ctx.rows[0].exchangeRate='1300';ctx.render();
  assert.equal(elements['aa-remaining-plan'].textContent,'-130,000원');assert.equal(elements['aa-remaining-plan'].className,'negative');
  ctx.registeredAccounts[0].principalKrw=null;ctx.renderRegisteredAccounts();
  assert.equal(elements['aa-remaining-plan'].textContent,'미등록');
  ctx.registeredAccounts[0].principalKrw=0;ctx.rows=[];ctx.renderRegisteredAccounts();
  assert.equal(elements['aa-total-cost'].textContent,'0원');assert.equal(elements['aa-remaining-plan'].textContent,'0원');
});

test('grid groups historical accounts by broker, shows each total once and omits account names', async () => {
  const {ctx,elements}=setup(accounts);await ctx.loadRegisteredAccounts();
  const html=elements['aa-registered-body'].innerHTML;
  assert.equal((html.match(/1,000,000원/g)||[]).length,1);
  assert.equal((html.match(/2,000,000원/g)||[]).length,1);
  assert.equal(elements['aa-registered-count'].textContent,'2개 증권사');
  assert.equal(elements['aa-principal-text'].textContent,'계획금액 합계 3,000,000원');
  assert.equal(ctx.registeredAccounts.length,2);assert.equal(savedBroker(ctx,'토스증권').accountId,1);
  assert.equal(Object.hasOwn(savedBroker(ctx,'토스증권'),'accountName'),false);
  assert.equal(savedBroker(ctx,'토스증권').registeredAt,'2026-10-20 12:00:01');
  assert.ok(html.includes('2026-10-20 12:00:01')&&html.includes('2026-10-21 10:11:12'));
  assert.ok(!html.includes('2026-10-19 09:08:07')&&!html.includes('2024-01-01 01:02:03'));
  await ctx.loadRegisteredAccounts();
  assert.equal(savedBroker(ctx,'토스증권').registeredAt,'2026-10-20 12:00:01');
  assert.equal(elements['aa-registered-body'].innerHTML,html);
  assert.ok(!html.includes('주식계좌')&&!html.includes('가상계좌'));
  assert.equal(elements['aa-upload-account'],undefined);
});

test('latest registration time uses known dates and missing values do not invent a date', async () => {
  const {ctx,elements}=setup(accounts.map(a=>({...a,registeredAt:a.accountId===2?a.registeredAt:null})));
  await ctx.loadRegisteredAccounts();
  assert.equal(savedBroker(ctx,'토스증권').registeredAt,'2026-10-19 09:08:07');
  assert.equal(savedBroker(ctx,'다른 증권사').registeredAt,null);
  const html=elements['aa-registered-body'].innerHTML;
  assert.ok(html.includes('2026-10-19 09:08:07'));
  assert.ok(html.includes('—'));assert.ok(!html.includes('1970-01-01'));
  ctx.registeredAccounts=[{accountId:1,brokerName:'옛 증권사',accountDiv:'REAL',principalKrw:1,registeredAt:'<script>alert(1)</script>'}];
  ctx.renderRegisteredAccounts();
  assert.ok(elements['aa-registered-body'].innerHTML.includes('—'));
  assert.ok(!elements['aa-registered-body'].innerHTML.includes('<script>'));
});

test('broker names remain distinct and ledger selection excludes the other ledger', async () => {
  const {ctx,elements}=setup([...accounts,{accountId:5,brokerName:'토스',accountName:'우리',accountDiv:'REAL',principalKrw:300000}]);
  await ctx.loadRegisteredAccounts();assert.equal(ctx.registeredAccounts.length,3);
  assert.equal(savedBroker(ctx,'토스').principalKrw,300000);assert.equal(savedBroker(ctx,'토스증권').principalKrw,1000000);
  assert.equal(elements['aa-principal-text'].textContent,'계획금액 합계 3,300,000원');
});

test('selecting another broker loads its amount while background refresh preserves a draft', async () => {
  const {ctx,elements}=setup(accounts);select(elements,accounts[0]);ctx.syncSelectedPrincipal(true);
  assert.equal(elements['aa-principal'].value,'1,000,000');
  elements['aa-principal'].value='1500000';ctx.principalInputDirty=true;await ctx.loadRegisteredAccounts();
  assert.equal(elements['aa-principal'].value,'1500000');
  select(elements,accounts[2]);ctx.syncSelectedPrincipal(false);assert.equal(elements['aa-principal'].value,'2,000,000');
  elements['aa-upload-broker'].value='새 증권사';ctx.syncSelectedPrincipal(false);assert.equal(elements['aa-principal'].value,'');
});

test('saving a broker amount replaces its aggregate without duplicating old accounts', async () => {
  const {ctx,elements,server,requests}=setup(accounts);select(elements,accounts[0]);elements['aa-principal'].value='1,500,000';
  await ctx.saveRegisteredAccount(true);
  assert.equal(requests[0].principalKrw,'1500000');assert.equal(requests[0].updatePrincipal,true);
  assert.equal(Object.hasOwn(requests[0],'accountName'),false);
  assert.equal(Object.hasOwn(requests[0],'registeredAt'),false);
  assert.equal(server[0].registeredAt,'2026-11-03 12:34:56');assert.equal(server[1].registeredAt,'2026-11-03 12:34:56');
  assert.equal(server[2].registeredAt,accounts[2].registeredAt);assert.equal(server[3].registeredAt,accounts[3].registeredAt);
  assert.equal(server[0].principalKrw,1500000);assert.equal(server[1].principalKrw,0);
  assert.equal(server[2].principalKrw,2000000);assert.equal(server[3].principalKrw,500000);
  assert.equal(savedBroker(ctx,'토스증권').principalKrw,1500000);
  assert.equal(elements['aa-principal-text'].textContent,'계획금액 합계 3,500,000원');
  await ctx.loadRegisteredAccounts();assert.equal(savedBroker(ctx,'토스증권').principalKrw,1500000);
  assert.equal(savedBroker(ctx,'토스증권').registeredAt,'2026-11-03 12:34:56');
  assert.ok(elements['aa-registered-body'].innerHTML.includes('2026-11-03 12:34:56'));
});

test('a completed save does not overwrite a draft for a different selected broker', async () => {
  const {ctx,elements}=setup(accounts);select(elements,accounts[0]);ctx.syncSelectedPrincipal(true);
  elements['aa-principal'].value='1500000';ctx.principalInputDirty=true;
  const fetch=ctx.fetch;let release;
  ctx.fetch=async(url,options)=>{
    const response=await fetch(url,options);
    if(options&&options.method==='POST')await new Promise(resolve=>{release=resolve;});
    return response;
  };
  const pending=ctx.saveRegisteredAccount(true);await new Promise(resolve=>setImmediate(resolve));
  select(elements,accounts[2]);ctx.syncSelectedPrincipal(false);
  elements['aa-principal'].value='2300000';ctx.principalInputDirty=true;release();await pending;
  assert.equal(elements['aa-upload-broker'].value,'다른 증권사');assert.equal(elements['aa-principal'].value,'2300000');
  assert.equal(savedBroker(ctx,'토스증권').principalKrw,1500000);assert.equal(savedBroker(ctx,'다른 증권사').principalKrw,2000000);
});

test('saving only the broker preserves old principal components; blank and zero stay distinct', async () => {
  const {ctx,elements,server}=setup(accounts);select(elements,accounts[0]);elements['aa-principal'].value='';
  await ctx.saveRegisteredAccount(false);assert.equal(server[0].principalKrw,600000);assert.equal(server[1].principalKrw,400000);
  elements['aa-principal'].value='0';await ctx.saveRegisteredAccount(true);assert.equal(savedBroker(ctx,'토스증권').principalKrw,0);
  assert.ok(elements['aa-registered-body'].innerHTML.includes('0원'));
  elements['aa-principal'].value='';await ctx.saveRegisteredAccount(true);assert.equal(savedBroker(ctx,'토스증권').principalKrw,null);
  assert.equal(server[2].principalKrw,2000000);assert.ok(elements['aa-registered-body'].innerHTML.includes('미등록'));
});

test('single save button registers a broker without requiring a principal or account name', async () => {
  const {ctx,elements,server,requests}=setup();elements['aa-upload-broker'].value='새 증권사';
  await elements['aa-account-save'].onclick();
  assert.equal(requests[0].updatePrincipal,false);assert.equal(Object.hasOwn(requests[0],'accountName'),false);
  assert.equal(server.length,1);assert.equal(server[0].brokerName,'새 증권사');assert.equal(server[0].principalKrw,null);
  assert.equal(ctx.registeredAccounts.length,1);
  assert.equal(savedBroker(ctx,'새 증권사').registeredAt,'2026-11-03 12:34:56');
  assert.ok(elements['aa-registered-body'].innerHTML.includes('2026-11-03 12:34:56'));
  elements['aa-principal'].value='500000';elements['aa-principal'].listeners.input();
  await elements['aa-account-save'].onclick();
  assert.equal(savedBroker(ctx,'새 증권사').principalKrw,500000);assert.equal(server.length,1);
});

test('explicitly clearing a saved amount sends an update rather than preserving the old value', async () => {
  const {ctx,elements,requests}=setup(accounts);select(elements,accounts[0]);ctx.syncSelectedPrincipal(true);
  elements['aa-principal'].value='';elements['aa-principal'].listeners.input();
  await elements['aa-account-save'].onclick();
  assert.equal(requests[0].updatePrincipal,true);assert.equal(requests[0].principalKrw,null);
  assert.equal(savedBroker(ctx,'토스증권').principalKrw,null);
  assert.equal(savedBroker(ctx,'다른 증권사').principalKrw,2000000);
});

test('a missing historical component leaves the broker unregistered and legacy total unallocated', () => {
  const partial=accounts.map(a=>({...a,principalKrw:a.accountId===2?null:a.principalKrw}));
  const {ctx,elements}=setup(partial);ctx.legacyPrincipal=3000000;ctx.renderRegisteredAccounts();
  assert.equal(savedBroker(ctx,'토스증권').principalKrw,null);assert.equal(ctx.principal,'');
  assert.ok(elements['aa-registered-note'].textContent.includes('1개 증권사'));
  assert.ok(elements['aa-registered-note'].textContent.includes('이전 전체 계획금액 3,000,000원'));
  assert.ok(!elements['aa-value-vs-principal'].textContent.includes('계획금액대비'));
});

test('save errors preserve amounts and the grid escapes broker names', async () => {
  const {ctx,elements,server}=setup(accounts,true);select(elements,accounts[0]);elements['aa-principal'].value='123';
  await assert.rejects(ctx.saveRegisteredAccount(true),/저장 실패/);
  assert.equal(server[0].principalKrw,600000);assert.equal(savedBroker(ctx,'토스증권').principalKrw,1000000);
  ctx.registeredAccounts=[{accountId:1,brokerName:'<img src=x>&',accountDiv:'REAL',principalKrw:1}];ctx.renderRegisteredAccounts();
  assert.ok(elements['aa-registered-body'].innerHTML.includes('&lt;img src=x&gt;&amp;'));
});

test('broker deletion archives all its internal accounts and only its current-ledger holdings', async () => {
  const {ctx,elements,server,requests}=setup(accounts);select(elements,accounts[0]);ctx.syncSelectedPrincipal(true);
  const deleted={broker:'토스증권',account:'주식계좌',ledger:'실제',qty:2,price:100,currency:'KRW'};
  const anotherInternal={...deleted,account:'연금'};
  const other={broker:'다른 증권사',account:'연금',ledger:'실제',qty:3,price:200,currency:'KRW'};
  const scenario={...deleted,ledger:'가상'};
  ctx.rows=[deleted,anotherInternal,other,scenario];ctx.saveTimers.set(deleted,1);ctx.saveTimers.set(anotherInternal,2);ctx.saveTimers.set(other,3);
  const cleared=[];ctx.clearTimeout=id=>cleared.push(id);assert.equal(await ctx.deleteRegisteredAccount(1),true);
  assert.equal(server[0].isActive,false);assert.equal(server[1].isActive,false);
  assert.equal(server[0].principalKrw,600000);assert.equal(server[1].principalKrw,400000);
  assert.equal(server[2].isActive,undefined);assert.equal(server[3].isActive,undefined);
  assert.equal(ctx.registeredAccounts.length,1);assert.equal(ctx.registeredAccounts[0].accountId,3);
  assert.equal(ctx.rows.length,2);assert.ok(ctx.rows.includes(other)&&ctx.rows.includes(scenario));
  assert.deepEqual(cleared,[1,2]);assert.equal(ctx.saveTimers.has(other),true);
  assert.equal(elements['aa-upload-broker'].value,'');assert.equal(elements['aa-principal'].value,'');
  assert.equal(elements['aa-principal-text'].textContent,'계획금액 합계 2,000,000원');
  assert.equal(requests[0].url,'/api/stock-accounts/accounts/1?div=REAL');
});

test('cancel and failed deletion preserve holdings, principal and pending saves', async () => {
  const {ctx,elements,server,requests}=setup(accounts,true);select(elements,accounts[0]);
  const row={broker:'토스증권',account:'주식계좌',ledger:'실제',qty:2,price:100,currency:'KRW'};
  ctx.rows=[row];ctx.saveTimers.set(row,1);ctx.confirm=()=>false;
  assert.equal(await ctx.deleteRegisteredAccount(1),false);assert.equal(requests.length,0);ctx.confirm=()=>true;
  await assert.rejects(ctx.deleteRegisteredAccount(1),/삭제 실패/);
  assert.equal(server[0].isActive,undefined);assert.equal(server[1].isActive,undefined);
  assert.equal(ctx.registeredAccounts.length,2);assert.equal(ctx.rows[0],row);
  assert.equal(ctx.saveTimers.has(row),true);assert.equal(ctx.deletingAccounts.size,0);
  assert.equal(elements['aa-registered-note'].hidden,false);
  assert.equal(elements['aa-registered-note'].textContent,'토스증권 삭제 실패: 삭제 실패');
  assert.equal(elements['aa-registered-note'].attributes.role,'alert');
  assert.match(elements['aa-registered-note'].className,/\bis-error\b/);
  assert.ok(!elements['aa-registered-body'].innerHTML.includes('삭제 중'));
});

test('delete click shows failures beside the grid and a successful retry clears the alert', async () => {
  const {ctx,elements,server}=setup(accounts);select(elements,accounts[0]);
  const row={broker:'토스증권',ledger:'실제',qty:2,price:100,currency:'KRW'};ctx.rows=[row];ctx.saveTimers.set(row,1);
  const fetch=ctx.fetch;let attempt=0,release;
  ctx.fetch=async(url,options)=>{
    if(options&&options.method==='DELETE'){
      if(attempt++===0)return {ok:false,json:async()=>({message:'서버가 삭제를 거부했습니다.'})};
      await new Promise(resolve=>{release=resolve;});
    }
    return fetch(url,options);
  };
  const event={target:{closest:selector=>selector==='[data-delete-account]'?{dataset:{deleteAccount:'1'}}:null}};
  await elements['aa-registered-body'].onclick(event);
  assert.equal(ctx.lastNotice,'서버가 삭제를 거부했습니다.');
  const note=elements['aa-registered-note'];
  assert.equal(note.textContent,'토스증권 삭제 실패: 서버가 삭제를 거부했습니다.');
  assert.equal(note.hidden,false);assert.equal(note.attributes.role,'alert');assert.match(note.className,/\bis-error\b/);
  assert.equal(ctx.rows[0],row);assert.equal(ctx.saveTimers.has(row),true);assert.equal(ctx.deletingAccounts.size,0);
  assert.equal(server[0].isActive,undefined);assert.equal(savedBroker(ctx,'토스증권').principalKrw,1000000);
  const retry=elements['aa-registered-body'].onclick(event);
  assert.equal(note.textContent,'');assert.equal(note.hidden,true);assert.equal(note.attributes.role,'status');
  assert.ok(!note.className.includes('is-error'));assert.equal(ctx.deletingAccounts.has('1'),true);
  assert.ok(elements['aa-registered-body'].innerHTML.includes('삭제 중'));
  release();await retry;
  assert.equal(server[0].isActive,false);assert.equal(ctx.rows.length,0);assert.equal(ctx.deletingAccounts.size,0);
  assert.equal(ctx.registeredAccountsError,'');assert.equal(note.hidden,true);assert.equal(note.attributes.role,'status');
  assert.ok(!elements['aa-registered-body'].innerHTML.includes('삭제 중'));
});

test('empty-grid load errors use the same nearby alert and clear after a successful reload', async () => {
  const {ctx,elements}=setup();const fetch=ctx.fetch;
  ctx.fetch=async()=>({ok:false,json:async()=>({message:'목록 조회 실패'})});
  await ctx.loadRegisteredAccounts();
  const note=elements['aa-registered-note'];
  assert.equal(note.textContent,'목록 조회 실패');assert.equal(note.hidden,false);assert.equal(note.attributes.role,'alert');
  ctx.fetch=fetch;await ctx.loadRegisteredAccounts();
  assert.equal(note.textContent,'');assert.equal(note.hidden,true);assert.equal(note.attributes.role,'status');
  assert.ok(!note.className.includes('is-error'));
});

test('registering an archived broker restores every old account and holding without moving data', async () => {
  const holdings=[
    {holdingId:101,accountId:1,brokerName:'토스증권',accountName:'주식계좌',accountDiv:'REAL',marketScope:'DOMESTIC',quantity:2,currentPrice:100,currencyCode:'KRW'},
    {holdingId:102,accountId:2,brokerName:'토스증권',accountName:'연금',accountDiv:'REAL',marketScope:'DOMESTIC',quantity:3,currentPrice:200,currencyCode:'KRW'},
    {holdingId:103,accountId:4,brokerName:'토스증권',accountName:'가상계좌',accountDiv:'SCENARIO',marketScope:'DOMESTIC',quantity:9,currentPrice:200,currencyCode:'KRW'},
  ];
  const originalHoldings=structuredClone(holdings),{ctx,elements,server,requests}=setup(accounts,false,holdings);
  const draft={holdingId:202,broker:'다른 증권사',ledger:'실제',qty:3,price:200,currency:'KRW'};ctx.rows=[draft];
  await ctx.deleteRegisteredAccount(1);select(elements,accounts[0]);ctx.syncSelectedPrincipal(false);
  await elements['aa-account-save'].onclick();
  assert.equal(server.length,4);assert.equal(server[0].isActive,true);assert.equal(server[1].isActive,true);
  assert.equal(server[0].accountName,'주식계좌');assert.equal(server[1].accountName,'연금');
  assert.equal(server[0].principalKrw,600000);assert.equal(server[1].principalKrw,400000);
  assert.equal(savedBroker(ctx,'토스증권').principalKrw,1000000);assert.ok(ctx.rows.includes(draft));
  assert.equal(server[0].registeredAt,'2026-11-03 12:34:56');assert.equal(server[1].registeredAt,'2026-11-03 12:34:56');
  assert.equal(savedBroker(ctx,'토스증권').registeredAt,'2026-11-03 12:34:56');
  assert.ok(elements['aa-registered-body'].innerHTML.includes('2026-11-03 12:34:56'));
  assert.equal(ctx.rows.filter(row=>[101,102].includes(row.holdingId)).length,2);assert.ok(!ctx.rows.some(row=>row.holdingId===103));
  assert.deepEqual(holdings,originalHoldings);assert.equal(Object.hasOwn(requests[1],'accountName'),false);
  assert.equal(requests[1].updatePrincipal,false);
  await ctx.loadRegisteredAccountHoldings('토스증권','REAL');assert.equal(ctx.rows.length,3);
});

test('holdings need only a broker and API payload omits the historical account name', () => {
  const {ctx}=setup();
  const row={holdingId:22,broker:'토스증권',account:'옛 계좌명',ledger:'실제',ticker:'005930',name:'삼성전자',region:'국내',term:'장기',qty:'4',avg:'100',price:'200',exchangeRate:'1',currency:'KRW',memo:''};
  const body=ctx.payload(row);
  assert.equal(body.holdingId,22);assert.equal(body.brokerName,'토스증권');assert.equal(body.quantity,'4');
  assert.equal(Object.hasOwn(body,'accountName'),false);delete row.account;assert.ok(ctx.complete(row));
});

test('editing stays unsaved and explicit save follows the row after another is removed', async () => {
  const sent=[],statuses=[];
  const ctx=vm.createContext({sent,statuses,fetch:async(url,options)=>{sent.push(JSON.parse(options.body));return {ok:true,json:async()=>({ok:true,holdingId:22})};}});
  vm.runInContext(`
    var rows=[{id:1,broker:'A',ledger:'REAL'},{id:2,broker:'B',ledger:'REAL'}],saveTimers=new Map(),api='/holdings';
    function complete(){return true;}function payload(row){return row;}function notice(){}function renderStatus(i){statuses.push(i);}async function jsonResponse(res){return res.json();}
    ${source.slice(source.indexOf('  async function saveRow('),source.indexOf('  function renderStatus('))}
  `,ctx);
  await ctx.saveRow(1,false);assert.equal(sent.length,0);assert.equal(ctx.rows[1].state,'dirty');
  const kept=ctx.rows[1];ctx.rows=[kept];await ctx.saveRow(0,true);
  assert.equal(sent.length,1);assert.equal(sent[0].id,2);assert.equal(kept.holdingId,22);assert.equal(kept.state,'saved');
});
test('one registered broker fills every new row and renders a plain noneditable label',()=>{const {ctx}=setup([accounts[0]]);const first=ctx.blank(),second=ctx.blank();assert.equal(first.broker,'토스증권');assert.equal(second.broker,'토스증권');const html=ctx.brokerCell(first,0);assert.ok(html.includes('토스증권'));assert.ok(!/<input|<select/.test(html));});
test('multiple brokers render only registered choices and retain the chosen broker',()=>{const {ctx}=setup(accounts);const row=ctx.blank();row.broker='다른 증권사';const html=ctx.brokerCell(row,1);assert.match(html,/<select/);assert.ok(html.includes('value="다른 증권사" selected'));assert.ok(html.includes('value="토스증권"'));assert.ok(!html.includes('<input'));});
test('broker defaults follow row ledger and never overwrite existing holdings',()=>{const {ctx,view}=setup(accounts);ctx.pageDiv='';ctx.registeredAccounts=view('');assert.equal(ctx.rowDefaultBroker('가상'),'토스증권');assert.equal(ctx.rowBrokerNames({ledger:'실제'}).length,2);const row={holdingId:5,broker:'기존 증권사',ledger:'가상'};ctx.brokerCell(row,0);assert.equal(row.broker,'기존 증권사');ctx.registeredAccounts=[];assert.equal(ctx.blank().broker,'');assert.match(ctx.brokerCell({broker:'',holdingId:null},0),/증권사 등록 필요/);});
test('adding a second registered broker switches the cell to a dropdown without losing its first selection',()=>{const {ctx}=setup([accounts[0]]);const row=ctx.blank();assert.ok(!ctx.brokerCell(row,0).includes('<select'));ctx.registeredAccounts.push({brokerName:'새 증권사',accountDiv:'REAL'});const html=ctx.brokerCell(row,0);assert.ok(html.includes('<select'));assert.ok(html.includes('value="토스증권" selected'));assert.equal(row.broker,'토스증권');});
function manualSaveView(items, failFirst=false){
 const sent=[],pending=[],controls=[];const elements={'aa-save':{textContent:'저장'},'aa-body':{}};let messages=[];
 const context=vm.createContext({rows:items,savingHoldings:false,saleBusy:false,saveTimers:new Map(),api:'/holdings',sent,document:{querySelectorAll:()=>controls},fetch:(url,opts)=>new Promise(resolve=>{sent.push(JSON.parse(opts.body));pending.push(resolve);}),elements});
 vm.runInContext(`function $(id){return elements[id];}function notice(t){message=t;}function uploadDialog(){}function renderStatus(){}function render(){}function syncAccountSave(){}function n(v){return Number(String(v||0).replace(/,/g,""))||0;}function complete(r){return !!r.name;}function payload(r){return {...r};}function ledgerCode(v){return v;}async function jsonResponse(r){return r.json();}${source.slice(source.indexOf('  async function saveRow('),source.indexOf('  function renderStatus('))}`,context);
 return {context,sent,pending,elements};
}
const flushSaves=async()=>{for(let i=0;i<8;i++)await Promise.resolve();};
test('holding registration dates load from the server and survive subsequent edits',async()=>{
 const {ctx}=setup();
 assert.equal(ctx.fromServer({registeredDate:'2026-11-06 09:34:56'}).registeredDate,'2026-11-06 09:34:56');
 assert.equal(ctx.fromServer({}).registeredDate,'');
 const h=manualSaveView([{name:'아이온큐',state:'new'}]);
 const first=h.context.saveHoldings();await flushSaves();
 h.pending[0]({ok:true,json:async()=>({ok:true,holdingId:10,registeredDate:'2026-11-06 09:34:56'})});await first;
 assert.equal(h.context.rows[0].registeredDate,'2026-11-06 09:34:56');
 h.context.rows[0].qty='5';h.context.rows[0].state='dirty';
 const edit=h.context.saveHoldings();await flushSaves();
 h.pending[1]({ok:true,json:async()=>({ok:true,holdingId:10,registeredDate:'2026-11-06 09:34:56'})});await edit;
 assert.equal(h.context.rows[0].registeredDate,'2026-11-06 09:34:56');
});
test('repeated save clicks create one request and subsequent rows save sequentially',async()=>{
 const h=manualSaveView([{broker:'A',ledger:'REAL',region:'국내',term:'장기',ticker:'1',name:'첫종목',state:'dirty'},{broker:'A',ledger:'REAL',region:'국내',term:'장기',ticker:'2',name:'둘째종목',state:'dirty'}]);
 const first=h.context.saveHoldings();h.context.saveHoldings();await flushSaves();assert.equal(h.sent.length,1);
 h.pending[0]({ok:true,json:async()=>({ok:true,holdingId:11})});await flushSaves();assert.equal(h.sent.length,2);
 h.pending[1]({ok:true,json:async()=>({ok:true,holdingId:12})});await first;
 assert.equal(h.context.rows[0].holdingId,11);assert.equal(h.context.rows[1].holdingId,12);assert.equal(h.context.savingHoldings,false);
 await h.context.saveHoldings();assert.equal(h.sent.length,2);
});
test('a failed save keeps unsaved data and retry does not repeat previously saved rows',async()=>{
 const h=manualSaveView([{holdingId:1,name:'완료',state:'saved'},{name:'수정',state:'dirty'}]);
 const save=h.context.saveHoldings();await flushSaves();h.pending[0]({ok:false,json:async()=>({message:'실패'})});await save;
 assert.equal(h.context.rows[1].state,'error');assert.equal(h.context.rows[1].name,'수정');assert.equal(h.context.savingHoldings,false);
 const retry=h.context.saveHoldings();await flushSaves();h.pending[1]({ok:true,json:async()=>({ok:true,holdingId:2})});await retry;
 assert.equal(h.sent.length,2);assert.ok(h.sent.every(r=>r.name==='수정'));
});
test('duplicate new stock rows are rejected before writing anything',async()=>{
 const row={broker:'토스',ledger:'REAL',region:'국내',term:'장기',ticker:'005930',name:'삼성전자',state:'dirty'};
 const h=manualSaveView([{...row},{...row}]);await h.context.saveHoldings();assert.equal(h.sent.length,0);assert.match(h.context.message,/같은 종목/);
});

test('Excel import stages changes without HTTP writes and keeps the existing holding ID',async()=>{
 const {ctx,elements,requests}=setup([accounts[0]]);elements['aa-upload-broker'].value='토스증권';
 ctx.rows=[{holdingId:99,broker:'토스증권',ledger:'실제',region:'국내',term:'장기',ticker:'005930',name:'삼성전자',qty:'1',avg:'100',currency:'KRW',state:'saved'}];
 const matrix=[['구분','투자 기간','종목코드','종목명','수량','평균단가'],['국내','장기','005930','삼성전자',4,100]];
 await ctx.importData(matrix);assert.equal(requests.length,0);assert.equal(ctx.rows.length,1);assert.equal(ctx.rows[0].holdingId,99);assert.equal(ctx.rows[0].qty,'4');assert.equal(ctx.rows[0].state,'dirty');
});

test('different purchase prices of the same stock save as independent rows',async()=>{
 const base={broker:'토스',ledger:'REAL',region:'해외',term:'장기',ticker:'IONQ',name:'아이온큐',currency:'USD',state:'dirty'};
 const h=manualSaveView([{...base,avg:'28.88',qty:'30'},{...base,avg:'28.17',qty:'5'}]);
 const save=h.context.saveHoldings();await flushSaves();assert.equal(h.sent.length,1);
 h.pending[0]({ok:true,json:async()=>({ok:true,holdingId:1})});await flushSaves();assert.equal(h.sent.length,2);
 h.pending[1]({ok:true,json:async()=>({ok:true,holdingId:2})});await save;
 assert.equal(h.context.rows[0].holdingId,1);assert.equal(h.context.rows[1].holdingId,2);assert.equal(h.sent[0].avg,'28.88');assert.equal(h.sent[1].avg,'28.17');
});
test('import preserves an existing lot and stages a second purchase price separately',async()=>{
 const {ctx,elements}=setup([accounts[0]]);elements['aa-upload-broker'].value='토스증권';
 ctx.rows=[{holdingId:99,broker:'토스증권',ledger:'실제',region:'국내',term:'장기',ticker:'005930',name:'삼성전자',currency:'KRW',qty:'1',avg:'100',state:'saved'}];
 await ctx.importData([['구분','투자 기간','종목코드','종목명','수량','구매가'],['국내','장기','005930','삼성전자',4,200]]);
 assert.equal(ctx.rows.length,2);assert.equal(ctx.rows[0].holdingId,99);assert.equal(ctx.rows[0].avg,'100');assert.equal(ctx.rows[1].holdingId,null);assert.equal(ctx.rows[1].avg,'200');
});

test('a foreign import without currency or rate stages USD for automatic FX instead of 1300',async()=>{
 const {ctx,elements}=setup([accounts[0]]);elements['aa-upload-broker'].value='토스증권';
 await ctx.importData([['구분','투자 기간','종목명','수량','구매가'],['해외','장기','아이온큐',1,28.88]]);
 assert.equal(ctx.rows[0].currency,'USD');assert.equal(ctx.rows[0].exchangeRate,'');assert.equal(ctx.rows[0].fxManual,false);
});
test('an explicit imported exchange rate is retained as a manual value',async()=>{
 const {ctx,elements}=setup([accounts[0]]);elements['aa-upload-broker'].value='토스증권';
 await ctx.importData([['구분','투자 기간','종목명','수량','구매가','통화','환율'],['해외','장기','아이온큐',1,28.88,'USD',1488.75]]);
 assert.equal(ctx.rows[0].exchangeRate,'1488.75');assert.equal(ctx.rows[0].fxManual,true);
});

test('average unit price header aliases import actual values unchanged into avgBuyPrice, including legacy names',async()=>{
 const headers=['평균단가','평균 단가','평균매입단가','평균매수단가','평균매입가','평균매수가','매입단가','매수단가','구매가','구입가'];
 for(const header of headers){
  const {ctx,elements,requests}=setup([accounts[0]]);elements['aa-upload-broker'].value='토스증권';
  const result=await ctx.importData([
   ['구분','투자 기간','종목코드','종목명','통화','수량','환율',header,'현재가'],
   ['해외','장기','IONQ','아이온큐','USD','3.5','1,334.02','1,234.5678','9,999.99']
  ]);
  assert.equal(result.error,false,header);assert.equal(requests.length,0,header);assert.equal(ctx.rows.length,1,header);
  const row=ctx.rows[0],payload=ctx.payload(row);
  assert.equal(row.avg,'1,234.5678',header);assert.ok(ctx.complete(row),header);assert.equal(row.state,'dirty',header);
  assert.equal(payload.avgBuyPrice,1234.5678,header);assert.equal(payload.quantity,'3.5',header);
  assert.equal(payload.currentPrice,9999.99,header);assert.equal(payload.exchangeRate,1334.02,header);
  assert.equal(payload.currencyCode,'USD',header);
 }
});

test('upload header normalization accepts BOM, line wraps, fullwidth units and common trailing currency labels',async()=>{
 const headers=['\ufeff평균\n 단가 (원)','평균매입단가\r\n(USD)','평균매수단가 ($)','매입단가 [KRW]','평균단가（ＵＳＤ）','  평균\u00a0매입가\t（원）  '];
 for(const header of headers){
  const {ctx,elements,requests}=setup([accounts[0]]);elements['aa-upload-broker'].value='토스증권';
  await ctx.importData([
   ['\ufeff구분','투자\n기간','종목명',' 보유\n 수량 ',header,'통화','환율'],
   ['국내','중기','삼성전자','2.25','72,345.6789','KRW',1]
  ]);
  assert.equal(requests.length,0,header);assert.equal(ctx.rows.length,1,header);
  assert.equal(ctx.rows[0].term,'중기',header);assert.equal(ctx.rows[0].qty,'2.25',header);
  assert.equal(ctx.rows[0].avg,'72,345.6789',header);assert.equal(ctx.payload(ctx.rows[0]).avgBuyPrice,72345.6789,header);
 }
});

test('missing average unit price header fails before changing existing rows or making HTTP requests',async()=>{
 const {ctx,elements,requests}=setup([accounts[0]]);elements['aa-upload-broker'].value='토스증권';
 const existing={holdingId:99,broker:'토스증권',ledger:'실제',region:'국내',term:'장기',ticker:'005930',name:'삼성전자',currency:'KRW',qty:'4',avg:'70000',memo:'유지할 내용',state:'saved'};
 const originalRows=[existing];ctx.rows=originalRows;
 const http=[];ctx.fetch=async(...args)=>{http.push(args);throw new Error('unexpected request');};
 await assert.rejects(ctx.importData([
  ['구분','투자 기간','종목코드','종목명','수량','통화','현재가'],
  ['국내','장기','005930','삼성전자',100,'KRW',90000]
 ]),/평균단가.*열/);
 assert.equal(ctx.rows,originalRows);assert.equal(ctx.rows[0],existing);assert.equal(existing.qty,'4');assert.equal(existing.avg,'70000');
 assert.equal(existing.memo,'유지할 내용');assert.equal(existing.state,'saved');assert.equal(requests.length,0);assert.equal(http.length,0);
});

test('ambiguous average price aliases are rejected atomically instead of silently choosing a column',async()=>{
 for(const priceHeaders of [['평균단가','구매가'],['평균 단가 (원)','평균매입단가 [KRW]']]){
  const {ctx,elements,requests}=setup([accounts[0]]);elements['aa-upload-broker'].value='토스증권';
  const existing={holdingId:99,broker:'토스증권',ledger:'실제',region:'국내',term:'장기',ticker:'005930',name:'삼성전자',currency:'KRW',qty:'4',avg:'70000',state:'saved'};
  const originalRows=[existing];ctx.rows=originalRows;
  await assert.rejects(ctx.importData([
   ['구분','투자 기간','종목코드','종목명','수량',...priceHeaders],
   ['국내','장기','005930','삼성전자',9,70000,80000]
  ]),/평균단가.*열.*여러 개/);
  assert.equal(ctx.rows,originalRows);assert.equal(ctx.rows[0],existing);assert.equal(existing.qty,'4');assert.equal(existing.avg,'70000');
  assert.equal(existing.state,'saved');assert.equal(requests.length,0);
 }
});

test('blank imported average prices remain incomplete drafts with a warning and explicit zero stays distinct',async()=>{
 const {ctx,elements,requests}=setup([accounts[0]]);elements['aa-upload-broker'].value='토스증권';
 const result=await ctx.importData([
  ['구분','투자 기간','종목명','수량','평균단가','현재가','통화','환율'],
  ['국내','장기','빈 가격',2,'',99999,'KRW',1],
  ['국내','장기','누락 가격',3,null,88888,'KRW',1],
  ['국내','장기','명시한 영',4,0,77777,'KRW',1]
 ]);
 assert.equal(result.error,false);assert.match(result.text,/평균단가가 비어 있는 2개 행은 입력 후 저장/);
 assert.equal(ctx.rows[0].avg,'');assert.equal(ctx.rows[1].avg,'');assert.equal(ctx.rows[2].avg,'0');
 assert.equal(Boolean(ctx.complete(ctx.rows[0])),false);assert.equal(Boolean(ctx.complete(ctx.rows[1])),false);assert.ok(ctx.complete(ctx.rows[2]));
 assert.ok(ctx.rows.every(row=>row.state==='dirty'));assert.ok(ctx.rows.every(row=>row.holdingId===null));assert.equal(requests.length,0);
 vm.runInContext(`function renderStatus(){}function uploadDialog(){}${source.slice(source.indexOf('  async function saveRow('),source.indexOf('  function renderStatus('))}`,ctx);
 await ctx.saveHoldings();
 assert.equal(requests.length,0);assert.equal(ctx.rows[0].state,'required');assert.equal(ctx.rows[1].state,'required');
 assert.equal(ctx.rows[0].avg,'');assert.equal(ctx.rows[1].avg,'');assert.equal(ctx.rows[2].avg,'0');
 assert.match(ctx.lastNotice,/평균단가/);
});

test('downloaded Excel template uses average unit price and roundtrips through the real import and payload functions',async()=>{
 const {ctx,elements,requests}=setup([accounts[0]]);elements['aa-upload-broker'].value='토스증권';elements['aa-download']={};
 let sample,download;
 const XLSX={utils:{
  aoa_to_sheet(matrix){sample=Array.from(matrix,row=>Array.from(row));return {matrix};},
  book_new(){return {sheets:[]};},
  book_append_sheet(workbook,sheet,name){workbook.sheets.push({sheet,name});}
 },writeFile(workbook,filename){download={workbook,filename};}};
 ctx.XLSX=XLSX;ctx.window={XLSX};
 vm.runInContext(source.slice(source.indexOf('  $("aa-download").onclick='),source.indexOf('  var botPanel=')),ctx);
 elements['aa-download'].onclick();
 assert.ok(sample);assert.equal(sample[0].filter(header=>header==='평균단가').length,1);
 assert.equal(sample[0].includes('구매가'),false);assert.equal(sample[0].includes('구입가'),false);
 assert.equal(download.filename,'전체계좌_업로드_양식.xlsx');assert.equal(download.workbook.sheets[0].name,'전체계좌');
 await ctx.importData(sample);
 assert.equal(ctx.rows.length,1);assert.equal(ctx.rows[0].avg,'70000');assert.equal(ctx.rows[0].qty,'10');
 assert.equal(ctx.payload(ctx.rows[0]).avgBuyPrice,70000);assert.equal(ctx.payload(ctx.rows[0]).quantity,'10');
 assert.equal(ctx.rows[0].state,'dirty');assert.ok(ctx.complete(ctx.rows[0]));assert.equal(requests.length,0);
});

const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const source=fs.readFileSync(path.join(__dirname,'../../main/webapp/resources/js/page/all-accounts.js'),'utf8');
const row=(id,qty='3',overrides={})=>({holdingId:id,qty,savedQty:qty,name:'아이온큐',ticker:'IONQ',avg:'20',memo:'',state:'saved',...overrides});
function setup(initial=[row(1),row(2),row(3)]){
  const handlers={},events=[],elements={'aa-open-sale':{disabled:false}},controls=[{disabled:false},{disabled:true}],loads=[];
  const ctx=vm.createContext({rows:initial,saleBusy:false,savingHoldings:false,holdingDeletes:0,deletingAccounts:new Set(),saveTimers:new Map(),purchaseHistoryLots:['old detail'],renderCount:0,
    document:{querySelectorAll:()=>controls,addEventListener:(type,fn)=>handlers[type]=fn,dispatchEvent:event=>events.push(event)},
    CustomEvent:function(type,options){this.type=type;this.detail=options.detail;},$:id=>elements[id],
    load:options=>{loads.push(options);return Promise.resolve('refreshed');}
  });
  vm.runInContext(`function render(){renderCount++;}
    ${source.slice(source.indexOf('  var saleControlStates='),source.indexOf('  initExchangeInfo();',source.indexOf('  var saleControlStates=')))}`,ctx);
  return {ctx,handlers,events,elements,controls,loads};
}

test('sale allocations remove fully consumed grid rows and preserve exact partial balance',()=>{
  const original=[row(1,'5'),row(2,'2'),row(3,'1')],h=setup(original);
  h.ctx.saveTimers.set(original[2],Promise.resolve());
  h.ctx.applySaleToRows({allocations:[{holdingId:3,remainingQuantity:'0',deleted:true},{holdingId:2,remainingQuantity:'1.12345678',deleted:false}]});
  assert.deepEqual(Array.from(h.ctx.rows,r=>r.holdingId),[1,2]);
  assert.equal(h.ctx.rows[0],original[0]);assert.equal(h.ctx.rows[0].qty,'5');
  assert.equal(h.ctx.rows[1],original[1]);assert.equal(h.ctx.rows[1].qty,'1.12345678');assert.equal(h.ctx.rows[1].savedQty,'1.12345678');
  assert.equal(h.ctx.rows[1].state,'saved');assert.equal(h.ctx.rows[1].error,'');
  assert.equal(h.ctx.saveTimers.has(original[2]),false);assert.equal(h.ctx.purchaseHistoryLots,null);assert.equal(h.ctx.renderCount,1);
});

test('empty placeholder rows allow selling while entered or edited holdings require saving',()=>{
  const h=setup([row(1),{holdingId:null,name:'',ticker:'',qty:'',avg:'',memo:'',broker:'토스',currency:'KRW',exchangeRate:'1',state:'new'}]);
  assert.equal(h.ctx.hasUnsavedSaleRows(),false);
  h.ctx.rows[1].name='삼성전자';assert.equal(h.ctx.hasUnsavedSaleRows(),true);
  h.ctx.rows[1].name='';h.ctx.rows[0].state='dirty';assert.equal(h.ctx.hasUnsavedSaleRows(),true);
  h.ctx.rows[0].state='saved';h.ctx.rows[1].qty='0';assert.equal(h.ctx.hasUnsavedSaleRows(),true);
});

test('sale busy state locks current and rerendered controls then restores prior disabled state',()=>{
  const h=setup();h.handlers['aa:sale-saving']({detail:{saving:true}});
  assert.ok(h.controls.every(c=>c.disabled));assert.equal(h.elements['aa-open-sale'].disabled,true);
  h.controls.push({disabled:false});h.handlers['aa:sale-context-request']();
  assert.ok(h.controls.every(c=>c.disabled));assert.equal(h.events.at(-1).detail.saving,true);
  h.handlers['aa:sale-saving']({detail:{saving:false}});
  assert.deepEqual(h.controls.map(c=>c.disabled),[false,true,false]);assert.equal(h.elements['aa-open-sale'].disabled,false);
  h.ctx.holdingDeletes=1;h.handlers['aa:sale-context-request']();assert.equal(h.events.at(-1).detail.saving,true);
  h.ctx.holdingDeletes=0;h.ctx.deletingAccounts.add('account');h.handlers['aa:sale-context-request']();assert.equal(h.events.at(-1).detail.saving,true);
});

test('sale completion applies rows immediately and supplies an awaited preservation refresh',async()=>{
  const h=setup();const event={detail:{sale:{allocations:[{holdingId:3,remainingQuantity:'0',deleted:true}]}}};
  h.handlers['aa:sale-saved'](event);
  assert.equal(h.ctx.rows.length,2);assert.equal(h.loads.length,1);
  assert.deepEqual({...h.loads[0]},{silent:true,preserveOnError:true,throwOnError:true});
  assert.equal(await event.detail.refresh,'refreshed');
});

test('a failed post-sale holdings refresh keeps the server-confirmed remainder and rejects visibly',async()=>{
  const h=setup();h.ctx.applySaleToRows({allocations:[{holdingId:3,remainingQuantity:'0',deleted:true},{holdingId:2,remainingQuantity:'1',deleted:false}]});
  const confirmed=h.ctx.rows,notices=[];
  Object.assign(h.ctx,{fetch:async()=>({ok:false}),holdingsUrl:()=>'/api/stock-accounts/holdings',notice:(message,error)=>notices.push({message,error}),loadPrincipal:async()=>{},loadRegisteredAccounts:async()=>{},fromServer:value=>value});
  vm.runInContext(source.slice(source.indexOf('  async function load(options)'),source.indexOf('  async function saveRow(')),h.ctx);
  await assert.rejects(h.ctx.load({silent:true,preserveOnError:true,throwOnError:true}),/계좌 내역 조회 실패/);
  assert.equal(h.ctx.rows,confirmed);assert.deepEqual(Array.from(h.ctx.rows,r=>r.qty),['3','1']);
  assert.equal(notices.at(-1).error,true);
});

test('an edited quantity sends its original saved decimal as the concurrency expectation',()=>{
  const ctx=vm.createContext({});
  vm.runInContext(`function n(v){return Number(v)||0;}function ledgerCode(v){return v==='가상'?'SCENARIO':'REAL';}function ledgerLabel(v){return v==='SCENARIO'?'가상':'실제';}
    ${source.slice(source.indexOf('  function payload('),source.indexOf('  function holdingsUrl('))}
  `,ctx);
  const holding=ctx.fromServer({holdingId:2,quantity:'0.12345678',marketScope:'OVERSEAS',currencyCode:'USD',accountDiv:'REAL'});
  holding.qty='0.2';
  assert.equal(ctx.payload(holding).expectedQuantity,'0.12345678');assert.equal(ctx.payload(holding).quantity,'0.2');
  const large=ctx.fromServer({quantity:123456789012.12346,quantityExact:'123456789012.12345678'});
  assert.equal(large.qty,'123456789012.12345678');
  assert.equal(ctx.payload(large).quantity,'123456789012.12345678');
  assert.equal(ctx.payload(large).expectedQuantity,'123456789012.12345678');
});

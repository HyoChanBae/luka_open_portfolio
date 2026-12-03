const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const source=fs.readFileSync(path.join(__dirname,'../../main/webapp/resources/js/page/stock-sale.js'),'utf8');
const markup=fs.readFileSync(path.join(__dirname,'../../main/webapp/WEB-INF/views/fragments/stock-sale-dialog.jsp'),'utf8');
const group=()=>({holdingId:10,stockName:'아이온큐',shortCode:'IONQ',currencyCode:'USD',marketScope:'OVERSEAS',accountDiv:'REAL',quantity:'37',lots:[
  {holdingId:12,brokerName:'최근 매수',quantity:'2',avgBuyPrice:'25',exchangeRate:'1300',registeredDate:'2026-11-03 12:00:00'},
  {holdingId:11,brokerName:'중간 매수',quantity:'5',avgBuyPrice:'22',exchangeRate:'1300',registeredDate:'2026-11-02 12:00:00'},
  {holdingId:10,brokerName:'이전 매수',quantity:'30',avgBuyPrice:'20',exchangeRate:'1300',registeredDate:'2026-11-01 12:00:00'}]});
const sold=()=>({saleId:'sale-1',stockName:'아이온큐',currencyCode:'USD',quantity:'6',remainingQuantity:'31',realizedUsd:'42',realizedKrw:'60000',price:'30',executedAt:'2026-11-09T10:00:00',allocations:[{holdingId:12,soldQuantity:'2',remainingQuantity:'0',deleted:true},{holdingId:11,soldQuantity:'4',remainingQuantity:'1',deleted:false}]});
function view(options={}){
  const elements={},events=[],requests=[],gets=[],handlers={},context={dirty:false,saving:false},state={groups:[group()],sales:[],posts:0,ids:0};
  function el(id){return elements[id]||(elements[id]={id,value:'',textContent:'',innerHTML:'',hidden:false,disabled:false,readOnly:false,open:false,dataset:{},listeners:{},classList:{toggle(name,on){this[name]=on;}},addEventListener(type,fn){this.listeners[type]=fn;},focus(){state.focused=id;},showModal(){this.open=true;},close(){this.open=false;if(this.listeners.close)this.listeners.close();},querySelectorAll(){return [];}});}
  for(const match of markup.matchAll(/\bid="([^"]+)"/g))el(match[1]);el('aa-open-sale');
  el('aa-sale-dialog').dataset={apiUrl:'/api/stock-accounts/sales',accountDiv:options.integrated?'':'REAL'};
  const formIds=['aa-sale-division','aa-sale-stock','aa-sale-quantity','aa-sale-price','aa-sale-fx','aa-sale-executed','aa-sale-all','aa-sale-submit'];
  el('aa-sale-form').querySelectorAll=()=>formIds.map(el);el('aa-sale-dialog').querySelectorAll=()=>[{textContent:''}];
  const document={getElementById:el,addEventListener(type,fn){handlers[type]=fn;},dispatchEvent(event){
    events.push(event);if(handlers[event.type])handlers[event.type](event);
    if(event.type==='aa:sale-context-request')this.dispatchEvent({type:'aa:sale-context',detail:{...context}});
    if(event.type==='aa:sale-saving'){context.saving=event.detail.saving;this.dispatchEvent({type:'aa:sale-context',detail:{...context}});}
    if(event.type==='aa:sale-saved'){state.lastSale=event.detail.sale;event.detail.refresh=options.refresh?options.refresh(event.detail.sale):Promise.resolve();}
  }};
  const crypt={randomUUID:()=>`11111111-1111-4111-8111-${String(++state.ids).padStart(12,'0')}`,getRandomValues:array=>{array.fill(++state.ids);return array;}};if(options.noRandomUUID)delete crypt.randomUUID;
  const ctx=vm.createContext({document,CustomEvent:function(type,init){this.type=type;this.detail=init&&init.detail;},crypto:crypt,Uint8Array,Intl,fetch:async(url,init)=>{
    if(init){const body=JSON.parse(init.body);requests.push(body);state.posts++;if(options.post)return options.post(body,state.posts,state);return {ok:true,json:async()=>({ok:true,sale:sold()})};}
    gets.push(url);if(options.get)return options.get(url,state);
    return {ok:true,json:async()=>url.includes('/options?')?{groups:state.groups}:{sales:state.sales}};
  }});
  vm.runInContext(source,ctx);
  return {elements,events,requests,gets,context,state,open:()=>el('aa-open-sale').listeners.click(),input:()=>el('aa-sale-form').listeners.input(),submit:()=>el('aa-sale-form').listeners.submit({preventDefault(){}}),fields(qty='6',price='30',fx='1400'){el('aa-sale-quantity').value=qty;el('aa-sale-price').value=price;el('aa-sale-fx').value=fx;el('aa-sale-executed').value='2026-11-09T10:00:00';this.input();}};
}
test('preview consumes latest registrations first, removes full rows and retains a partial remainder',async()=>{
  const v=view();await v.open();v.fields();const html=v.elements['aa-sale-preview'].innerHTML;
  assert.ok(html.indexOf('최근 매수')<html.indexOf('중간 매수'));assert.ok(html.indexOf('중간 매수')<html.indexOf('이전 매수'));
  assert.match(html,/최근 매수<\/td><td>2<\/td><td>-2<\/td><td>0<\/td><td class="is-deleted">행 삭제/);
  assert.match(html,/중간 매수<\/td><td>5<\/td><td>-4<\/td><td>1<\/td><td class="is-changed">잔량 유지/);
  assert.match(html,/이전 매수<\/td><td>30<\/td><td>—<\/td><td>30<\/td>/);
  assert.equal(v.elements['aa-sale-available'].textContent,'37주');assert.equal(v.elements['aa-sale-submit'].disabled,false);
  v.elements['aa-sale-all'].listeners.click();assert.equal(v.elements['aa-sale-quantity'].value,'37');assert.equal((v.elements['aa-sale-preview'].innerHTML.match(/행 삭제/g)||[]).length,3);
});
test('fractional deduction stays exact and preserves server ordering when display timestamps match',async()=>{
  const v=view();v.state.groups=[{...group(),quantity:'0.3',lots:[{holdingId:1,quantity:'0.2',brokerName:'first-from-server',registeredDate:'2026-11-01 00:00:00'},{holdingId:2,quantity:'0.1',brokerName:'second-from-server',registeredDate:'2026-11-01 00:00:00'}]}];await v.open();v.fields('0.3');
  const html=v.elements['aa-sale-preview'].innerHTML;assert.ok(html.indexOf('first-from-server')<html.indexOf('second-from-server'));assert.equal((html.match(/행 삭제/g)||[]).length,2);assert.doesNotMatch(html,/000000000000|e-/);
});
test('oversells and unsaved changes are blocked without starting or unlocking a save',async()=>{
  const v=view();await v.open();v.fields('38');assert.equal(v.elements['aa-sale-submit'].disabled,true);await v.submit();assert.equal(v.requests.length,0);assert.match(v.elements['aa-sale-status'].textContent,/초과/);
  v.fields('6');v.context.saving=true;await v.submit();assert.equal(v.requests.length,0);assert.equal(v.context.saving,true);assert.equal(v.events.filter(e=>e.type==='aa:sale-saving').length,0);
  v.context.saving=false;v.context.dirty=true;await v.submit();assert.equal(v.requests.length,0);assert.match(v.elements['aa-sale-status'].textContent,/먼저 저장/);
});
test('unrepresentable server quantities cannot be submitted or filled through sell all',async()=>{
  const v=view();v.state.groups=[{...group(),quantity:'1.000000001'}];await v.open();v.fields('1');assert.equal(v.elements['aa-sale-submit'].disabled,true);assert.equal(v.elements['aa-sale-all'].disabled,true);
  v.elements['aa-sale-all'].listeners.click();assert.equal(v.elements['aa-sale-quantity'].value,'1');await v.submit();assert.equal(v.requests.length,0);assert.match(v.elements['aa-sale-status'].textContent,/정확히 확인/);
});
test('failed requests preserve inputs and reuse identity for retry, changed requests get a new identity',async()=>{
  const v=view({post:async()=>{throw new Error('연결 실패');}});await v.open();v.fields('0.00000001','0.12345678');await v.submit();await v.submit();
  assert.equal(v.requests[0].quantity,'0.00000001');assert.equal(v.requests[0].price,'0.12345678');assert.equal(v.requests[0].requestId,v.requests[1].requestId);assert.equal(v.elements['aa-sale-quantity'].value,'0.00000001');assert.equal(v.elements['aa-sale-status'].hidden,false);
  v.state.groups=[{...group(),holdingId:11,quantity:'31'}]; // A lost response may have deleted the previous anchor already.
  v.elements['aa-sale-close'].listeners.click();await v.open();await v.submit();assert.equal(v.requests[2].requestId,v.requests[0].requestId);assert.equal(v.requests[2].holdingId,v.requests[0].holdingId);assert.equal(v.requests[2].executedAt,v.requests[0].executedAt);
  v.elements['aa-sale-price'].value='31';await v.submit();assert.notEqual(v.requests[2].requestId,v.requests[3].requestId);assert.equal('fee'in v.requests[0],false);assert.equal('tax'in v.requests[0],false);
});
test('successful sale awaits grid refresh, suppresses repeats and shows remaining shares',async()=>{
  let release;const gate=new Promise(resolve=>{release=resolve;});const v=view({refresh:()=>gate});await v.open();v.fields();const pending=v.submit();
  for(let i=0;i<8;i++)await Promise.resolve();assert.equal(v.state.lastSale.saleId,'sale-1');assert.equal(v.elements['aa-sale-submit'].disabled,true);assert.equal(v.elements['aa-sale-close'].disabled,true);await v.submit();assert.equal(v.requests.length,1);
  let blocked=false;v.elements['aa-sale-dialog'].listeners.cancel({preventDefault(){blocked=true;}});assert.equal(blocked,true);
  release();await pending;assert.equal(v.elements['aa-sale-quantity'].value,'');assert.match(v.elements['aa-sale-status'].textContent,/6주 매도를 기록했습니다.*31주/);assert.match(v.elements['aa-sale-status'].textContent,/\$42\.00/);assert.equal(v.context.saving,false);
  v.elements['aa-sale-close'].listeners.click();assert.equal(v.elements['aa-sale-dialog'].open,false);assert.equal(v.state.focused,'aa-open-sale');
});
test('a definitive server rejection refreshes availability without discarding typed amounts',async()=>{
  const v=view({post:async(body,count,state)=>{state.groups=[{...group(),quantity:'3'}];return {ok:false,status:409,json:async()=>({message:'보유 수량이 변경되었습니다.'})};}});await v.open();v.fields();await v.submit();
  assert.equal(v.elements['aa-sale-quantity'].value,'6');assert.equal(v.elements['aa-sale-available'].textContent,'3주');assert.equal(v.elements['aa-sale-submit'].disabled,true);assert.match(v.elements['aa-sale-status'].textContent,/보유 수량이 변경/);
});
test('refresh failure after a committed sale is reported as a refresh error, not an unrecorded sale',async()=>{
  const v=view({refresh:()=>Promise.reject(new Error('refresh'))});await v.open();v.fields();await v.submit();assert.equal(v.requests.length,1);assert.match(v.elements['aa-sale-status'].textContent,/매도는 저장됐지만 화면 갱신에 실패/);assert.equal(v.elements['aa-sale-quantity'].value,'');
});
test('integrated pages change account scope and KRW sales always use exchange rate one',async()=>{
  const v=view({integrated:true,get:async(url)=>({ok:true,json:async()=>({groups:[{...group(),accountDiv:url.includes('SCENARIO')?'SCENARIO':'REAL',currencyCode:'KRW'}]})})});await v.open();assert.equal(v.elements['aa-sale-division-label'].hidden,false);
  v.elements['aa-sale-division'].value='SCENARIO';v.elements['aa-sale-division'].listeners.change.call(v.elements['aa-sale-division']);for(let i=0;i<8;i++)await Promise.resolve();v.fields();
  assert.equal(v.elements['aa-sale-fx'].readOnly,true);assert.equal(v.elements['aa-sale-fx'].value,'1');await v.submit();assert.equal(v.requests[0].accountDiv,'SCENARIO');assert.equal(v.requests[0].exchangeRate,'1');assert.ok(v.gets.some(url=>url.endsWith('div=SCENARIO')));
});
test('HTTP environments can generate UUIDs and historical sale rows are escaped',async()=>{
  const v=view({noRandomUUID:true});await v.open();v.fields();await v.submit();assert.match(v.requests[0].requestId,/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
  v.state.sales=[{...sold(),stockName:'<script>x</script>'}];v.elements['aa-sale-history-details'].open=true;await v.elements['aa-sale-history-details'].listeners.toggle.call(v.elements['aa-sale-history-details']);for(let i=0;i<8;i++)await Promise.resolve();assert.match(v.elements['aa-sale-history'].innerHTML,/&lt;script&gt;/);assert.doesNotMatch(v.elements['aa-sale-history'].innerHTML,/<script>/);
});

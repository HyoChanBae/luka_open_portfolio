const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../../main/webapp/resources/js/page/all-accounts.js'),'utf8');

// Extract complete page functions while ignoring braces inside quoted strings/comments.
function pageFunction(name){
  const start=source.search(new RegExp('^  (?:async )?function '+name+'\\(', 'm'));
  assert.ok(start>=0,'missing page function '+name);
  let depth=0,quote='',comment='',escaped=false;
  for(let i=source.indexOf('{',start);i<source.length;i++){
    const char=source[i],next=source[i+1];
    if(comment==='line'){if(char==='\n')comment='';continue;}
    if(comment==='block'){if(char==='*'&&next==='/'){comment='';i++;}continue;}
    if(quote){if(escaped)escaped=false;else if(char==='\\')escaped=true;else if(char===quote)quote='';continue;}
    if(char==='/'&&next==='/'){comment='line';i++;continue;}
    if(char==='/'&&next==='*'){comment='block';i++;continue;}
    if(char==='"'||char==="'"||char==='`'){quote=char;continue;}
    if(char==='{')depth++;
    if(char==='}'&&--depth===0)return source.slice(start,i+1);
  }
  throw new Error('Unclosed function '+name);
}
const flush=()=>new Promise(resolve=>setImmediate(resolve));
function element(){
  return {disabled:false,hidden:false,textContent:'',value:0,dataset:{},attributes:{},style:{},
    setAttribute(key,value){this.attributes[key]=String(value);},removeAttribute(key){delete this.attributes[key];},
    focus(){this.focused=true;},addEventListener(){}};
}
function saveView(items){
  const sent=[],pending=[],dialogs=[],controls=[element(),{...element(),disabled:true}],elements={'aa-save':element(),'aa-snapshot':element()};
  const c=vm.createContext({rows:items,savingHoldings:false,saleBusy:false,saveTimers:new Map(),api:'/api/stock-accounts/holdings',
    document:{querySelectorAll:()=>controls},$:id=>elements[id],
    fetch:(url,options)=>new Promise(resolve=>{sent.push({url,body:JSON.parse(options.body)});pending.push(resolve);}),
    uploadDialog:(mode,message,labels,progress)=>dialogs.push({mode,message,progress:progress&&{...progress}}),
    notice(){},renderStatus(){},render(){},syncAccountSave(){},
    complete:r=>!!r.name,payload:r=>({...r}),n:v=>Number(v)||0,ledgerCode:v=>v,jsonResponse:r=>r.json()});
  vm.runInContext(['saveRow','lockHoldingControls','saveHoldings'].map(pageFunction).join('\n'),c);
  return {c,sent,pending,dialogs,controls,elements};
}
function success(id){return {ok:true,json:async()=>({ok:true,holdingId:id})};}
function row(name){return {holdingId:name,name,state:'dirty',currency:'KRW',avg:'100',qty:'2'};}

test('save progress counts confirmed rows, prevents duplicate clicks and reaches 100 only after every response',async()=>{
  const h=saveView([row('첫종목'),row('둘째종목'),row('셋째종목'),{...row('기존종목'),state:'saved'}]);
  const save=h.c.saveHoldings();await flush();await h.c.saveHoldings();
  assert.equal(h.sent.length,1);assert.equal(h.dialogs.at(-1).progress.percent,0);
  assert.ok(h.controls.every(el=>el.disabled));
  h.pending[0](success(1));await flush();
  assert.equal(h.sent.length,2);assert.equal(h.dialogs.at(-1).progress.percent,33);
  h.pending[1](success(2));await flush();
  assert.equal(h.sent.length,3);assert.equal(h.dialogs.at(-1).progress.percent,66);
  assert.ok(h.dialogs.every(d=>d.mode!=='done'));
  h.pending[2](success(3));await save;
  assert.equal(h.dialogs.at(-1).mode,'done');assert.equal(h.dialogs.at(-1).progress.percent,100);
  assert.equal(h.c.savingHoldings,false);assert.deepEqual(h.controls.map(el=>el.disabled),[false,true]);
});

test('partial save failure retains its actual percentage and retry saves only unfinished rows',async()=>{
  const h=saveView([row('첫종목'),row('둘째종목')]);
  const save=h.c.saveHoldings();await flush();h.pending[0](success(1));await flush();
  h.pending[1]({ok:false,json:async()=>({message:'저장 실패'})});await save;
  assert.equal(h.dialogs.at(-1).mode,'error');assert.equal(h.dialogs.at(-1).progress.percent,50);
  assert.equal(h.c.rows[0].state,'saved');assert.equal(h.c.rows[1].state,'error');
  assert.equal(h.c.rows[1].name,'둘째종목');assert.equal(h.c.savingHoldings,false);
  const retry=h.c.saveHoldings();await flush();assert.equal(h.sent.length,3);assert.equal(h.sent[2].body.name,'둘째종목');
  h.pending[2](success(2));await retry;assert.equal(h.dialogs.at(-1).progress.percent,100);
});

function streamContext(extra={}){
  const c=vm.createContext({TextDecoder,TextEncoder,ReadableStream,Response,JSON,Number,Error,jsonResponse:r=>r.json(),...extra});
  vm.runInContext(pageFunction('readSnapshotStream'),c);return c;
}
function responseChunks(text,byteByByte=false){
  const bytes=new TextEncoder().encode(text);
  return new Response(new ReadableStream({start(controller){
    if(byteByByte)for(const byte of bytes)controller.enqueue(Uint8Array.of(byte));else controller.enqueue(bytes);
    controller.close();
  }}),{headers:{'Content-Type':'application/x-ndjson'}});
}
const eventLine=event=>JSON.stringify(event)+'\n';

test('snapshot stream handles split UTF-8 and NDJSON records and waits for a committed done event',async()=>{
  const c=streamContext(),progress=[];
  const events=[{type:'progress',percent:25,message:'현재가 조회 1 / 2종목'},
    {type:'progress',percent:75,message:'스냅샷 저장 1 / 2종목'},
    {type:'done',ok:true,percent:100,snapshotId:7,holdingCount:2,unpricedCount:0}];
  const result=await c.readSnapshotStream(responseChunks(events.map(eventLine).join(''),true),value=>progress.push(value));
  assert.equal(result.snapshotId,7);assert.equal(result.ok,true);
  assert.deepEqual(progress.map(p=>p.percent),[25,75]);
  assert.equal(progress[0].message,'현재가 조회 1 / 2종목');
});

test('a missing completion, server failure, malformed stream and lost connection never report success',async()=>{
  const c=streamContext();
  for(const text of ['',eventLine({type:'progress',percent:90,message:'저장 확인 중'}),
    eventLine({type:'error',ok:false,message:'스냅샷 저장 실패'}),'{broken json}\n']){
    await assert.rejects(c.readSnapshotStream(responseChunks(text),()=>{}));
  }
  const failed=new Response(new ReadableStream({start(controller){controller.error(new Error('network lost'));}}));
  await assert.rejects(c.readSnapshotStream(failed,()=>{}));
  await assert.rejects(c.readSnapshotStream(new Response(JSON.stringify({message:'권한 없음'}),{status:403}),()=>{}),/권한 없음/);
});

function snapshotView(){
  const dialogs=[],requests=[],controls=[element(),{...element(),disabled:true}],elements={'aa-snapshot':element(),'aa-save':element()};
  let controller,prompts=0,memo='';
  const c=streamContext({rows:[{state:'saved',name:'아이온큐'}],savingHoldings:false,saleBusy:false,pageDiv:'REAL',api:'/api/stock-accounts/holdings',
    $:id=>elements[id],document:{querySelectorAll:()=>controls},
    window:{prompt(){prompts++;return memo;}},
    fetch:async(url,options)=>{requests.push({url,options});return new Response(new ReadableStream({start(c){controller=c;}}),{headers:{'Content-Type':'application/x-ndjson'}});},
    uploadDialog:(mode,message,labels,progress)=>dialogs.push({mode,message,progress:progress&&{...progress}}),
    notice(){},render(){},syncAccountSave(){}});
  vm.runInContext(pageFunction('lockHoldingControls'),c);
  const start=source.indexOf("  if($('aa-snapshot'))$('aa-snapshot').onclick=");
  assert.ok(start>=0);vm.runInContext(source.slice(start,source.indexOf('  var chartStocks=',start)),c);
  return {c,dialogs,requests,controls,elements,get prompts(){return prompts;},
    memo(value){memo=value;},push(event){controller.enqueue(new TextEncoder().encode(eventLine(event)));},end(){controller.close();}};
}

test('snapshot popup follows server progress, blocks repeated saves and confirms 100 after commit',async()=>{
  const h=snapshotView();const save=h.elements['aa-snapshot'].onclick();await flush();
  assert.equal(h.requests[0].url,'/api/stock-accounts/snapshots/stream');
  assert.deepEqual(JSON.parse(h.requests[0].options.body),{note:'',accountDiv:'REAL'});
  assert.equal(h.c.savingHoldings,true);assert.ok(h.controls.every(el=>el.disabled));
  h.push({type:'progress',percent:25,message:'현재가 조회 1 / 2종목'});await flush();
  assert.equal(h.dialogs.at(-1).mode,'busy');assert.equal(h.dialogs.at(-1).progress.percent,25);
  await h.elements['aa-snapshot'].onclick();assert.equal(h.prompts,1);assert.equal(h.requests.length,1);
  h.push({type:'done',ok:true,percent:100,snapshotId:1,holdingCount:2,unpricedCount:0});h.end();await save;
  assert.equal(h.dialogs.at(-1).mode,'done');assert.equal(h.dialogs.at(-1).progress.percent,100);
  assert.equal(h.c.savingHoldings,false);assert.deepEqual(h.controls.map(el=>el.disabled),[false,true]);
});

test('snapshot failure retains progress, releases controls and never automatically retries',async()=>{
  const h=snapshotView();const save=h.elements['aa-snapshot'].onclick();await flush();
  h.push({type:'progress',percent:50,message:'스냅샷 저장 중'});await flush();h.end();await save;
  assert.equal(h.dialogs.at(-1).mode,'error');assert.equal(h.dialogs.at(-1).progress.percent,50);
  assert.equal(h.requests.length,1);assert.equal(h.c.savingHoldings,false);
  assert.deepEqual(h.controls.map(el=>el.disabled),[false,true]);
});

test('cancelled memo and unfinished holdings never submit a snapshot',async()=>{
  const cancelled=snapshotView();cancelled.memo(null);await cancelled.elements['aa-snapshot'].onclick();
  assert.equal(cancelled.requests.length,0);assert.equal(cancelled.dialogs.length,0);assert.equal(cancelled.c.savingHoldings,false);
  const dirty=snapshotView();dirty.c.rows[0].state='dirty';await dirty.elements['aa-snapshot'].onclick();
  assert.equal(dirty.requests.length,0);assert.equal(dirty.c.savingHoldings,false);
});

test('progress dialog exposes real percentage and keeps focus until completed or failed',()=>{
  const names=['aa-upload-dialog','aa-upload-box','aa-upload-title','aa-upload-text','aa-upload-busy','aa-upload-ok','aa-upload-progress','aa-upload-meter','aa-upload-percent','aa-upload-detail'];
  const elements=Object.fromEntries(names.map(name=>[name,element()]));
  const original={...element(),isConnected:true};elements['aa-upload-dialog'].hidden=true;
  const c=vm.createContext({$:id=>elements[id],document:{activeElement:original},uploadReturnFocus:null});
  vm.runInContext(pageFunction('uploadDialog')+'\n'+pageFunction('closeUploadDialog'),c);
  const labels={busy:'보유 내역 저장 중',done:'저장 완료',error:'저장 실패'};
  c.uploadDialog('busy','저장 중',labels,{percent:25,detail:'1 / 4개 저장 완료'});
  assert.equal(elements['aa-upload-dialog'].hidden,false);assert.equal(elements['aa-upload-box'].focused,true);
  assert.equal(elements['aa-upload-progress'].hidden,false);assert.equal(elements['aa-upload-meter'].value,25);
  assert.equal(elements['aa-upload-percent'].textContent,'25%');
  assert.equal(elements['aa-upload-meter'].attributes['aria-valuetext'],'25% · 1 / 4개 저장 완료');
  assert.equal(elements['aa-upload-ok'].hidden,true);c.closeUploadDialog();assert.equal(elements['aa-upload-dialog'].hidden,false);
  c.uploadDialog('error','저장 실패',labels,{percent:25,detail:'1 / 4개 저장 완료'});
  assert.equal(elements['aa-upload-meter'].value,25);assert.equal(elements['aa-upload-busy'].hidden,true);
  assert.equal(elements['aa-upload-ok'].hidden,false);assert.equal(elements['aa-upload-ok'].focused,true);
  c.closeUploadDialog();assert.equal(elements['aa-upload-dialog'].hidden,true);assert.equal(original.focused,true);
  c.uploadDialog('busy','엑셀 불러오는 중');assert.equal(elements['aa-upload-progress'].hidden,true);
});

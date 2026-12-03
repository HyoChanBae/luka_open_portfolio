const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('luka/src/main/webapp/resources/js/page/all-accounts.js', 'utf8').replace(/\r\n/g,'\n');

function setup(accountValue = 'new:토스', response = {ok:true,instanceId:123,message:'계좌와 봇을 연결했습니다.'}) {
  const submit = {disabled:false}, requests = [], refreshes = [];
  const elements = {
    'aa-bot-form':{querySelector:()=>submit},
    'aa-bot-account':{value:accountValue,selectedIndex:0,options:[{dataset:{accountName:'토스'},textContent:'토스 · 새 가상계좌'}]},
    'aa-bot-pick':{value:'7'},'aa-bot-capital':{value:'10,000,000'},'aa-bot-msg':{textContent:''},
  };
  const ctx = vm.createContext({
    $:id=>elements[id],botConnectionsUrl:'/api/bot-connections',localStorage:{removeItem(){}},
    fetch:async(url,options)=>{requests.push({url,body:JSON.parse(options.body),disabled:submit.disabled});return {ok:response.ok,json:async()=>response};},
    jsonResponse:res=>res.json(),loadConnections:async()=>refreshes.push('connections'),loadBotAccounts:async()=>refreshes.push('accounts'),botTrades:{load:async()=>refreshes.push('trades')},
  });
  const begin = source.indexOf('    $("aa-bot-form").onsubmit=');
  vm.runInContext(source.slice(begin,source.indexOf('    localStorage.removeItem("aa-bot-links");\n    Promise.all',begin)),ctx);
  return {elements,submit,requests,refreshes,run:()=>elements['aa-bot-form'].onsubmit({preventDefault(){},currentTarget:elements['aa-bot-form']})};
}

test('a new bot connection works without an execution-mode control', async()=>{
  const view = setup(); await view.run();
  assert.deepEqual(view.requests[0].body,{accountId:null,accountName:'토스',botId:7,allocatedAmount:'10000000'});
  assert.equal(view.requests[0].disabled,true);
  assert.equal(view.submit.disabled,false);
  assert.equal(view.elements['aa-bot-msg'].textContent,'계좌와 봇을 연결했습니다.');
  assert.equal(view.elements['aa-bot-capital'].value,'');
  assert.deepEqual(view.refreshes,['connections','accounts','trades']);
});

test('selecting an existing account passes its ID to avoid creating another account', async()=>{
  const view = setup('id:43'); await view.run();
  assert.equal(view.requests[0].body.accountId,43);
  assert.equal('executionMode' in view.requests[0].body,false);
});

test('a failed connection preserves the entered amount and allows retry', async()=>{
  const view = setup('id:43',{ok:false,message:'이 계좌에는 선택한 봇이 이미 연결되어 있습니다.'}); await view.run();
  assert.equal(view.submit.disabled,false);
  assert.equal(view.elements['aa-bot-capital'].value,'10,000,000');
  assert.match(view.elements['aa-bot-msg'].textContent,/이미 연결/);
  assert.equal(view.refreshes.length,0);
});

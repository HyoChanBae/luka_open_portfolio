(function(){
  'use strict';
  var dialog=document.getElementById('aa-sale-dialog'),opener=document.getElementById('aa-open-sale');if(!dialog||!opener)return;
  var $=function(id){return document.getElementById(id);},api=dialog.dataset.apiUrl||'/api/stock-accounts/sales';
  var division=dialog.dataset.accountDiv||'REAL',integrated=!dialog.dataset.accountDiv,groups=[],busy=false,ready=false,dirty=false,gridSaving=false,generation=0,historyGeneration=0,lastBody='',requestId='';
  function esc(v){return String(v==null?'':v).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
  function number(v){if(v==null||String(v).trim()==='')return null;var n=Number(v);return Number.isFinite(n)?n:null;}
  function money(v,c){var n=number(v);return n==null?'—':new Intl.NumberFormat(c==='KRW'?'ko-KR':'en-US',{style:'currency',currency:c,maximumFractionDigits:c==='KRW'?0:2}).format(n);}
  function units(value){
    var match=String(value==null?'':value).trim().match(/^(\d+)(?:\.(\d*))?(?:[eE]([+-]?\d+))?$/);if(!match)return null;
    var fraction=match[2]||'',exponent=Number(match[3]||0),digits=match[1]+fraction,shift=8-fraction.length+exponent;
    if(!Number.isInteger(exponent)||Math.abs(exponent)>100)return null;
    if(shift<0){var cut=-shift;if(cut>digits.length||/[^0]/.test(digits.slice(-cut)))return null;digits=digits.slice(0,-cut)||'0';}
    else digits+='0'.repeat(shift);
    return BigInt(digits);
  }
  function unitText(value){var raw=value.toString().padStart(9,'0'),whole=raw.slice(0,-8),fraction=raw.slice(-8).replace(/0+$/,'');return whole+(fraction?'.'+fraction:'');}
  function quantity(v){var parsed=units(v);if(parsed==null)return '—';var text=unitText(parsed),parts=text.split('.');return parts[0].replace(/\B(?=(\d{3})+(?!\d))/g,',')+(parts[1]?'.'+parts[1]:'');}
  function koreaNow(){return new Date(Date.now()+9*3600000).toISOString().slice(0,19);}
  function uuid(){if(typeof crypto.randomUUID==='function')return crypto.randomUUID();var b=new Uint8Array(16);crypto.getRandomValues(b);b[6]=(b[6]&15)|64;b[8]=(b[8]&63)|128;var h=Array.from(b,function(x){return x.toString(16).padStart(2,'0');}).join('');return h.slice(0,8)+'-'+h.slice(8,12)+'-'+h.slice(12,16)+'-'+h.slice(16,20)+'-'+h.slice(20);}
  function selected(){return groups.find(function(g){return String(g.holdingId)===$('aa-sale-stock').value;});}
  // The server sorts by the full registration timestamp, including fractional seconds.
  function orderedLots(group){return (group&&group.lots||[]).slice();}
  function deductions(group,amount){
    var remaining=units(amount);if(remaining==null)remaining=0n;
    return orderedLots(group).map(function(lot){var before=units(lot.quantity),sold=before==null?0n:remaining<before?remaining:before;remaining-=sold;return {lot:lot,before:before,sold:sold,after:before==null?null:before-sold};});
  }
  function status(id,text,error){var el=$(id);el.textContent=text;el.hidden=!text;el.classList.toggle('is-error',!!error);}
  async function response(res){var data;try{data=await res.json();}catch(e){throw new Error('서버 응답을 확인하지 못했습니다. 입력 내용은 유지됩니다.');}if(!res.ok){var error=new Error(data.message||'매도 요청을 처리하지 못했습니다.');error.status=res.status;throw error;}return data;}
  function render(){
    var group=selected(),qty=units($('aa-sale-quantity').value),available=group?units(group.quantity):null,cc=group?group.currencyCode:'USD',invalid=qty!=null&&available!=null&&qty>available,unavailable=!!group&&(available==null||available<=0n);
    $('aa-sale-available').textContent=group?quantity(group.quantity)+'주':'—';
    dialog.querySelectorAll('.aa-sale-currency').forEach(function(el){el.textContent=cc;});
    $('aa-sale-fx').readOnly=cc==='KRW';if(cc==='KRW')$('aa-sale-fx').value='1';
    $('aa-sale-validation').textContent=unavailable?'매도 가능한 보유 수량을 정확히 확인하지 못했습니다. 보유 내역을 확인해 주세요.':invalid?'매도 수량은 보유 수량 '+quantity(group.quantity)+'주를 초과할 수 없습니다.':$('aa-sale-quantity').value&&qty==null?'수량은 소수 8자리 이내로 입력해 주세요.':'';
    $('aa-sale-context-note').textContent=dirty?'보유 내역 표의 변경사항을 먼저 저장한 뒤 매도해 주세요.':gridSaving&&!busy?'보유 내역 저장이 끝난 뒤 매도해 주세요.':'';
    $('aa-sale-context-note').hidden=!$('aa-sale-context-note').textContent;
    $('aa-sale-submit').disabled=busy||!ready||dirty||gridSaving||!group||unavailable||qty==null||qty<=0n||invalid;
    $('aa-sale-submit').textContent=busy?'매도 처리 중…':'매도 실행';
    $('aa-sale-all').disabled=busy||!group||unavailable||!ready;
    $('aa-sale-close').disabled=busy;$('aa-sale-division').disabled=busy;
    var price=number($('aa-sale-price').value),fx=number($('aa-sale-fx').value);
    $('aa-sale-estimate').textContent=group&&qty!=null&&qty>0n&&price!=null&&price>=0?'예상 매도금액 '+money(Number(unitText(qty))*price,cc)+(fx>0?' · '+money(Number(unitText(qty))*price*fx,'KRW'):''):'종목과 매도 수량, 매도가를 입력해 주세요.';
    $('aa-sale-preview').innerHTML=group?deductions(group,invalid?'0':$('aa-sale-quantity').value).map(function(item){var changed=item.sold>0n,deleted=changed&&item.after===0n;return '<tr><td>'+esc(item.lot.registeredDate||'등록일 미확인')+'</td><td>'+esc(item.lot.brokerName||'—')+'</td><td>'+quantity(item.lot.quantity)+'</td><td>'+(changed?'-'+quantity(unitText(item.sold)):'—')+'</td><td>'+quantity(item.after==null?null:unitText(item.after))+'</td><td class="'+(deleted?'is-deleted':changed?'is-changed':'')+'">'+(deleted?'행 삭제':changed?'잔량 유지':'변경 없음')+'</td></tr>';}).join(''):'<tr><td colspan="6" class="aa-sale-empty">종목을 선택해 주세요.</td></tr>';
  }
  async function loadOptions(){
    var current=++generation;ready=false;render();status('aa-sale-load-status','보유 수량을 확인하고 있습니다.',false);
    try{var data=await response(await fetch(api+'/options?div='+encodeURIComponent(division)));if(current!==generation)return false;if(!Array.isArray(data.groups))throw new Error('보유 내역 응답을 확인해 주세요.');
      groups=data.groups;var prior=$('aa-sale-stock').value;
      $('aa-sale-stock').innerHTML='<option value="">종목 선택</option>'+groups.map(function(g){return '<option value="'+esc(g.holdingId)+'">'+esc((g.stockName||g.shortCode)+' · '+g.currencyCode+' · '+quantity(g.quantity)+'주')+'</option>';}).join('');
      if(groups.some(function(g){return String(g.holdingId)===prior;}))$('aa-sale-stock').value=prior;else $('aa-sale-stock').value=groups.length===1?String(groups[0].holdingId):'';
      ready=true;status('aa-sale-load-status',groups.length?'':'매도할 보유 종목이 없습니다.',false);render();return true;
    }catch(e){if(current===generation){ready=false;status('aa-sale-load-status',e.message,true);render();}return false;}
  }
  async function loadHistory(){
    var current=++historyGeneration;status('aa-sale-history-status','매도 기록을 불러오는 중입니다.',false);
    try{var data=await response(await fetch(api+'?div='+encodeURIComponent(division)));if(current!==historyGeneration)return;if(!Array.isArray(data.sales))throw new Error('매도 기록 응답을 확인해 주세요.');
      $('aa-sale-history').innerHTML=data.sales.map(function(s){return '<tr><td>'+esc(String(s.executedAt||'').replace('T',' '))+'</td><td>'+esc(s.stockName||s.shortCode)+'</td><td>'+quantity(s.quantity)+'</td><td>'+money(s.price,s.currencyCode)+'</td><td>'+money(s.realizedUsd,'USD')+'</td><td>'+money(s.realizedKrw,'KRW')+'</td></tr>';}).join('')||'<tr><td colspan="6" class="aa-sale-empty">아직 매도 기록이 없습니다.</td></tr>';status('aa-sale-history-status','',false);
    }catch(e){if(current===historyGeneration)status('aa-sale-history-status',e.message,true);}
  }
  function buildRequest(){
    document.dispatchEvent(new CustomEvent('aa:sale-context-request'));
    if(dirty||gridSaving)throw new Error('보유 내역의 변경사항을 먼저 저장해 주세요.');
    var group=selected(),qty=units($('aa-sale-quantity').value),price=number($('aa-sale-price').value),fx=number($('aa-sale-fx').value);
    if(!ready||!group)throw new Error('매도할 종목을 선택해 주세요.');
    var available=units(group.quantity);if(available==null||available<=0n)throw new Error('매도 가능한 보유 수량을 정확히 확인하지 못했습니다. 보유 내역을 확인해 주세요.');
    if(qty==null||qty<=0n)throw new Error('매도 수량은 0보다 크게, 소수 8자리 이내로 입력해 주세요.');
    if(qty>available)throw new Error('매도 수량이 보유 수량을 초과합니다.');
    if(price==null||price<0||fx==null||fx<=0)throw new Error('매도가는 0 이상, 환율은 0보다 크게 입력해 주세요.');
    var time=$('aa-sale-executed').value;if(!time)throw new Error('매도일시를 입력해 주세요.');if(time.length===16)time+=':00';
    return {holdingId:Number(group.holdingId),accountDiv:division,quantity:$('aa-sale-quantity').value,price:$('aa-sale-price').value,exchangeRate:group.currencyCode==='KRW'?'1':$('aa-sale-fx').value,executedAt:time};
  }
  function setBusy(value){busy=value;$('aa-sale-form').querySelectorAll('input,select,button').forEach(function(el){el.disabled=value;});document.dispatchEvent(new CustomEvent('aa:sale-saving',{detail:{saving:value}}));render();}
  $('aa-sale-form').addEventListener('submit',async function(event){
    event.preventDefault();if(busy)return;var started=false;
    try{var body=buildRequest(),serialized=JSON.stringify(body);if(serialized!==lastBody){requestId=uuid();lastBody=serialized;}body.requestId=requestId;started=true;setBusy(true);status('aa-sale-status','최근 등록 내역부터 매도를 처리하고 있습니다.',false);
      var data=await response(await fetch(api,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}));if(!data.ok||!data.sale)throw new Error(data.message||'매도 처리 결과를 확인하지 못했습니다.');
      var sale=data.sale,notice=quantity(sale.quantity)+'주 매도를 기록했습니다. 남은 수량 '+quantity(sale.remainingQuantity)+'주 · 실현손익 '+(sale.currencyCode==='USD'?money(sale.realizedUsd,'USD')+' / ':'')+money(sale.realizedKrw,'KRW');
      lastBody='';requestId='';$('aa-sale-quantity').value='';$('aa-sale-price').value='';$('aa-sale-executed').value=koreaNow();
      var detail={sale:sale,refresh:null},refreshFailed=false;document.dispatchEvent(new CustomEvent('aa:sale-saved',{detail:detail}));
      try{if(detail.refresh)await detail.refresh;}catch(e){refreshFailed=true;}
      if(!await loadOptions())refreshFailed=true;
      if($('aa-sale-history-details').open)await loadHistory();
      status('aa-sale-status',notice+(refreshFailed?' · 매도는 저장됐지만 화면 갱신에 실패했습니다. 새로고침해서 확인해 주세요.':''),refreshFailed);
    }catch(e){if(started&&e.status>=400&&e.status<500){lastBody='';requestId='';await loadOptions();}status('aa-sale-status',e.message||'매도를 저장하지 못했습니다.',true);}
    finally{if(started)setBusy(false);else render();}
  });
  opener.addEventListener('click',async function(){if(busy)return;document.dispatchEvent(new CustomEvent('aa:sale-context-request'));status('aa-sale-status','',false);if(!$('aa-sale-executed').value)$('aa-sale-executed').value=koreaNow();if(!dialog.open)dialog.showModal();
    // Retain the original lot anchor after an ambiguous response: it may already be sold out.
    if(requestId&&lastBody&&ready){status('aa-sale-status','이전 매도의 처리 결과를 확인하지 못했습니다. 같은 내용으로 다시 실행하면 중복 기록 없이 처리 결과를 확인합니다.',false);render();}else await loadOptions();
    if($('aa-sale-history-details').open)loadHistory();if(dialog.open)$('aa-sale-stock').focus();});
  $('aa-sale-close').addEventListener('click',function(){if(!busy)dialog.close();});
  dialog.addEventListener('cancel',function(event){if(busy)event.preventDefault();});dialog.addEventListener('close',function(){opener.focus();});
  $('aa-sale-stock').addEventListener('change',function(){var group=selected();$('aa-sale-quantity').value='';$('aa-sale-price').value='';$('aa-sale-fx').value=group&&group.currencyCode==='KRW'?'1':'';status('aa-sale-status','',false);render();});
  $('aa-sale-all').addEventListener('click',function(){var group=selected(),available=group?units(group.quantity):null;if(available!=null&&available>0n&&!busy){$('aa-sale-quantity').value=unitText(available);render();}});
  $('aa-sale-form').addEventListener('input',render);
  $('aa-sale-division-label').hidden=!integrated;$('aa-sale-division').value=division;
  $('aa-sale-division').addEventListener('change',function(){if(busy)return;division=this.value;groups=[];$('aa-sale-stock').value='';$('aa-sale-quantity').value='';$('aa-sale-price').value='';$('aa-sale-fx').value='';status('aa-sale-status','',false);loadOptions();if($('aa-sale-history-details').open)loadHistory();});
  $('aa-sale-history-details').addEventListener('toggle',function(){if(this.open)loadHistory();});
  document.addEventListener('aa:sale-context',function(event){dirty=!!event.detail.dirty;gridSaving=!!event.detail.saving;render();});
  render();
})();

(function () {
  "use strict";
  var app=document.getElementById("aa-app"); if(!app)return;
  var $=function(id){return document.getElementById(id);};
  var api=app.dataset.apiUrl||"/api/stock-accounts/holdings";
  var pageDiv=String(app.dataset.accountDiv||"").toUpperCase();
  if(pageDiv!=="REAL"&&pageDiv!=="SCENARIO")pageDiv="";
  var botConnectionsUrl=app.dataset.botConnectionsUrl||"/api/bot-connections";
  var botAccountsUrl=app.dataset.botAccountsUrl||botConnectionsUrl+"/accounts";
  var paperAccounts=[],serverConnections=[];

  function initBotTrades(){
    var body=$("aa-bot-trade-body"), visible=$("aa-bot-trade-visible");
    var tradesUrl=app.dataset.botTradesUrl||"/api/bot-connections/trades";
    var connectionsUrl=botConnectionsUrl;
    function number(value){var parsed=Number(value);return Number.isFinite(parsed)?parsed:null;}
    function won(value){return value==null?"—":new Intl.NumberFormat("ko-KR",{maximumFractionDigits:0}).format(value)+"원";}
    function qty(value){return value==null?"—":new Intl.NumberFormat("ko-KR",{maximumFractionDigits:4}).format(value);}
    function safe(value){return String(value==null?"":value).replace(/[&<>\"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'\"':"&quot;"}[c];});}
    function setText(id,text){var el=$(id);if(el)el.textContent=text;}
    function renderSummary(items){
      var total=0,cost=0,domestic=0,overseas=0,domesticSymbols={},overseasSymbols={},symbols={};
      items.forEach(function(item){
        var q=number(item.quantity), buy=number(item.buyPrice), current=number(item.currentPrice);
        if(q==null||buy==null)return;
        var bought=q*buy, value=q*(current==null?buy:current), foreign=/[A-Za-z]/.test(item.symbol||"");
        cost+=bought; total+=value; symbols[item.symbol]=true;
        if(foreign){overseas+=value;overseasSymbols[item.symbol]=true;}else{domestic+=value;domesticSymbols[item.symbol]=true;}
      });
      var profit=total-cost,rate=cost?profit/cost*100:0;
      setText("aa-total-value",won(total)); setText("aa-total-count","보유 종목 "+Object.keys(symbols).length+"개");
      setText("aa-domestic-value",won(domestic)); setText("aa-domestic-count",Object.keys(domesticSymbols).length+"개 종목");
      setText("aa-overseas-value",won(overseas)); setText("aa-overseas-count",Object.keys(overseasSymbols).length+"개 종목");
      setText("aa-profit",(profit>0?"+":"")+won(profit)); setText("aa-profit-rate","수익률 "+rate.toFixed(2)+"%");
      var profitEl=$("aa-profit");if(profitEl)profitEl.className=profit>0?"positive":profit<0?"negative":"";
    }
    function render(items,connections,updatedAt){
      connections=Array.isArray(connections)?connections:[];
      var allocated=connections.reduce(function(total,item){return total+(number(item.allocatedAmount)||0);},0);
      var spent=items.reduce(function(total,item){return total+(number(item.buyPrice)||0);},0);
      setText("aa-bot-allocated",won(allocated));
      setText("aa-bot-remaining",won(allocated-spent));
      setText("aa-bot-quote-at",updatedAt?"현재가 업데이트 시각 "+updatedAt:"");
      var connectionCount=connections.length;
      visible.textContent=items.length+"개 구매";
      renderSummary(items);
      if(!items.length){
        var text=connectionCount
          ? "연결된 봇이 아직 구매하지 않았습니다. 연결 이후 구매가 발생하면 여기에 표시됩니다."
          : "연결된 봇이 없습니다. 위에서 가상계좌와 봇을 연결해 주세요.";
        body.innerHTML='<tr><td colspan="13" class="aa-empty">'+safe(text)+'</td></tr>';
        return;
      }
      body.innerHTML=items.map(function(item,index){
        var q=number(item.quantity),buy=number(item.buyPrice),current=number(item.currentPrice);
        var buyAmount=q==null||buy==null?null:q*buy;
        var value=q==null||current==null?null:q*current;
        var profit=value==null||buyAmount==null?null:value-buyAmount;
        var profitClass=profit>0?"positive":profit<0?"negative":"";
        return '<tr><td>'+(index+1)+'</td><td>'+safe(item.accountName)+'</td><td><b>'+safe(item.botName)+'</b><small>instance_id '+safe(item.instanceId)+'</small></td><td>'+safe(item.symbol||"—")+'</td><td>'+safe(item.symbolName||"—")+'</td><td class="calc">'+qty(q)+'</td><td class="calc">'+won(buy)+'</td><td class="calc">'+won(current)+'</td><td class="calc">'+won(buyAmount)+'</td><td class="calc">'+won(value)+'</td><td class="calc '+profitClass+'">'+(profit>0?"+":"")+won(profit)+'</td><td>'+safe(item.boughtAt||"—")+'</td><td class="aa-trade-reason">'+safe(item.selectReason||"—")+'</td></tr>';
      }).join("");
    }
    async function loadTrades(){
      try{
        var responses=await Promise.all([fetch(tradesUrl),fetch(connectionsUrl)]);
        var trades=await responses[0].json(),connections=await responses[1].json();
        if(!responses[0].ok)throw new Error(trades.message||"봇 구매 내역을 불러오지 못했습니다.");
        if(!responses[1].ok)throw new Error(connections.message||"봇 연결 정보를 불러오지 못했습니다.");
        var items=Array.isArray(trades)?trades:((trades&&trades.trades)||[]);
        render(items,connections,Array.isArray(trades)?"":(trades&&trades.currentPriceUpdatedAt)||"");
      }catch(error){
        body.innerHTML='<tr><td colspan="13" class="aa-empty">'+safe(error.message)+'</td></tr>';
      }
    }
    window.setInterval(function(){if(app.classList.contains("bot-mode"))loadTrades();},30000);
    return {load:loadTrades};
  }
  var integrated=!pageDiv;
  var fields=["region","term","broker","name","currency","qty","exchangeRate","avg","memo"];
  if(integrated)fields.splice(3,0,"ledger");
  var rows=[], regionFilter="all", saveTimers=new Map(), savingHoldings=false, saleBusy=false, holdingDeletes=0;
  var stockSummaryFilter="all",stockSummaryCurrency="USD",stockSummaryEntries=[],purchaseHistoryLots=null;
  var gridDisplayCurrency="KRW";
  var exchangeQuote=null,exchangePromise=null,exchangeError="",exchangeAttemptAt=0,exchangeReceivedAt=0;
  var deletingAccounts=new Set();
  var registeredAccounts=[],registeredAccountsError="",registeredAccountsRequest=0,registeredAccountsLoaded=false;
  var legacyPrincipal=null,selectedPrincipalKey="",principalInputDirty=false;
  var accountsApi=api.replace(/\/holdings\/?$/,"/accounts");

  function rowBrokerNames(r){return Array.from(new Set(registeredAccounts.filter(function(a){return !a.accountDiv||a.accountDiv===(pageDiv||ledgerCode(r.ledger));}).map(function(a){return String(a.brokerName||'').trim();}).filter(Boolean)));}
  function rowDefaultBroker(ledger){var names=rowBrokerNames({ledger:ledger}),preset=$('aa-upload-broker');return names.length===1?names[0]:preset&&names.indexOf(preset.value.trim())>=0?preset.value.trim():'';}
  function brokerCell(r,i){
    var names=rowBrokerNames(r);
    if(!r.broker&&!r.holdingId&&names.length===1)r.broker=names[0];
    if(names.length<2)return '<span class="aa-broker-value"'+(!names.length?' title="위에서 증권사를 먼저 등록해 주세요."':'')+'>'+esc(r.broker||'증권사 등록 필요')+'</span>';
    var missing=r.broker&&names.indexOf(r.broker)<0;
    return '<select data-index="'+i+'" data-field="broker" aria-label="증권사 선택">'+(!r.broker?'<option value="">증권사 선택</option>':'')+(missing?'<option value="'+esc(r.broker)+'" selected disabled>'+esc(r.broker)+' (미등록)</option>':'')+names.map(function(name){return '<option value="'+esc(name)+'"'+(name===r.broker?' selected':'')+'>'+esc(name)+'</option>';}).join('')+'</select>';
  }
  function refreshBrokerCells(){
    if(typeof document==='undefined')return;
    document.querySelectorAll('[data-broker-cell]').forEach(function(cell){var i=Number(cell.getAttribute('data-broker-cell'));if(rows[i]){var before=rows[i].broker;cell.innerHTML=brokerCell(rows[i],i);if(before!==rows[i].broker&&complete(rows[i]))saveRow(i,false);}});
  }
  function blank(){var ledger=pageDiv==="SCENARIO"?"가상":"실제";return {holdingId:null,region:"국내",term:"장기",broker:rowDefaultBroker(ledger),account:"",ledger:ledger,ticker:"",name:"",currency:"KRW",qty:"",avg:"",price:"",exchangeRate:"1",memo:"",state:"new"};}
  function n(v){return Number(String(v==null?"":v).replace(/,/g,""))||0;}
  function money(v,c){return c==="USD"?new Intl.NumberFormat("en-US",{style:"currency",currency:"USD",minimumFractionDigits:0,maximumFractionDigits:2}).format(v):new Intl.NumberFormat("ko-KR",{maximumFractionDigits:0}).format(v)+"원";}
  function won(r,v){return r.currency==="KRW"?v:v*n(r.exchangeRate);}
  function holdingValuation(r){
    function amount(value){var text=String(value==null?'':value).replace(/,/g,'').trim(),number=Number(text);return text!==''&&Number.isFinite(number)&&number>=0?number:null;}
    var qty=amount(r.qty),buy=amount(r.avg),price=amount(r.price);
    var live=price!=null&&price>0&&(!r.quoteState||(r.quoteState==='ready'&&(!r.quoteKey||r.quoteKey===[r.region,r.ticker,r.name,r.currency].join('|'))));
    var basis=live?price:buy,rate=r.currency==='KRW'?1:amount(r.exchangeRate);
    if(rate==null||rate<=0)rate=null;
    var value=qty!=null&&basis!=null?qty*basis:null,cost=qty!=null&&buy!=null?qty*buy:null,profit=value!=null&&cost!=null?value-cost:null;
    return {value:value,cost:cost,profit:profit,valueKrw:value!=null&&rate!=null?value*rate:null,costKrw:cost!=null&&rate!=null?cost*rate:null,profitKrw:profit!=null&&rate!=null?profit*rate:null,costFallback:!live&&qty!=null&&buy!=null};
  }
  function convertedMoneyDisplay(stock,currency){
    if(stock.region!=='해외'||!['KRW','USD'].includes(stock.currency)||stock.currency===currency)return stock;
    var rate=exchangeQuote&&Number(exchangeQuote.price),display=Object.assign({},stock,{currency:currency});
    ['average','price','value','profit','cost'].forEach(function(key){
      var value=stock[key];
      display[key]=value!=null&&Number.isFinite(value)&&Number.isFinite(rate)&&rate>0?(currency==='USD'?value/rate:value*rate):null;
    });
    return display;
  }
  function groupedStockHoldings(items){
    function text(value){return String(value||"").normalize("NFKC").trim().toUpperCase();}
    var names=new Map(),stocks=new Map();
    var identities=items.map(function(r){
      var region=r.region==='해외'?'해외':'국내',code=text(r.ticker),name=text(r.name).replace(/\s+/g,"");
      if(region==='국내'){
        var domestic=code.match(/^(?:(?:KRX|KOSPI|KOSDAQ):)?A?(\d{6})(?:\.K[QS])?$/);
        if(domestic)code=domestic[1];
      }else code=code.replace(/^(?:NASDAQ|NYSE|AMEX|BATS|NYSEARCA|ARCA|CBOE):/,"");
      var nameKey=JSON.stringify([region,name]);
      if(name&&code){if(!names.has(nameKey))names.set(nameKey,new Set());names.get(nameKey).add(code);}
      return {region:region,code:code,name:name,nameKey:nameKey,row:r};
    });
    identities.forEach(function(stock){
      if(!stock.code&&!stock.name)return;
      var codes=names.get(stock.nameKey),code=stock.code;
      // Join a name-only lot to its known code only when the name is unambiguous.
      if(!code&&codes&&codes.size===1)code=codes.values().next().value;
      var key=JSON.stringify([stock.region,code?'code':'name',code||stock.name]);
      if(!stocks.has(key))stocks.set(key,{region:stock.region,rows:[]});
      stocks.get(key).rows.push(stock.row);
    });
    return Array.from(stocks.values());
  }
  function distinctStockCounts(items){
    var stocks=groupedStockHoldings(items);
    var domestic=0,overseas=0;
    stocks.forEach(function(stock){if(stock.region==='해외')overseas++;else domestic++;});
    return {total:stocks.length,domestic:domestic,overseas:overseas};
  }
  function stockSummaryRows(items){
    var result=[];
    groupedStockHoldings(items).forEach(function(stock){
      // Different currencies must never be added together as one monetary amount.
      var currencies=new Map();
      stock.rows.forEach(function(r){
        var currency=String(r.currency||(stock.region==='해외'?'USD':'KRW')).trim().toUpperCase();
        if(!currencies.has(currency))currencies.set(currency,[]);
        currencies.get(currency).push(r);
      });
      currencies.forEach(function(lots,currency){
        var summary={name:String(lots.find(function(r){return String(r.name||'').trim();})?.name||lots[0].ticker).trim(),region:stock.region,currency:currency,lots:lots,quantity:0,cost:0,value:0,profit:0,average:null,price:null,quoteAt:null,fallbackCount:0};
        var latest=-Infinity;
        lots.forEach(function(r){
          var rawQty=String(r.qty==null?'':r.qty).replace(/,/g,'').trim(),qty=rawQty===''?null:Number(rawQty),v=holdingValuation(r);
          summary.quantity=summary.quantity==null||qty==null||!Number.isFinite(qty)||qty<0?null:summary.quantity+qty;
          ['cost','value','profit'].forEach(function(key){summary[key]=summary[key]==null||v[key]==null?null:summary[key]+v[key];});
          if(v.costFallback)summary.fallbackCount++;
          var price=n(r.price),hasPrice=price>0&&Number.isFinite(price)&&(!r.quoteState||(r.quoteState==='ready'&&(!r.quoteKey||r.quoteKey===[r.region,r.ticker,r.name,r.currency].join('|'))));
          var time=Date.parse(r.quoteAt),timestamp=Number.isFinite(time)?time:-Infinity;
          if(hasPrice&&(summary.price==null||timestamp>latest)){summary.price=price;summary.quoteAt=Number.isFinite(time)?r.quoteAt:null;latest=timestamp;}
        });
        summary.average=summary.quantity>0&&summary.cost!=null?summary.cost/summary.quantity:null;
        result.push(summary);
      });
    });
    return result;
  }
  function portfolioTotals(items){
    var total=0,cost=0,domestic=0,overseas=0,unknown=0,domesticUnknown=false,overseasUnknown=false,fallbackCount=0,domesticFallbackCount=0,overseasFallbackCount=0;
    var domesticCost=0,overseasCost=0,costUnknown=0,domesticCostUnknown=false,overseasCostUnknown=false;
    items.forEach(function(r){var v=holdingValuation(r),foreign=r.region==='해외';
      if(v.costKrw==null){costUnknown++;if(foreign)overseasCostUnknown=true;else domesticCostUnknown=true;}
      else if(foreign)overseasCost+=v.costKrw;else domesticCost+=v.costKrw;
      if(v.costFallback){fallbackCount++;if(foreign)overseasFallbackCount++;else domesticFallbackCount++;}
      if(v.valueKrw==null||v.costKrw==null){unknown++;if(foreign)overseasUnknown=true;else domesticUnknown=true;return;}
      total+=v.valueKrw;cost+=v.costKrw;if(foreign)overseas+=v.valueKrw;else domestic+=v.valueKrw;
    });
    var profit=total-cost,counts=distinctStockCounts(items);
    return {total:unknown?null:total,domestic:domesticUnknown?null:domestic,overseas:overseasUnknown?null:overseas,profit:unknown?null:profit,rate:unknown?null:(cost?profit/cost*100:0),count:counts.total,domesticCount:counts.domestic,overseasCount:counts.overseas,unknownCount:unknown,costFallbackCount:fallbackCount,domesticFallbackCount:domesticFallbackCount,overseasFallbackCount:overseasFallbackCount,cost:costUnknown?null:domesticCost+overseasCost,domesticCost:domesticCostUnknown?null:domesticCost,overseasCost:overseasCostUnknown?null:overseasCost,costUnknownCount:costUnknown};
  }
  function esc(v){return String(v==null?"":v).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];});}
  function opts(values,selected){return values.map(function(v){return '<option'+(v===selected?' selected':'')+'>'+v+'</option>';}).join("");}
  function purchasePriceText(value){
    var raw=String(value==null?'':value).replace(/,/g,'');
    if(!/^-?\d*(\.\d*)?$/.test(raw))return raw;
    var parts=raw.split('.');
    parts[0]=parts[0].replace(/\B(?=(\d{3})+(?!\d))/g,',');
    return parts.join('.');
  }
  function formatPurchasePriceInput(el){
    var old=el.value,start=el.selectionStart,end=el.selectionEnd;
    var formatted=purchasePriceText(old);
    function position(index){
      var count=old.slice(0,index).replace(/,/g,'').length,seen=0,p=0;
      while(p<formatted.length&&seen<count){if(formatted.charAt(p)!==',')seen++;p++;}
      return p;
    }
    if(old!==formatted){el.value=formatted;if(start!=null&&end!=null)el.setSelectionRange(position(start),position(end));}
    return formatted.replace(/,/g,'');
  }
  function purchasePriceUnit(r){return {KRW:'원',USD:'$',JPY:'엔',CNY:'위안',EUR:'유로'}[r.currency]||(r.region==='해외'?'$':'원');}
  function input(r,f,i,extra){
    var fx=f==='exchangeRate'&&r.region==='해외'&&r.currency==='USD';
    var unit=f==='avg'?purchasePriceUnit(r):'',html='<input data-index="'+i+'" data-field="'+f+'" value="'+esc(f==='avg'?purchasePriceText(r[f]):r[f])+'" '+(unit?'aria-label="평균단가 ('+esc(unit)+')" ':'')+(fx?'aria-label="환율 ($1당 원)" style="width:calc('+Math.max(1,Math.min(18,String(r[f]||'').length))+'ch + 16px)" ':'')+(extra||"")+'>';
    if(fx)return '<span class="aa-exchange-value">'+html+'</span>';
    if(f==='avg'&&unit==='$')return '<span class="aa-purchase-price is-usd"><span class="aa-purchase-unit" aria-hidden="true">$</span>'+html+'</span>';
    return f==='avg'?'<span class="aa-purchase-price">'+html+'<span class="aa-purchase-unit" aria-hidden="true">'+esc(unit)+'</span></span>':html;
  }
  function complete(r){return r.broker.trim()&&(r.ticker.trim()||r.name.trim())&&String(r.qty).trim()&&String(r.avg).trim()&&(r.currency==="KRW"||n(r.exchangeRate)>0);}
  function ledgerCode(v){var s=String(v==null?"":v).trim(),u=s.toUpperCase();if(s==="가상"||s==="시나리오"||u==="SCENARIO"||u==="SENARIO")return "SCENARIO";return "REAL";}
  function ledgerLabel(v){return ledgerCode(v)==="SCENARIO"?"가상":"실제";}
  function payload(r){return {holdingId:r.holdingId,brokerName:r.broker,accountType:"GENERAL",accountDiv:ledgerCode(r.ledger),marketScope:r.region==="해외"?"OVERSEAS":"DOMESTIC",investmentTerm:{"장기":"LONG","중기":"MEDIUM","단기":"SHORT"}[r.term],shortCode:r.ticker,stockName:r.name,currencyCode:r.currency,quantity:String(r.qty).replace(/,/g,"").trim(),expectedQuantity:r.savedQty==null?null:String(r.savedQty).replace(/,/g,""),avgBuyPrice:n(r.avg),currentPrice:String(r.price).trim()===""?null:n(r.price),exchangeRate:n(r.exchangeRate)||1,memo:r.memo};}
  function fromServer(x){var quantity=x.quantityExact==null?x.quantity:x.quantityExact;return {holdingId:x.holdingId,region:x.marketScope==="OVERSEAS"?"해외":"국내",term:{LONG:"장기",MEDIUM:"중기",SHORT:"단기"}[x.investmentTerm]||"장기",broker:x.brokerName||"",account:x.accountName||"",ledger:ledgerLabel(x.accountDiv),ticker:x.shortCode||"",name:x.stockName||"",currency:x.currencyCode||"KRW",qty:quantity==null?"":String(quantity),savedQty:quantity==null?null:String(quantity),avg:x.avgBuyPrice==null?"":String(x.avgBuyPrice),price:x.currentPrice==null?"":String(x.currentPrice),exchangeRate:x.exchangeRate==null?(x.currencyCode==="KRW"?"1":""):String(x.exchangeRate),memo:x.memo||"",registeredDate:x.registeredDate||"",state:"saved"};}
  function holdingsUrl(){return pageDiv?api+"?div="+encodeURIComponent(pageDiv):api;}
  function notice(text,error){$("aa-notice").textContent=text; $("aa-notice").style.color=error?"#dc2626":"";if(typeof document!=="undefined"&&document.dispatchEvent)publishSaleContext();}
  function registeredTimeText(value){var text=String(value||"").trim();return /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(text)?text:"—";}
  function renderRegisteredAccounts(){
    var body=$("aa-registered-body");if(!body)return;
    var totals=registeredPrincipalTotals(registeredAccounts),note=$("aa-registered-note");
    principal=totals.count&&!totals.missing?String(totals.total):"";
    renderPrincipal();
    if($("aa-current-principal"))renderComparePrincipals();
    $("aa-registered-count").textContent=registeredAccounts.length+"개 증권사";
    var message=registeredAccountsError;
    if(!message&&totals.missing){
      message=totals.missing+"개 증권사의 계획금액이 미등록입니다. 증권사명을 눌러 계획금액을 입력한 뒤 저장해 주세요.";
      if(legacyPrincipal!=null)message+=" 이전 전체 계획금액 "+planMoney(legacyPrincipal)+"은 참고용으로 보존되며, 여러 증권사에 자동으로 나누지 않습니다.";
    }
    note.textContent=message;note.hidden=!message;
    note.className="aa-registered-note"+(registeredAccountsError?" is-error":"");
    note.setAttribute("role",registeredAccountsError?"alert":"status");
    if(!registeredAccounts.length){
      body.innerHTML='<tr><td colspan="4" class="aa-registered-empty">'+esc(registeredAccountsError||"등록된 증권사가 없습니다. 위에서 증권사명을 입력하고 저장해 주세요.")+'</td></tr>';
      return;
    }
    body.innerHTML=registeredAccounts.map(function(account){
      var amount=account.principalKrw,principalText=amount==null?"미등록":planMoney(n(amount)),busy=deletingAccounts.has(String(account.accountId)),disabled=busy?' disabled':'';
      return '<tr><td><button type="button" class="aa-registered-pick" data-account-id="'+esc(account.accountId)+'" title="입력란에 불러오기"'+disabled+'>'+esc(account.brokerName)+'</button></td><td>'+principalText+'</td><td>'+esc(registeredTimeText(account.registeredAt))+'</td><td><button type="button" class="aa-registered-delete" data-delete-account="'+esc(account.accountId)+'" aria-label="'+esc(account.brokerName+' 삭제')+'"'+disabled+'>'+(busy?'삭제 중':'삭제')+'</button></td></tr>';
    }).join("");
  }
  async function loadRegisteredAccounts(){
    var request=++registeredAccountsRequest;
    try{
      var res=await fetch(pageDiv?accountsApi+"?div="+encodeURIComponent(pageDiv):accountsApi),data=await jsonResponse(res);
      if(!res.ok||!Array.isArray(data))throw new Error(data.message||"등록된 증권사를 불러오지 못했습니다.");
      if(request!==registeredAccountsRequest)return;
      registeredAccounts=data;registeredAccountsError="";
      if(!registeredAccountsLoaded&&!$("aa-upload-broker").value.trim()&&data.length===1)$("aa-upload-broker").value=data[0].brokerName;
      registeredAccountsLoaded=true;syncAccountSave();renderRegisteredAccounts();fillBotAccounts();refreshBrokerCells();
    }catch(e){if(request===registeredAccountsRequest){registeredAccountsError=e.message;renderRegisteredAccounts();}}
  }
  function registeredPrincipalTotals(accounts){
    return accounts.reduce(function(total,account){total.count++;if(account.principalKrw==null)total.missing++;else total.total+=n(account.principalKrw);return total;},{total:0,missing:0,count:0});
  }
  function selectedRegisteredAccount(){
    var broker=$("aa-upload-broker").value.trim();
    return registeredAccounts.find(function(item){return item.brokerName===broker&&(!pageDiv||item.accountDiv===pageDiv);});
  }
  function syncSelectedPrincipal(force){
    var field=$("aa-principal"),key=JSON.stringify([$("aa-upload-broker").value.trim(),pageDiv]);
    if(force||key!==selectedPrincipalKey||!principalInputDirty){
      var account=selectedRegisteredAccount();
      field.value=account&&account.principalKrw!=null?purchasePriceText(account.principalKrw):"";
      selectedPrincipalKey=key;principalInputDirty=false;
    }
  }
  async function saveRegisteredAccount(updatePrincipal){
    var broker=$("aa-upload-broker").value.trim();
    if(!broker)throw new Error("증권사명을 입력해 주세요.");
    if(!pageDiv)throw new Error("계좌 구분이 없습니다.");
    var raw=$("aa-principal").value.replace(/,/g,"").trim(),amount=raw?Number(raw):null;
    if(updatePrincipal&&raw&&(!Number.isFinite(amount)||amount<0))throw new Error("계획금액은 0 이상으로 입력해 주세요.");
    ++registeredAccountsRequest;
    var res=await fetch(accountsApi,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({brokerName:broker,accountDiv:pageDiv,updatePrincipal:updatePrincipal,principalKrw:updatePrincipal&&raw?raw:null})}),data=await jsonResponse(res);
    if(!res.ok||!data.ok)throw new Error(data.message||"증권사를 저장하지 못했습니다.");
    var saved=registeredAccounts.find(function(item){return item.brokerName===broker&&item.accountDiv===pageDiv;});
    var newlyRegistered=!saved;
    if(!saved){saved={accountId:data.accountId,brokerName:broker,accountDiv:pageDiv,principalKrw:null};registeredAccounts.push(saved);}
    if(updatePrincipal)saved.principalKrw=amount;
    registeredAccounts.sort(function(a,b){return String(a.brokerName).localeCompare(String(b.brokerName),"ko");});
    writePreset({broker:broker});
    if(updatePrincipal&&$("aa-upload-broker").value.trim()===broker&&$("aa-principal").value.replace(/,/g,"").trim()===raw){principalInputDirty=false;syncSelectedPrincipal(true);}
    registeredAccountsError="";renderRegisteredAccounts();fillBotAccounts();refreshBrokerCells();
    await loadRegisteredAccounts();
    if(newlyRegistered)await loadRegisteredAccountHoldings(broker,pageDiv);
    return amount;
  }
  async function loadRegisteredAccountHoldings(broker,div){
    try{
      var res=await fetch(holdingsUrl()),data=await jsonResponse(res);
      if(!res.ok||!Array.isArray(data))throw new Error("증권사의 보유 내역을 불러오지 못했습니다. 새로고침해 주세요.");
      if(!registeredAccounts.some(function(item){return item.brokerName===broker&&item.accountDiv===div;}))return;
      var known=new Set(rows.filter(function(row){return row.holdingId!=null;}).map(function(row){return String(row.holdingId);}));
      data.map(fromServer).forEach(function(row){
        if(row.broker===broker&&ledgerCode(row.ledger)===div&&!known.has(String(row.holdingId))){rows.push(row);known.add(String(row.holdingId));}
      });
      render();
    }catch(e){throw new Error("증권사는 저장했지만 "+e.message);}
  }
  function belongsToRegisteredAccount(row,account){
    return String(row.broker||"").trim()===String(account.brokerName||"").trim()&&ledgerCode(row.ledger)===account.accountDiv;
  }
  async function deleteRegisteredAccount(accountId){
    if(savingHoldings||saleBusy){notice("보유 내역 처리가 끝난 뒤 증권사를 삭제해 주세요.",true);return false;}
    var key=String(accountId),account=registeredAccounts.find(function(item){return String(item.accountId)===key;});
    if(!account||deletingAccounts.has(key))return false;
    if(!confirm(account.brokerName+" 증권사를 삭제할까요?\n해당 증권사의 보유 내역이 목록과 합계에서 제외되며, 계획금액과 보유 내역은 보관됩니다.\n같은 증권사명을 다시 등록하면 복원할 수 있습니다."))return false;
    registeredAccountsError="";deletingAccounts.add(key);renderRegisteredAccounts();
    try{
      var res=await fetch(accountsApi+"/"+encodeURIComponent(key)+"?div="+encodeURIComponent(account.accountDiv),{method:"DELETE"}),data=await jsonResponse(res);
      if(!res.ok||!data.ok)throw new Error(data.message||"증권사를 삭제하지 못했습니다.");
      registeredAccountsRequest++;
      registeredAccounts=registeredAccounts.filter(function(item){return String(item.accountId)!==key;});
      rows=rows.filter(function(row){
        if(!belongsToRegisteredAccount(row,account))return true;
        if(saveTimers.has(row)){clearTimeout(saveTimers.get(row));saveTimers.delete(row);}
        return false;
      });
      if($("aa-upload-broker").value.trim()===account.brokerName){
        $("aa-upload-broker").value="";$("aa-principal").value="";
        selectedPrincipalKey="";principalInputDirty=false;
      }
      try{var preset=readPreset();if(preset.broker===account.brokerName)sessionStorage.removeItem(presetKey);}catch(e){}
      registeredAccountsError="";renderRegisteredAccounts();syncAccountSave();render();
      notice("증권사를 목록에서 삭제했습니다. 계획금액과 보유 내역은 보관됩니다.");
      await loadRegisteredAccounts();
      return true;
    }catch(e){
      registeredAccountsError=account.brokerName+" 삭제 실패: "+(e.message||"다시 시도해 주세요.");
      throw e;
    }finally{deletingAccounts.delete(key);renderRegisteredAccounts();}
  }
  async function jsonResponse(res){
    var text=await res.text();
    try{return text?JSON.parse(text):{};}
    catch(e){throw new Error("저장 API가 올바른 응답을 보내지 않았습니다 (HTTP "+res.status+"). 애플리케이션 서버를 재시작해 주세요.");}
  }

  async function load(options){
    var silent=options&&options.silent;
    if(!silent)notice("Snowflake에서 계좌 내역을 불러오는 중입니다.");
    try{var res=await fetch(holdingsUrl()); if(!res.ok)throw new Error("계좌 내역 조회 실패"); rows=(await res.json()).map(fromServer); if(!silent)notice("Snowflake와 연결되었습니다. 수정 후 저장 버튼을 눌러 주세요."); render();}
    catch(e){if(!options||!options.preserveOnError)rows=[];notice(e.message+" · 서버 연결과 Snowflake 설정을 확인해 주세요.",true);render();if(options&&options.throwOnError)throw e;}
    await Promise.all([loadPrincipal(),loadRegisteredAccounts()]);
  }
  async function saveRow(index,immediate){
    var r=rows[index];if(!r)return false;
    if(!immediate){r.state="dirty";r.error="";renderStatus(index);notice("미저장 변경사항이 있습니다. 저장 버튼을 눌러 주세요.");return true;}
    if(saveTimers.has(r))return saveTimers.get(r);
    if(!complete(r)){r.state="required";renderStatus(index);return false;}
    var operation=Promise.resolve().then(async function(){
      r.state="saving";renderStatus(index);
      try{var res=await fetch(api,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload(r))});var data=await jsonResponse(res);if(!res.ok||!data.ok)throw new Error(data.message||"저장 실패");var currentIndex=rows.indexOf(r);if(currentIndex<0)return true;r.holdingId=data.holdingId;r.registeredDate=data.registeredDate||r.registeredDate||"";if(data.stockName)r.name=data.stockName;r.state="saved";r.savedQty=String(r.qty);r.error="";renderStatus(currentIndex);return true;}
      catch(e){var currentIndex=rows.indexOf(r);if(currentIndex>=0){r.state="error";r.error=e.message;notice(e.message,true);renderStatus(currentIndex);}return false;}
      finally{saveTimers.delete(r);}
    });saveTimers.set(r,operation);return operation;
  }
  function lockHoldingControls(){
    var controls=Array.from(document.querySelectorAll('.aa-sheet input,.aa-sheet select,.aa-sheet button,#aa-snapshot,#aa-account-save,#aa-upload-broker,#aa-principal,#aa-file,[data-delete-account]'));
    var states=controls.map(function(el){return {element:el,disabled:el.disabled};});
    controls.forEach(function(el){el.disabled=true;});
    return function(){states.forEach(function(saved){saved.element.disabled=saved.disabled;});};
  }
  async function saveHoldings(){
    if(savingHoldings||saleBusy)return;
    var pending=rows.filter(function(r){return r.state!=="saved";});
    if(!pending.length){notice("저장할 변경사항이 없습니다.");return;}
    if(pending.some(function(r){return !complete(r);})){pending.forEach(function(r){if(!complete(r)){r.state="required";renderStatus(rows.indexOf(r));}});notice("증권사, 종목명, 수량, 평균단가, 환율을 입력해 주세요. 환율 조회 중이면 잠시 후 저장해 주세요.",true);return;}
    function same(a,b){var codeA=String(a.ticker||'').trim().toUpperCase(),codeB=String(b.ticker||'').trim().toUpperCase(),nameA=String(a.name||'').replace(/\s+/g,'').toUpperCase(),nameB=String(b.name||'').replace(/\s+/g,'').toUpperCase();return a.broker===b.broker&&ledgerCode(a.ledger)===ledgerCode(b.ledger)&&a.region===b.region&&a.term===b.term&&a.currency===b.currency&&n(a.avg)===n(b.avg)&&(codeA&&codeB?codeA===codeB:nameA&&nameA===nameB);}
    if(pending.some(function(r){return !r.holdingId&&rows.some(function(other){return r!==other&&same(r,other);});})){notice("같은 증권사에 같은 종목·통화·평균단가의 행이 있습니다. 기존 행을 수정하거나 평균단가를 확인해 주세요.",true);return;}
    savingHoldings=true;var unlock,saved=0;
    var labels={busy:'보유 내역 저장 중',done:'저장 완료',error:'저장 실패'};
    function progress(){return {percent:Math.floor(saved/pending.length*100),detail:saved+' / '+pending.length+'개 저장 완료'};}
    $('aa-save').textContent='저장 중…';
    uploadDialog('busy','변경된 보유 내역을 저장하고 있습니다.',labels,progress());
    unlock=lockHoldingControls();
    try{
      for(var r of pending){
        uploadDialog('busy',(r.name||r.ticker||'종목')+' 저장 중',labels,progress());
        if(!await saveRow(rows.indexOf(r),true))throw new Error(saved+'개 행 저장 완료 · 저장하지 못한 행을 확인한 뒤 다시 저장해 주세요.');
        saved++;uploadDialog('busy','저장 결과를 확인하고 있습니다.',labels,progress());
      }
      var msg=saved+'개 행을 저장했습니다.';notice(msg);uploadDialog('done',msg,labels,progress());
    }catch(error){notice(error.message,true);uploadDialog('error',error.message,labels,progress());}
    finally{savingHoldings=false;unlock();$('aa-save').textContent='저장';render();syncAccountSave();}
  }
  function renderStatus(index){var el=document.querySelector('[data-status="'+index+'"]'); if(!el)return; var r=rows[index], labels={new:"입력 중",dirty:"미저장",required:"필수값",saving:"저장 중",saved:"저장됨",error:"오류"}; el.textContent=labels[r.state]||""; el.className="aa-rowstatus "+r.state; el.title=r.error||"";}
  function usesUsdExchange(r){return r.region==='해외'&&r.currency==='USD';}
  function sizeExchangeInput(input){if(input&&input.style)input.style.width='calc('+Math.max(1,Math.min(18,input.value.length))+'ch + 16px)';}
  function resetExchangeRate(r){var cached=usesUsdExchange(r)&&exchangeQuote;r.exchangeRate=r.currency==='KRW'?'1':cached?String(cached.price):'';r.fxManual=false;r.fxAsOf=cached?cached.asOf:null;}
  function updateExchangeLabel(){
    var reference=$('aa-exchange-rate');
    if(reference){reference.textContent=exchangeQuote?'$1 = '+Number(exchangeQuote.price).toLocaleString('ko-KR',{maximumFractionDigits:6})+'원':'USD/KRW '+(exchangePromise?'조회 중…':'미확인');reference.title=exchangeQuote?exchangeQuote.source+' · 조회시각 '+quoteTime(exchangeQuote.asOf)+' (한국시간)':exchangeError||'한국투자증권 USD/KRW 당일 적용환율을 조회합니다.';}
    var label=$('aa-exchange-at');if(!label)return;
    label.textContent='적용환율 조회시각: '+(exchangeQuote?quoteTime(exchangeQuote.asOf)+' (한국시간 · USD/KRW)':exchangePromise?'조회 중…':'미확인');
    label.title=exchangeQuote?'1 USD = '+Number(exchangeQuote.price).toLocaleString('ko-KR',{maximumFractionDigits:6})+'원 · '+exchangeQuote.source+(exchangeError?' · 최근 조회 실패: '+exchangeError:''):exchangeError||'한국투자증권 USD/KRW 당일 적용환율을 조회합니다.';
    if(exchangeError&&exchangeQuote)label.textContent+=' · 최근 조회 실패';
  }
  function applyAutomaticExchangeRate(){
    if(!exchangeQuote||savingHoldings||saleBusy)return;
    rows.forEach(function(r,i){
      // Keep every saved or manually entered rate. Only fill an empty automatic USD rate.
      if(!usesUsdExchange(r)||r.fxManual||String(r.exchangeRate==null?'':r.exchangeRate).trim()!=='')return;
      r.exchangeRate=String(exchangeQuote.price);r.fxAsOf=exchangeQuote.asOf;r.state='dirty';
      var input=document.querySelector('[data-index="'+i+'"][data-field="exchangeRate"]');if(input){input.value=r.exchangeRate;sizeExchangeInput(input);}
      renderStatus(i);
    });
  }
  function requestExchangeRate(force){
    if(exchangePromise)return exchangePromise;
    if(!force&&exchangeQuote&&Date.now()-exchangeReceivedAt<60000){applyAutomaticExchangeRate();updateExchangeLabel();return Promise.resolve();}
    if(!force&&exchangeError&&Date.now()-exchangeAttemptAt<60000){updateExchangeLabel();return Promise.resolve();}
    exchangeAttemptAt=Date.now();exchangeError='';
    exchangePromise=Promise.resolve().then(async function(){
      try{
        var url=api.replace(/\/stock-accounts\/holdings\/?$/,'/exchange-rates/usd-krw'),res=await fetch(url),data=await jsonResponse(res);
        if(!res.ok)throw new Error(data.message||'환율 조회 실패');
        if(!(Number(data.price)>0)||!Number.isFinite(Number(data.price))||data.currency!=='KRW'||!Number.isFinite(Date.parse(data.asOf)))throw new Error('유효한 USD/KRW 적용환율과 조회시각이 없습니다.');
        exchangeQuote=data;exchangeReceivedAt=Date.now();applyAutomaticExchangeRate();
      }catch(error){exchangeError=error.message;}
      finally{exchangePromise=null;updateExchangeLabel();updateQuoteDisplay();}
    });
    updateExchangeLabel();return exchangePromise;
  }
  function hideExchangeInfo(){var tip=$('aa-exchange-tooltip');if(tip)tip.hidden=true;}
  function initExchangeInfo(){
    var tip=$('aa-exchange-tooltip');if(!tip)return;
    var headerText=tip.textContent;
    function buttonFor(target){return target&&target.closest?target.closest('#aa-exchange-info'):null;}
    function show(button){
      tip.textContent=headerText;
      tip.hidden=false;var rect=button.getBoundingClientRect(),width=Math.min(330,window.innerWidth-24);
      tip.style.width=width+'px';tip.style.left=Math.max(12,Math.min(rect.left,window.innerWidth-width-12))+'px';
      var height=tip.getBoundingClientRect().height;tip.style.top=(rect.bottom+height+12<window.innerHeight?rect.bottom+8:Math.max(12,rect.top-height-8))+'px';
    }
    // Keep the column heading's single info button available across row rerenders.
    document.addEventListener('mouseover',function(e){var button=buttonFor(e.target);if(button)show(button);});
    document.addEventListener('mouseout',function(e){var button=buttonFor(e.target);if(button&&!button.contains(e.relatedTarget)&&document.activeElement!==button)hideExchangeInfo();});
    document.addEventListener('focusin',function(e){var button=buttonFor(e.target);if(button)show(button);});
    document.addEventListener('focusout',function(e){if(buttonFor(e.target))hideExchangeInfo();});
    document.addEventListener('click',function(e){var button=buttonFor(e.target);if(button)show(button);});
    document.addEventListener('keydown',function(e){if(e.key==='Escape')hideExchangeInfo();});window.addEventListener('scroll',hideExchangeInfo,true);window.addEventListener('resize',hideExchangeInfo);
  }
  function quoteKey(r){return [r.region,r.ticker,r.name,r.currency].join('|');}
  function quoted(r){return r.quoteState==='ready'&&r.quoteKey===quoteKey(r)&&Number(r.price)>0;}
  function quoteTime(value){return new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hour12:false}).format(new Date(value));}
  function profitPercentValue(value,cost){
    if(value==null||!Number.isFinite(Number(value)))return '';
    var rate=Number.isFinite(cost)&&cost>0?Number(value)/cost*100:null,rateText='';
    if(rate!=null&&Number.isFinite(rate)){
      rate=Number(rate.toFixed(2))||0;
      var rateColor=rate>0?' positive':rate<0?' negative':'';
      rateText='<span class="aa-profit-percent'+rateColor+'">('+(rate>0?'+':'')+rate.toFixed(2)+'%)</span>';
    }
    return rateText;
  }
  function profitCellValue(value,currency,cost){
    if(value==null||!Number.isFinite(Number(value)))return '미확인';
    var amount=Number(new Intl.NumberFormat('en-US',{useGrouping:false,maximumFractionDigits:currency==='USD'?2:0}).format(value))||0;
    var color=amount>0?' positive':amount<0?' negative':'';
    return '<span class="aa-profit-value'+color+'">'+(amount>0?'+':'')+money(amount,currency)+'</span>'+profitPercentValue(value,cost);
  }
  function gridHoldingDisplay(r){
    var v=holdingValuation(r),raw=String(r.avg==null?'':r.avg).replace(/,/g,'').trim(),average=raw!==''&&Number.isFinite(Number(raw))?Number(raw):null;
    return convertedMoneyDisplay({region:r.region,currency:r.currency,average:average,price:quoted(r)?n(r.price):null,
      value:v.value,profit:v.profit,cost:v.cost,costFallback:v.costFallback},gridDisplayCurrency||r.currency);
  }
  function gridAverageContent(r,i){
    var display=gridHoldingDisplay(r);
    if(display.currency===r.currency)return input(r,'avg',i,'inputmode="decimal"');
    return '<button type="button" class="aa-grid-average-preview" data-edit-average="'+i+'" title="평균단가 수정 (입력 통화: '+esc(r.currency)+')">'+esc(stockSummaryMoney(display.average,display.currency,4))+'<small>'+esc(r.currency)+'로 수정</small></button>';
  }
  function refreshGridAverageCells(){
    var body=$('aa-body');if(!body||!body.querySelectorAll)return;
    body.querySelectorAll('[data-grid-average]').forEach(function(cell){
      var i=Number(cell.dataset.gridAverage),r=rows[i];if(!r)return;
      if(cell.dataset.editing==='true'&&cell.contains(document.activeElement))return;
      if(cell.querySelector('input')&&gridHoldingDisplay(r).currency===r.currency)return;
      delete cell.dataset.editing;cell.innerHTML=gridAverageContent(r,i);
    });
  }
  function updateGridCurrencyControls(){
    var group=$('aa-grid-currency');if(!group)return;
    group.querySelectorAll('[data-grid-currency]').forEach(function(button){button.setAttribute('aria-pressed',String(button.dataset.gridCurrency===gridDisplayCurrency));});
    var note=$('aa-grid-currency-note');if(!note)return;
    var rate=exchangeQuote&&Number(exchangeQuote.price),valid=Number.isFinite(rate)&&rate>0;
    note.textContent='해외 금액은 '+(gridDisplayCurrency==='USD'?'달러':'원화')+' 표시 · '+(valid?'당일 적용환율 $1 = '+rate.toLocaleString('ko-KR',{maximumFractionDigits:6})+'원':'환율 '+(exchangePromise?'조회 중…':'미확인'))+
      (exchangeError&&valid?' · 환율 갱신 실패로 마지막 조회값 적용':'')+' · 평균단가를 누르면 입력 통화로 수정합니다.';
  }
  function initGridCurrency(){
    var group=$('aa-grid-currency'),body=$('aa-body');if(!group||!body)return;
    group.querySelectorAll('[data-grid-currency]').forEach(function(button){button.onclick=function(){
      var currency=button.dataset.gridCurrency;if(currency!=='KRW'&&currency!=='USD')return;
      gridDisplayCurrency=currency;updateQuoteDisplay();
    };});
    body.addEventListener('click',function(event){
      var button=event.target.closest('[data-edit-average]');if(!button||savingHoldings||saleBusy)return;
      var i=Number(button.dataset.editAverage),r=rows[i],cell=button.closest('[data-grid-average]');if(!r||!cell)return;
      cell.dataset.editing='true';cell.innerHTML=input(r,'avg',i,'inputmode="decimal"');
      var editor=cell.querySelector('input');editor.focus();editor.select();
    });
    body.addEventListener('focusout',function(event){
      var cell=event.target.closest('[data-grid-average]');if(!cell||cell.dataset.editing!=='true')return;
      setTimeout(function(){
        if(!cell.isConnected||cell.contains(document.activeElement))return;
        var i=Number(cell.dataset.gridAverage);if(!rows[i])return;
        delete cell.dataset.editing;cell.innerHTML=gridAverageContent(rows[i],i);
      },0);
    });
    updateGridCurrencyControls();
  }
  function quoteCells(r,i){var ok=quoted(r),v=gridHoldingDisplay(r),basis=v.costFallback?'<small class="aa-cost-basis">평균단가 기준</small>':'';
    return '<td class="calc aa-current-price" data-quote-price="'+i+'" title="'+esc(ok?'조회시각 '+quoteTime(r.quoteAt)+' (한국시간) · '+r.quoteSource:(r.quoteError||'시세 조회 중'))+'">'+(ok?(v.price==null?'미확인':money(v.price,v.currency)):r.quoteState==='loading'?'조회 중…':'미확인')+'</td><td class="calc" data-quote-value="'+i+'">'+(v.value==null?'미확인':money(v.value,v.currency))+basis+'</td><td class="calc" data-quote-profit="'+i+'">'+profitCellValue(v.profit,v.currency,v.cost)+'</td>';
  }
  function updateQuoteDisplay(){
    refreshGridAverageCells();updateGridCurrencyControls();
    rows.forEach(function(r,i){var cell=document.querySelector('[data-quote-price="'+i+'"]');if(!cell)return;var holder=document.createElement('tr');holder.innerHTML=quoteCells(r,i);['price','value','profit'].forEach(function(kind){var target=document.querySelector('[data-quote-'+kind+'="'+i+'"]'),fresh=holder.querySelector('[data-quote-'+kind+']');if(target&&fresh){target.replaceChildren.apply(target,Array.from(fresh.childNodes));target.title=fresh.title;}});});
    var label=$('aa-quote-at');if(label){var ready=rows.filter(quoted),times=ready.map(function(r){return r.quoteAt;}).sort(),loading=rows.some(function(r){return r.quoteState==='loading';});label.textContent='시세 조회시각: '+(times.length?(quoteTime(times[0])+(times[0]!==times[times.length-1]?' ~ '+quoteTime(times[times.length-1]):'')+' (한국시간)'):(loading?'조회 중…':'미확인'))+(rows.length>ready.length?' · '+(rows.length-ready.length)+'개 미확인':'');label.title='한국투자증권 Open API · 최근 시세 · 지연 가능. 각 현재가에 마우스를 올리면 종목별 조회시각과 시세 출처를 볼 수 있습니다.';}
    updateSummary();
  }
  var quoteQueue=[],quoteActive=0;
  function requestCurrentPrices(){
    rows.forEach(function(r){var key=quoteKey(r);if(!String(r.name||r.ticker||'').trim()||r.quoteKey===key)return;r.quoteKey=key;r.quoteState='loading';r.quoteError='';quoteQueue.push({row:r,key:key});});
    drainQuotes();
  }
  function drainQuotes(){while(quoteActive<4&&quoteQueue.length){var job=quoteQueue.shift();if(rows.indexOf(job.row)<0||quoteKey(job.row)!==job.key)continue;quoteActive++;fetchCurrentPrice(job).finally(function(){quoteActive--;drainQuotes();});}}
  async function fetchCurrentPrice(job){var r=job.row,key=job.key;
    try{var url=api.replace(/\/stock-accounts\/holdings\/?$/,'/stock-prices/latest'),res=await fetch(url+'?symbol='+encodeURIComponent(r.ticker||'')+'&name='+encodeURIComponent(r.name||'')+'&market='+(r.region==='국내'?'DOMESTIC':'OVERSEAS')+'&currency='+encodeURIComponent(r.currency)),data=await jsonResponse(res);
      if(!res.ok)throw new Error(data.message||'현재가 조회 실패');if(!(Number(data.price)>0)||!Number.isFinite(Date.parse(data.asOf)))throw new Error('유효한 시세와 조회시각이 없습니다.');if(data.currency!==r.currency)throw new Error('시세 통화('+data.currency+')와 입력 통화가 다릅니다.');
      if(rows.indexOf(r)<0||quoteKey(r)!==key)return;r.price=String(data.price);r.quoteAt=data.asOf;r.quoteSource=data.source;r.quoteState='ready';r.quoteSymbol=data.symbol||'';r.quoteSymbolKey=key;
    }catch(e){if(rows.indexOf(r)<0||quoteKey(r)!==key)return;r.quoteState='error';r.quoteError=e.message;}
    updateQuoteDisplay();
  }
  function gridChartCell(r,index){
    if(pageDiv!=="REAL")return "";
    var label=(r.name||r.ticker||"종목")+" 차트 보기";
    return '<td class="aa-chart-cell"><button type="button" class="aa-grid-chart" data-grid-chart="'+index+'" aria-label="'+esc(label)+'" title="'+esc(label)+'"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 4v16h16"/><path d="m7 14 4-5 4 3 5-7"/></svg></button></td>';
  }
  function render(){
    hideExchangeInfo();
    var term=$("aa-term-filter").value;
    var visible=rows.map(function(row,index){return {row:row,index:index};}).filter(function(x){return(regionFilter==="all"||x.row.region===regionFilter)&&(!term||x.row.term===term);});
    $("aa-body").innerHTML=visible.map(function(x,k){var r=x.row,i=x.index,value=n(r.qty)*n(r.price),profit=value-n(r.qty)*n(r.avg);var ledgerCell=integrated?'<td><select data-index="'+i+'" data-field="ledger">'+opts(["실제","가상"],ledgerLabel(r.ledger))+'</select></td>':'';return '<tr><td>'+(k+1)+'</td><td><select data-index="'+i+'" data-field="region">'+opts(["국내","해외"],r.region)+'</select></td><td><select data-index="'+i+'" data-field="term">'+opts(["장기","중기","단기"],r.term)+'</select></td><td data-broker-cell="'+i+'">'+brokerCell(r,i)+'</td>'+ledgerCell+'<td>'+input(r,"name",i,'placeholder="종목명 직접 입력"')+'</td><td><select data-index="'+i+'" data-field="currency">'+opts(["KRW","USD","JPY","CNY","EUR"],r.currency)+'</select></td><td>'+input(r,"qty",i,'inputmode="decimal"')+'</td><td>'+input(r,"exchangeRate",i,'inputmode="decimal"')+'</td>'+gridChartCell(r,i)+'<td data-grid-average="'+i+'">'+gridAverageContent(r,i)+'</td>'+quoteCells(r,i)+'<td class="aa-holding-date" title="최초 저장 시각 (한국시간)">'+esc(r.registeredDate||(r.holdingId?"—":"저장 전"))+'</td><td>'+input(r,"memo",i)+'</td><td><span data-status="'+i+'" class="aa-rowstatus '+r.state+'">'+({new:"입력 중",dirty:"미저장",required:"필수값",saving:"저장 중",saved:"저장됨",error:"오류"}[r.state]||"")+'</span></td><td><button class="aa-delete" data-delete="'+i+'" aria-label="행 삭제">×</button></td></tr>';}).join("")||'<tr><td colspan="'+(16+(integrated?1:0)+(pageDiv==="REAL"?1:0))+'" class="aa-empty">등록된 보유 내역이 없습니다. 행을 추가하거나 엑셀 파일을 업로드해 주세요.</td></tr>';
    $("aa-visible").textContent=visible.length+"개 행"; updateSummary(); fillBotAccounts(); requestCurrentPrices(); requestExchangeRate(); updateQuoteDisplay();
    if(typeof document!=="undefined"&&document.dispatchEvent)publishSaleContext();
  }
  function fillBotAccounts(){
    var sel=$("aa-bot-account"); if(!sel)return;
    var current=sel.value,seen={};
    sel.replaceChildren();
    var placeholder=document.createElement("option");
    placeholder.value=""; placeholder.textContent="계좌 선택"; sel.appendChild(placeholder);
    paperAccounts.forEach(function(account){
      var name=String(account.accountName||"").trim(); if(!name)return;
      seen[name]=true;
      var option=document.createElement("option");
      option.value="id:"+account.accountId;
      option.dataset.accountName=name;
      option.textContent=name+" · 배정 가능 "+money(n(account.availableToAllocate),"KRW");
      sel.appendChild(option);
    });
    function addNew(broker){
      broker=String(broker||"").trim();
      if(!broker)return;
      var name=broker;
      if(seen[name])return;
      seen[name]=true;
      var option=document.createElement("option");
      option.value="new:"+name;
      option.dataset.accountName=name;
      option.textContent=name+" · 새 가상계좌";
      sel.appendChild(option);
    }
    addNew($("aa-upload-broker")&&$("aa-upload-broker").value);
    rows.forEach(function(r){addNew(r.broker);});
    registeredAccounts.forEach(function(account){addNew(account.brokerName);});
    sel.disabled=sel.options.length===1;
    if(sel.disabled){placeholder.textContent="계좌 없음";return;}
    sel.value=current;
    if(!sel.value&&sel.options.length===2)sel.selectedIndex=1;
  }
  function updateSummary(){
    var t=portfolioTotals(rows),fallback=t.costFallbackCount?' · 평균단가 기준 '+t.costFallbackCount+'개':'';
    $('aa-total-value').textContent=t.total==null?'미확인':money(t.total,'KRW');
    $('aa-domestic-value').textContent=t.domestic==null?'미확인':money(t.domestic,'KRW');
    $('aa-overseas-value').textContent=t.overseas==null?'미확인':money(t.overseas,'KRW');
    $('aa-profit').textContent=t.profit==null?'미확인':(t.profit>0?'+':'')+money(t.profit,'KRW');
    $('aa-profit').className=t.profit>0?'positive':t.profit<0?'negative':'';
    $('aa-profit-rate').textContent=t.rate==null?'평균단가 또는 환율 '+t.unknownCount+'개 미확인':'수익률 '+t.rate.toFixed(2)+'%'+fallback;
    $('aa-total-count').textContent='등록 종목 '+t.count+'개'+fallback;
    var dc=t.domesticCount,oc=t.overseasCount;
    $('aa-domestic-count').textContent=dc+'개 종목'+(t.domesticFallbackCount?' · 평균단가 기준 '+t.domesticFallbackCount+'개':'');
    $('aa-overseas-count').textContent=oc+'개 종목'+(t.overseasFallbackCount?' · 평균단가 기준 '+t.overseasFallbackCount+'개':'');
    $('aa-count-all').textContent=t.count;$('aa-count-domestic').textContent=dc;$('aa-count-overseas').textContent=oc;
    renderPrincipal(t.total);
    renderStockSummary();
  }
  function stockSummaryMoney(value,currency,digits){
    if(value==null||!Number.isFinite(value))return '미확인';
    var precision=digits==null?(currency==='KRW'||currency==='JPY'?0:2):digits;
    if(currency==='USD')return new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',minimumFractionDigits:0,maximumFractionDigits:precision}).format(value);
    return new Intl.NumberFormat('ko-KR',{maximumFractionDigits:precision}).format(value)+({KRW:'원',JPY:'엔',CNY:'위안',EUR:'유로'}[currency]||' '+currency);
  }
  function stockSummaryDisplay(stock){
    return convertedMoneyDisplay(stock,stockSummaryCurrency);
  }
  function updateStockSummaryCurrency(){
    var group=$('aa-stock-summary-currency'),description=$('aa-stock-summary-description');
    if(group)group.querySelectorAll('[data-summary-currency]').forEach(function(button){var selected=button.dataset.summaryCurrency===stockSummaryCurrency;button.classList.toggle('active',selected);button.setAttribute('aria-pressed',String(selected));});
    if(!description)return;
    description.title='';
    var rate=exchangeQuote&&Number(exchangeQuote.price),toWon=stockSummaryCurrency==='KRW',fromCurrency=toWon?'USD':'KRW',target=toWon?'원화':'달러';
    if(Number.isFinite(rate)&&rate>0){
      description.textContent='전체 보유 내역 기준 · 평균단가는 수량 가중평균 · 해외 '+fromCurrency+' 금액은 당일 적용환율 $1 = '+rate.toLocaleString('ko-KR',{maximumFractionDigits:6})+'원 기준 '+target+'로 환산'+(toWon?' · 원 단위 반올림':' · 국내 종목은 원화 표시')+(exchangeError?' · 환율 갱신 실패로 마지막 조회값 적용':'');
      description.title='적용환율 조회시각: '+quoteTime(exchangeQuote.asOf)+' (한국시간)';
    }else{
      description.textContent='전체 보유 내역 기준 · 평균단가는 수량 가중평균 · 해외 '+fromCurrency+' '+target+' 환산을 위한 환율 '+(exchangePromise?'조회 중…':'미확인');
    }
  }
  function renderStockSummary(){
    var body=$('aa-stock-summary-body');if(!body)return;
    var items=rows.filter(function(r){return stockSummaryFilter==='all'||(r.region==='해외'?'해외':'국내')===stockSummaryFilter;});
    var summary=stockSummaryRows(items),count=$('aa-stock-summary-count'),totals=distinctStockCounts(rows);
    summary.sort(function(a,b){return a.name.localeCompare(b.name,'ko-KR',{numeric:true,sensitivity:'base'})||a.region.localeCompare(b.region,'ko-KR')||a.currency.localeCompare(b.currency);});
    stockSummaryEntries=summary;
    if(count)count.textContent=distinctStockCounts(items).total+'개 종목';
    [['aa-stock-summary-all',totals.total],['aa-stock-summary-domestic',totals.domestic],['aa-stock-summary-overseas',totals.overseas]].forEach(function(entry){var el=$(entry[0]);if(el)el.textContent=entry[1];});
    var filters=$('aa-stock-summary-filters');
    if(filters)filters.querySelectorAll('[data-summary-filter]').forEach(function(button){var selected=button.dataset.summaryFilter===stockSummaryFilter;button.classList.toggle('active',selected);button.setAttribute('aria-pressed',String(selected));});
    updateStockSummaryCurrency();
    body.innerHTML=summary.map(function(stock,index){
      var display=stockSummaryDisplay(stock),digits=display.currency==='KRW'?0:4;
      var amount=display.profit==null||!Number.isFinite(display.profit)?null:Number(new Intl.NumberFormat('en-US',{useGrouping:false,maximumFractionDigits:display.currency==='KRW'||display.currency==='JPY'?0:2}).format(display.profit))||0;
      var tone=amount>0?' positive':amount<0?' negative':'',profit=amount==null?'미확인':'<span class="aa-profit-value'+tone+'">'+(amount>0?'+':'')+esc(stockSummaryMoney(amount,display.currency))+'</span>'+profitPercentValue(stock.profit,stock.cost);
      var basis=stock.fallbackCount?'<small class="aa-cost-basis">평균단가 기준 '+stock.fallbackCount+'건 포함</small>':'';
      var asOf=stock.quoteAt?' title="'+esc('시세 조회시각: '+quoteTime(stock.quoteAt)+' (한국시간)')+'"':'';
      return '<tr><th scope="row"><button type="button" class="aa-stock-detail-link" data-stock-detail="'+index+'" aria-haspopup="dialog" aria-controls="aa-history-dialog" aria-label="'+esc(stock.name)+' 상세 보기">'+esc(stock.name)+'</button><small>'+esc(stock.region+' · '+display.currency)+'</small></th><td>'+(stock.quantity==null?'미확인':stock.quantity.toLocaleString('ko-KR',{maximumFractionDigits:8}))+'</td><td>'+esc(stockSummaryMoney(display.average,display.currency,digits))+'</td><td class="aa-current-price"'+asOf+'>'+esc(stockSummaryMoney(display.price,display.currency,digits))+'</td><td>'+esc(stockSummaryMoney(display.value,display.currency))+basis+'</td><td>'+profit+'</td></tr>';
    }).join('')||'<tr><td colspan="6" class="aa-stock-summary-empty">'+(stockSummaryFilter==='all'?'아래에 보유 내역을 입력하면 종목별로 합산해 표시합니다.':'등록된 '+esc(stockSummaryFilter)+' 종목이 없습니다.')+'</td></tr>';
    if(purchaseHistoryLots&&$('aa-history-dialog').open)renderPurchaseHistory();
  }
  function initStockSummaryFilters(){
    var filters=$('aa-stock-summary-filters');if(!filters)return;
    filters.querySelectorAll('[data-summary-filter]').forEach(function(button){button.onclick=function(){
      stockSummaryFilter=button.dataset.summaryFilter;
      renderStockSummary();
      var scroll=$('aa-stock-summary-scroll');if(scroll)scroll.scrollTop=0;
    };});
  }
  function initStockSummaryCurrency(){
    var group=$('aa-stock-summary-currency');if(!group)return;
    group.querySelectorAll('[data-summary-currency]').forEach(function(button){button.onclick=function(){
      var currency=button.dataset.summaryCurrency;if(currency!=='KRW'&&currency!=='USD')return;
      stockSummaryCurrency=currency;
      renderStockSummary();
    };});
  }
  function openStockSummaryDetails(index){
    var summary=stockSummaryEntries[index];if(!summary)return;
    // Reuse the exact grouped lots, including name-only purchases, rather than rematching by display name.
    var stock=Object.assign({},summary.lots[0],{name:summary.name});
    var coded=summary.lots.find(function(r){return normalizeMarketSymbol(r.ticker,r.region)||chartQuoteSymbol(r);});
    if(coded)stock.ticker=normalizeMarketSymbol(coded.ticker,coded.region)||chartQuoteSymbol(coded);
    openHistory(stock,'purchases',summary.lots.slice());
  }
  function renderPurchaseHistory(){
    var body=$('aa-purchase-history-body');if(!body||!purchaseHistoryLots)return;
    var lots=purchaseHistoryLots.filter(function(r){return rows.indexOf(r)!==-1;});
    $('aa-purchase-history-count').textContent=lots.length+'건의 구매내역';
    function number(value){var raw=String(value==null?'':value).replace(/,/g,'').trim();return raw!==''&&Number.isFinite(Number(raw))?Number(raw):null;}
    function quantity(value){var amount=number(value);return amount==null?'—':amount.toLocaleString('ko-KR',{maximumFractionDigits:8});}
    body.innerHTML=lots.map(function(r,index){
      var v=holdingValuation(r),price=quoted(r)?stockSummaryMoney(n(r.price),r.currency,4):r.quoteState==='loading'?'조회 중…':'미확인';
      var basis=v.costFallback?'<small class="aa-cost-basis">평균단가 기준</small>':'';
      var amount=v.profit==null?null:Number(v.profit.toFixed(r.currency==='KRW'||r.currency==='JPY'?0:2))||0;
      var tone=amount>0?' positive':amount<0?' negative':'';
      var profit=amount==null?'미확인':'<span class="aa-profit-value'+tone+'">'+(amount>0?'+':'')+esc(stockSummaryMoney(amount,r.currency))+'</span>'+profitPercentValue(v.profit,v.cost);
      var states={new:'입력 중',dirty:'미저장',required:'필수값',saving:'저장 중',saved:'저장됨',error:'오류'},state=Object.prototype.hasOwnProperty.call(states,r.state)?r.state:'new';
      return '<tr><td>'+(index+1)+'</td><td class="aa-purchase-broker">'+esc(r.broker||'—')+(integrated?'<small>'+esc(ledgerLabel(r.ledger))+'</small>':'')+'</td><td>'+esc(r.term||'—')+'</td><td>'+quantity(r.qty)+'</td><td>'+quantity(r.exchangeRate)+'</td><td>'+esc(stockSummaryMoney(number(r.avg),r.currency,4))+'</td><td class="aa-current-price" title="'+esc(quoted(r)?'조회시각 '+quoteTime(r.quoteAt)+' (한국시간)':r.quoteError||'시세 조회 중')+'">'+esc(price)+'</td><td>'+esc(stockSummaryMoney(v.value,r.currency))+basis+'</td><td>'+profit+'</td><td class="aa-holding-date">'+esc(r.registeredDate||(r.holdingId?'—':'저장 전'))+'</td><td class="aa-purchase-memo">'+esc(r.memo||'—')+'</td><td><span class="aa-rowstatus '+state+'">'+states[state]+'</span></td></tr>';
    }).join('')||'<tr><td colspan="12" class="aa-stock-summary-empty">이 종목의 구매내역이 없습니다.</td></tr>';
  }
  var principal="", principalApi=api.replace(/\/holdings\/?$/,"/principal");
  function principalAmount(){var raw=String(principal).replace(/,/g,"").trim(); if(!raw)return null; var v=Number(raw); return isFinite(v)&&v>=0?v:null;}
  function planMoney(value){return new Intl.NumberFormat("ko-KR",{maximumFractionDigits:2}).format(value)+"원";}
  function renderPrincipal(total){
    var holdings=portfolioTotals(rows);
    if(arguments.length===0)total=holdings.total;
    var amount=principalAmount(),text=$("aa-principal-text"),vs=$("aa-value-vs-principal"),totals=registeredPrincipalTotals(registeredAccounts);
    [["aa-total-cost",holdings.cost],["aa-domestic-cost",holdings.domesticCost],["aa-overseas-cost",holdings.overseasCost]].forEach(function(item){
      var card=$(item[0]);if(card)card.textContent=item[1]==null?"미확인":money(item[1],"KRW");
    });
    var remaining=$("aa-remaining-plan"),note=$("aa-remaining-plan-note");
    if(remaining){
      var balance=amount!=null&&holdings.cost!=null?amount-holdings.cost:null;
      remaining.textContent=balance!=null?money(balance,"KRW"):amount==null?"미등록":"미확인";
      remaining.className=balance<0?"negative":"";
      if(note)note.textContent=amount==null?(totals.missing?totals.missing+"개 증권사의 계획금액 미등록":"증권사별 계획금액을 등록해 주세요"):
        holdings.cost==null?"수량·평균단가·환율을 확인해 주세요":balance<0?"계획금액을 초과해 구매했습니다":"계획금액 합계 − 전체 구매금액";
    }
    if(!text||!vs)return;
    text.textContent=totals.count?"계획금액 합계 "+planMoney(totals.total)+(totals.missing?" ("+totals.missing+"개 증권사 미등록)":""):"";
    vs.textContent=total==null?"전체 평가금액 미확인":"전체 평가금액 "+money(total,"KRW");vs.className="aa-vs-principal";
  }
  async function loadPrincipal(){
    if(!pageDiv)return;
    try{var res=await fetch(principalApi+"?div="+encodeURIComponent(pageDiv)),data=await jsonResponse(res);if(!res.ok)return;legacyPrincipal=data.principalKrw==null?null:n(data.principalKrw);renderRegisteredAccounts();}catch(e){}
  }


  $("aa-body").addEventListener("input",function(e){var i=e.target.dataset.index,f=e.target.dataset.field;if(f&&!savingHoldings&&!saleBusy){if(e.isComposing&&f==='avg')return;if(f==='exchangeRate'){rows[i].fxManual=true;rows[i].fxAsOf=null;if(rows[i].region==='해외'&&rows[i].currency==='USD')sizeExchangeInput(e.target);}if(f==="name"&&rows[i].name!==e.target.value)rows[i].ticker="";rows[i][f]=f==='avg'?formatPurchasePriceInput(e.target):e.target.value;rows[i].state="dirty";updateQuoteDisplay();saveRow(Number(i),false);}});
  $("aa-body").addEventListener("change",function(e){var i=e.target.dataset.index,f=e.target.dataset.field;if(f&&!savingHoldings&&!saleBusy){if(f==="name"&&rows[i].name!==e.target.value)rows[i].ticker="";rows[i][f]=f==="avg"?e.target.value.replace(/,/g,""):e.target.value;if(f==="ledger")rows[i].broker=rowDefaultBroker(e.target.value);if(f==="region"){rows[i].currency=e.target.value==="해외"?"USD":"KRW";resetExchangeRate(rows[i]);}if(f==="currency")resetExchangeRate(rows[i]);if(f==="exchangeRate"){rows[i].fxManual=true;rows[i].fxAsOf=null;}saveRow(Number(i),false);render();}});
  $("aa-body").addEventListener("click",async function(e){
    if(e.target.dataset.delete===undefined||savingHoldings||saleBusy||holdingDeletes)return;
    var r=rows[Number(e.target.dataset.delete)];if(!r)return;
    holdingDeletes++;if(typeof document!=="undefined"&&document.dispatchEvent)publishSaleContext();
    try{
      if(r.holdingId){var res=await fetch(api+"/"+r.holdingId,{method:"DELETE"});if(!res.ok)throw new Error("행을 삭제하지 못했습니다.");}
      var index=rows.indexOf(r);if(index>=0)rows.splice(index,1);notice("행을 삭제했습니다.");render();
    }catch(error){notice(error.message,true);}
    finally{holdingDeletes--;if(typeof document!=="undefined"&&document.dispatchEvent)publishSaleContext();}
  });
  $("aa-body").addEventListener("paste",function(e){if(savingHoldings||saleBusy){e.preventDefault();return;}var t=e.target,start=Number(t.dataset.index),col=fields.indexOf(t.dataset.field),text=e.clipboardData&&e.clipboardData.getData("text/plain");if(!text||col<0||(text.indexOf("\t")<0&&text.indexOf("\n")<0))return;e.preventDefault();text.replace(/\r/g,"").trimEnd().split("\n").forEach(function(line,ro){var ri=start+ro;while(ri>=rows.length)rows.push(blank());var r=rows[ri],oldCurrency=r.currency,oldRegion=r.region,pasted={};line.split("\t").forEach(function(v,co){var f=fields[col+co];if(f&&(f!=="broker"||rowBrokerNames(r).indexOf(v.trim())>=0)){if(f==="name"&&r.name!==v.trim())r.ticker="";r[f]=v.trim();pasted[f]=true;}});if(pasted.region&&r.region!==oldRegion&&!pasted.currency)r.currency=r.region==="해외"?"USD":"KRW";if(pasted.exchangeRate){r.fxManual=!!String(r.exchangeRate).trim();r.fxAsOf=null;}else if(r.currency!==oldCurrency||r.region!==oldRegion)resetExchangeRate(r);saveRow(ri,false);});render();});
  $("aa-save").onclick=saveHoldings;
  $("aa-add").onclick=function(){if(savingHoldings||saleBusy)return;rows.push(blank());render();var el=document.querySelector('[data-index="'+(rows.length-1)+'"][data-field="broker"]')||document.querySelector('[data-index="'+(rows.length-1)+'"][data-field="name"]');if(el)el.focus();};
  $("aa-clear").onclick=async function(){
    if(savingHoldings||saleBusy||holdingDeletes)return;
    var warn=pageDiv==="REAL"?"Snowflake에 저장된 실제 계좌 내역만 삭제할까요?":pageDiv==="SCENARIO"?"Snowflake에 저장된 가상 계좌 내역만 삭제할까요?":"실제 계좌와 가상 계좌 내역을 모두 삭제할까요?";
    if(!rows.length||!confirm(warn))return;
    holdingDeletes++;if(typeof document!=="undefined"&&document.dispatchEvent)publishSaleContext();
    try{var res=await fetch(holdingsUrl(),{method:"DELETE"});if(!res.ok)throw new Error("내역을 삭제하지 못했습니다.");rows=[];notice("내역을 삭제했습니다.");render();}
    catch(error){notice(error.message,true);}
    finally{holdingDeletes--;if(typeof document!=="undefined"&&document.dispatchEvent)publishSaleContext();}
  };
  initStockSummaryFilters();
  initStockSummaryCurrency();
  initGridCurrency();
  document.querySelectorAll("[data-filter]").forEach(function(btn){btn.onclick=function(){regionFilter=btn.dataset.filter;document.querySelectorAll("[data-filter]").forEach(function(b){b.classList.toggle("active",b===btn);});render();};}); $("aa-term-filter").onchange=render;

  var headerMap={"구분":"region","국내/해외":"region","투자 기간":"term","기간":"term","계좌구분":"ledger","실제/가상":"ledger","ACCOUNT_DIV":"ledger","종목코드":"ticker","티커":"ticker","종목명":"name","통화":"currency","입력 통화":"currency","수량":"qty","보유 수량":"qty","평균단가":"avg","평균 단가":"avg","평균매입단가":"avg","평균매수단가":"avg","평균매입가":"avg","평균매수가":"avg","매입단가":"avg","매수단가":"avg","구매가":"avg","구입가":"avg","AVG_BUY_PRICE":"avg","현재가":"price","환율":"exchangeRate","메모":"memo"};
  function normalizedHeader(value){return String(value==null?"":value).normalize("NFKC").replace(/[\s\uFEFF]+/g,"").toUpperCase();}
  var normalizedHeaders={};
  Object.keys(headerMap).forEach(function(key){normalizedHeaders[normalizedHeader(key)]=headerMap[key];});
  function headerField(value){
    var name=normalizedHeader(value);
    if(Object.prototype.hasOwnProperty.call(normalizedHeaders,name))return normalizedHeaders[name];
    var withoutUnit=name.replace(/(?:\((?:원|KRW|USD|달러|\$|JPY|엔|CNY|위안|EUR|유로)\)|\[(?:원|KRW|USD|달러|\$|JPY|엔|CNY|위안|EUR|유로)\])$/,"");
    return normalizedHeaders[withoutUnit]==="avg"?"avg":undefined;
  }

  var presetKey="aa-upload-preset-"+(pageDiv||"ALL");
  function readPreset(){try{return JSON.parse(sessionStorage.getItem(presetKey)||"{}");}catch(e){return {};}}
  function writePreset(saved){sessionStorage.setItem(presetKey,JSON.stringify(saved||{broker:$("aa-upload-broker").value.trim()}));}
  function accountReady(){return $("aa-upload-broker").value.trim();}
  function syncAccountSave(){var btn=$("aa-account-save"); if(btn)btn.disabled=!accountReady(); syncSelectedPrincipal(false);}
  (function(){var saved=readPreset();if(saved.broker)$("aa-upload-broker").value=saved.broker;syncAccountSave();})();
  $("aa-upload-broker").addEventListener("input",syncAccountSave);
  $("aa-account-save").onclick=async function(){
    if(saleBusy)return;
    var btn=this;btn.disabled=true;
    try{await saveRegisteredAccount(principalInputDirty||$("aa-principal").value.trim()!=="");notice("증권사와 계획금액을 저장했습니다.");}
    catch(e){notice(e.message,true);}
    finally{btn.disabled=!accountReady();}
  };
  $("aa-registered-body").onclick=async function(e){
    var remove=e.target.closest("[data-delete-account]");
    if(remove){try{await deleteRegisteredAccount(remove.dataset.deleteAccount);}catch(error){notice(error.message,true);}return;}
    var button=e.target.closest("[data-account-id]");if(!button)return;
    var account=registeredAccounts.find(function(item){return String(item.accountId)===button.dataset.accountId;});if(!account)return;
    $("aa-upload-broker").value=account.brokerName;
    syncSelectedPrincipal(true);writePreset();syncAccountSave();$("aa-principal").focus();
  };
  $("aa-principal").addEventListener("input",function(e){principalInputDirty=true;if(!e||!e.isComposing)formatPurchasePriceInput($("aa-principal"));});
  $("aa-principal").addEventListener("compositionend",function(){principalInputDirty=true;formatPurchasePriceInput($("aa-principal"));});
  var uploadReturnFocus=null;
  function uploadDialog(mode,message,labels,progress){
    var names=labels||{busy:'업로드 중',done:'업로드 완료',error:'업로드 실패'};
    var dlg=$('aa-upload-dialog'),box=$('aa-upload-box'),opening=dlg.hidden;
    if(opening)uploadReturnFocus=document.activeElement;
    $('aa-upload-title').textContent=mode==='busy'?names.busy:mode==='done'?names.done:names.error;
    $('aa-upload-text').textContent=message||'';
    $('aa-upload-busy').hidden=mode!=='busy';$('aa-upload-ok').hidden=mode==='busy';
    $('aa-upload-progress').hidden=!progress;
    if(progress){
      var percent=Math.max(0,Math.min(100,Math.floor(Number(progress.percent)||0))),detail=progress.detail||'저장 진행률';
      $('aa-upload-meter').value=percent;
      $('aa-upload-meter').setAttribute('aria-valuetext',percent+'% · '+detail);
      $('aa-upload-percent').textContent=percent+'%';$('aa-upload-detail').textContent=detail;
    }
    dlg.dataset.mode=mode;dlg.hidden=false;
    if(mode!=='busy')$('aa-upload-ok').focus();else if(opening)box.focus();
  }
  function closeUploadDialog(){
    var dlg=$('aa-upload-dialog');if(dlg.dataset.mode==='busy')return;
    dlg.hidden=true;if(uploadReturnFocus&&uploadReturnFocus.isConnected)uploadReturnFocus.focus();uploadReturnFocus=null;
  }
  $('aa-upload-ok').onclick=closeUploadDialog;
  $('aa-upload-dialog').addEventListener('keydown',function(e){
    if(e.key==='Escape'){e.preventDefault();closeUploadDialog();}
    if(e.key==='Tab'){e.preventDefault();($('aa-upload-ok').hidden?$('aa-upload-box'):$('aa-upload-ok')).focus();}
  });
  async function readSnapshotStream(response,onProgress){
    if(!response.ok){var error=await jsonResponse(response);throw new Error(error.message||'스냅샷 저장 요청을 처리하지 못했습니다.');}
    var buffer='',done=null,decoder=new TextDecoder(),reader=null;
    var unknown='저장 결과를 확인하지 못했습니다. 다시 저장하기 전에 스냅샷 목록을 확인해 주세요.';
    function consume(line){
      if(!line.trim())return;
      var event;try{event=JSON.parse(line);}catch(error){throw new Error(unknown);}
      if(event.type==='error')throw new Error(event.message||'스냅샷 저장 실패');
      if(event.type==='done'&&event.ok===true){done=event;return;}
      if(event.type!=='progress'||!Number.isFinite(event.percent)||event.percent<0||event.percent>=100)throw new Error(unknown);
      onProgress(event);
    }
    function consumeLines(final){
      var end;while(!done&&(end=buffer.indexOf('\n'))>=0){var line=buffer.slice(0,end);buffer=buffer.slice(end+1);consume(line);}
      if(final&&!done&&buffer.trim()){consume(buffer);buffer='';}
    }
    try{
      if(response.body&&typeof response.body.getReader==='function'){
        reader=response.body.getReader();
        while(!done){
          var chunk;try{chunk=await reader.read();}catch(error){throw new Error(unknown);}
          buffer+=chunk.done?decoder.decode():decoder.decode(chunk.value,{stream:true});
          consumeLines(chunk.done);if(chunk.done)break;
        }
      }else{buffer=await response.text();consumeLines(true);}
      if(!done)throw new Error(unknown);
      return done;
    }finally{if(reader)reader.releaseLock();}
  }
  async function importData(matrix){
    if(savingHoldings||saleBusy)throw new Error("보유 내역 저장이 끝난 뒤 업로드해 주세요.");
    if(!matrix.length)throw new Error("빈 파일입니다.");
    var presetBroker=$("aa-upload-broker").value.trim();
    if(!presetBroker)throw new Error("엑셀을 올리기 전에 증권사명을 입력해 주세요.");
    var mapped=matrix[0].map(headerField);
    if(mapped.filter(Boolean).length<4)throw new Error("첫 행의 열 이름을 확인해 주세요.");
    var averageColumns=mapped.filter(function(field){return field==="avg";}).length;
    if(!averageColumns)throw new Error("평균단가 열을 찾지 못했습니다. 첫 행에 '평균단가' 열을 추가해 주세요. 기존 '구매가' 열도 사용할 수 있습니다.");
    if(averageColumns>1)throw new Error("평균단가에 해당하는 열이 여러 개입니다. 사용할 열 하나만 남겨 주세요.");
    var added=[],missingTerm=0,missingAverage=0,hasLedgerCol=mapped.indexOf("ledger")>=0,hasCurrencyCol=mapped.indexOf("currency")>=0,hasExchangeCol=mapped.indexOf("exchangeRate")>=0,fallbackLedger=pageDiv==="SCENARIO"?"가상":"실제";
    matrix.slice(1).forEach(function(line){
      var r=blank(),has=false;
      line.forEach(function(v,i){if(mapped[i]){r[mapped[i]]=String(v==null?"":v).trim();if(r[mapped[i]])has=true;}});
      if(!has)return;
      r.broker=presetBroker;
      if(r.region!=="해외")r.region="국내";
      if(["장기","중기","단기"].indexOf(r.term)<0){r.term="장기";missingTerm++;}
      if(!hasLedgerCol||!String(r.ledger||"").trim())r.ledger=fallbackLedger;else r.ledger=ledgerLabel(r.ledger);
      if(!hasCurrencyCol||!r.currency)r.currency=r.region==="해외"?"USD":"KRW";
      if(!hasExchangeCol||!String(r.exchangeRate).trim())r.exchangeRate=r.currency==="KRW"?"1":"";
      r.fxManual=hasExchangeCol&&!!String(r.exchangeRate).trim();
      if(!String(r.avg).trim())missingAverage++;
      added.push(r);
    });
    if(!added.length)throw new Error("가져올 데이터 행이 없습니다.");
    added.forEach(function(r){if(rowBrokerNames(r).indexOf(r.broker)<0)throw new Error("먼저 해당 증권사를 등록해 주세요.");r.state="dirty";});
    var merged=rows.map(function(r){return Object.assign({},r);});
    added.forEach(function(r){
      var matches=merged.filter(function(other){var a=String(other.ticker||'').trim().toUpperCase(),b=String(r.ticker||'').trim().toUpperCase();return other.broker===r.broker&&ledgerCode(other.ledger)===ledgerCode(r.ledger)&&other.region===r.region&&other.term===r.term&&other.currency===r.currency&&n(other.avg)===n(r.avg)&&(a&&b?a===b:String(other.name||'').replace(/\s+/g,'')===String(r.name||'').replace(/\s+/g,''));});
      if(matches.length>1)throw new Error("같은 종목이 여러 행에 있습니다. 중복 행을 정리한 뒤 다시 업로드해 주세요.");
      if(matches.length){var id=matches[0].holdingId;Object.assign(matches[0],r,{holdingId:id});}else merged.push(r);
    });
    rows=merged;render();
    var msg=added.length+"개 행을 가져왔습니다. 확인 후 저장 버튼을 눌러 주세요.";
    if(missingAverage)msg+=" · 평균단가가 비어 있는 "+missingAverage+"개 행은 입력 후 저장해 주세요.";
    if(missingTerm)msg+=" · 투자 기간이 비어 "+missingTerm+"개 행은 장기로 설정";
    notice(msg,missingAverage>0);return {text:msg,error:false};
  }
  $("aa-file").onchange=function(e){var file=e.target.files[0];if(!file)return;uploadDialog("busy",file.name+" 파일을 불러오는 중입니다.");var reader=new FileReader();reader.onload=async function(ev){try{if(!window.XLSX)throw new Error("엑셀 모듈을 불러오지 못했습니다.");var wb=XLSX.read(ev.target.result,{type:"array"}),ws=wb.Sheets[wb.SheetNames[0]];var result=await importData(XLSX.utils.sheet_to_json(ws,{header:1,defval:""}));uploadDialog(result.error?"error":"done",result.text);}catch(err){notice(err.message,true);uploadDialog("error",err.message);}e.target.value="";};reader.readAsArrayBuffer(file);};
  if($('aa-snapshot'))$('aa-snapshot').onclick=async function(){
    if(savingHoldings||saleBusy)return;
    var labels={busy:'스냅샷 저장 중',done:'스냅샷 저장 완료',error:'스냅샷 저장 실패'};
    if(rows.some(function(r){return r.state!=='saved';})){
      var warning='보유 내역의 저장 버튼을 먼저 눌러 주세요.';notice(warning,true);uploadDialog('error',warning,labels);return;
    }
    var note=window.prompt('스냅샷 메모를 입력하세요. 비워도 저장됩니다.','');
    if(note===null)return;
    savingHoldings=true;var unlock,progress={percent:0,detail:'저장 준비 중'};
    uploadDialog('busy','저장할 보유 내역을 확인하고 있습니다.',labels,progress);
    unlock=lockHoldingControls();
    try{
      var res;
      try{res=await fetch(api.replace(/\/holdings\/?$/,'/snapshots/stream'),{method:'POST',headers:{'Content-Type':'application/json','Accept':'application/x-ndjson'},body:JSON.stringify({note:note,accountDiv:pageDiv})});}
      catch(error){throw new Error('저장 결과를 확인하지 못했습니다. 다시 저장하기 전에 스냅샷 목록을 확인해 주세요.');}
      var data=await readSnapshotStream(res,function(event){
        progress={percent:event.percent,detail:event.message||'스냅샷 저장 중'};
        uploadDialog('busy','시세 확인과 스냅샷 저장을 진행하고 있습니다.',labels,progress);
      });
      var msg='스냅샷을 저장했습니다. 종목 '+data.holdingCount+'개';if(data.unpricedCount)msg+=' · 현재가 미확인 '+data.unpricedCount+'개 (평균단가 기준으로 평가)';
      notice(msg);uploadDialog('done',msg,labels,{percent:100,detail:'스냅샷 저장 완료'});
    }catch(error){notice(error.message,true);uploadDialog('error',error.message,labels,progress);}
    finally{savingHoldings=false;unlock();syncAccountSave();}
  };
  var chartStocks=[],historySnapshots=[],historyCache=new Map(),historyPoints=[],historyRequest=0,compareRequest=0;
  var marketStock=null,marketSymbol="",marketRange="12M",marketWidgetGeneration=0,marketWidgetTimer=null,marketLocalChart=null,historyView="quantity",historyMarketFirst=false,historyQuantityStarted=false;
  var historyPrices=[],historyPriceCurrency="",historyPriceSource="",historyPriceError="",historyPriceLoading=false,historyPriceRequest=0,historyWindow=null,historyLoading=false,historyError="";
  var historyTooltipPoint=null;
  var snapshotApi=api.replace(/\/holdings\/?$/,"/snapshots");
  function currentTotals(){return portfolioTotals(rows);}
  function tone(v){v=Math.round(n(v));return v>0?"positive":v<0?"negative":"";}
  function signed(v){v=Math.round(n(v));return (v>0?"+":"")+money(v,"KRW");}
  function qtyText(v){var x=n(v);if(Math.abs(x-Math.round(x))<1e-6)return String(Math.round(x));return String(Math.round(x*10000)/10000);}
  function stockCode(x){return String(x.ticker||"").trim().toUpperCase();}
  function stockName(x){return String(x.name||"").normalize("NFKC").replace(/\s+/g,"").toUpperCase();}
  function sameStock(a,b,byName){
    if(a.region!==b.region)return false;
    var ac=stockCode(a),bc=stockCode(b);
    if(!byName)return !!ac&&ac===bc;
    // Match remaining holdings by name even when both codes exist and differ.
    var name=stockName(a);
    return !!name&&name===stockName(b);
  }
  function placeKey(x){return JSON.stringify([String(x.broker||"").trim(),x.region,x.term]);}
  function asCurrent(r){var v=holdingValuation(r);return {broker:r.broker,account:r.account,region:r.region,term:r.term,ticker:r.ticker,name:r.name,currency:r.currency||"",avg:r.avg==null||String(r.avg).trim()===""?null:n(r.avg),qty:n(r.qty),value:v.valueKrw,profit:v.profitKrw,costFallback:v.costFallback};}
  function asSnap(x){return {broker:x.brokerName||"",account:x.accountName||"",region:x.marketScope==="OVERSEAS"?"해외":"국내",term:{LONG:"장기",MEDIUM:"중기",SHORT:"단기"}[x.investmentTerm]||"장기",ticker:x.shortCode||"",name:x.stockName||"",currency:x.currencyCode||"",avg:x.avgBuyPrice==null?null:n(x.avgBuyPrice),qty:n(x.quantity),value:x.marketValueKrw==null?null:n(x.marketValueKrw),profit:x.profitKrw==null?null:n(x.profitKrw),costFallback:!!x.costFallback};}
  function meta(x){return [x.broker,x.region,x.term].filter(Boolean).join(" · ");}
  function summaryCards(t,side){
    var tooltipId="aa-profit-help-"+side;
    var help='<span class="aa-profit-info"><button type="button" class="aa-profit-info-trigger" aria-label="평가손익 계산식" aria-describedby="'+tooltipId+'"><span aria-hidden="true">i</span></button><span class="aa-profit-tooltip" id="'+tooltipId+'" role="tooltip">평가손익 = 현재 평가금액 − 매수금액(수량 × 평균단가 합계)</span></span>';
    return '<article><span class="label">전체 평가금액</span><strong>'+(t.total==null?"미확인":money(t.total,"KRW"))+'</strong><small>종목 '+t.count+'개'+(t.costFallbackCount?' · 평균단가 기준 '+t.costFallbackCount+'개':'')+'</small></article><article><span class="label">국내평가금액</span><strong>'+(t.domestic==null?"미확인":money(t.domestic,"KRW"))+'</strong></article><article><span class="label">해외평가금액</span><strong>'+(t.overseas==null?"미확인":money(t.overseas,"KRW"))+'</strong></article><article class="aa-profit-summary"><span class="label aa-profit-label">평가 손익'+help+'</span><strong class="'+tone(t.profit)+'">'+(t.profit==null?"미확인":signed(t.profit))+'</strong><small>수익률 '+(t.rate==null?"미확인":t.rate.toFixed(2)+"%")+'</small></article>';
  }
  function initProfitInfo(container){
    ["pointerover","focusin"].forEach(function(type){container.addEventListener(type,function(e){var info=e.target.closest(".aa-profit-info");if(info)info.classList.remove("is-dismissed");});});
    container.ownerDocument.addEventListener("keydown",function(e){if(e.key!=="Escape")return;container.querySelectorAll(".aa-profit-info:hover,.aa-profit-info:focus-within").forEach(function(info){info.classList.add("is-dismissed");});});
  }
  function deltaArticle(label,now,then,kind,extra){if(now==null||then==null)return '<article><span>'+esc(label)+'</span><strong>미확인</strong><small>현재가가 없는 종목이 포함되어 비교할 수 없습니다.</small></article>';if(kind!=="count"){now=Math.round(now);then=Math.round(then);}var diff=now-then,detail;if(kind==="count")detail="현재 "+now+"개 · 스냅샷 "+then+"개";else if(kind==="profit")detail="현재 "+signed(now)+" · 스냅샷 "+signed(then);else{var rate=then?diff/then*100:null;detail="현재 "+money(now,"KRW")+" · 스냅샷 "+money(then,"KRW")+(rate==null?"":" · "+(diff>0?"+":"")+rate.toFixed(2)+"%");}if(extra)detail+=" · "+extra;var main=kind==="count"?(diff>0?"+":"")+diff+"개":signed(diff);return '<article><span>'+label+'</span><strong class="'+tone(diff)+'">'+main+'</strong><small>'+detail+'</small></article>';}
  function quantityChange(p){
    var diff=Math.round(((p.current?p.current.qty:0)-(p.snapshot?p.snapshot.qty:0))*10000)/10000;
    return {diff:diff,label:(diff>0?"+":"")+qtyText(diff)+"주",tone:diff>0?"increase":diff<0?"decrease":"unchanged"};
  }
  function quantityFlow(change){
    var description=change.diff>0?"스냅샷 대비 수량 증가":change.diff<0?"스냅샷 대비 수량 감소":"스냅샷 대비 수량 동일";
    return '<div class="aa-qty-flow '+change.tone+'" aria-label="'+description+' '+change.label+'"><small>수량 변화</small><span class="aa-qty-arrow" aria-hidden="true">'+(change.diff>0?'←':change.diff<0?'→':'↔')+'</span><strong>'+change.label+'</strong></div>';
  }
  function lineBox(kind,x,change,chartIndex){var tags={keep:["유지","keep"],"new":["신규","new"],closed:["청산","closed"],move:["이동","move"]};var tag=tags[kind];return '<div class="aa-line"><span class="aa-tag '+tag[1]+'">'+tag[0]+'</span><div><b>'+esc(x.name||x.ticker||"종목명 없음")+'</b><button type="button" class="aa-history-link" data-history="'+chartIndex+'">차트 보기</button><small>'+esc(meta(x))+'</small></div><div class="nums"><span>수량 '+qtyText(x.qty)+(change?' <small class="aa-qty-badge '+change.tone+'">'+change.label+'</small>':'')+'</span><span>'+(x.value==null?"미확인":money(x.value,"KRW"))+(x.costFallback?'<small class="aa-cost-basis">평균단가 기준</small>':'')+'</span><span class="'+tone(x.profit)+'">'+(x.profit==null?"미확인":signed(x.profit))+'</span></div></div>';}
  function pairHoldings(lines){
    var snap=(lines||[]).map(asSnap), used={}, pairs=rows.map(function(r){return {status:"pending",current:asCurrent(r)};});
    function match(byName,samePlace,lot){
      function eligible(p,s){var c=p.current;return sameStock(c,s,byName)&&(!samePlace||placeKey(c)===placeKey(s))&&(!lot||(c.avg!=null&&s.avg!=null&&c.avg===s.avg&&c.currency===s.currency&&(lot!==2||c.qty===s.qty)));}
      // Compute candidates before consuming matches so ambiguous names stay unmatched.
      var pending=pairs.filter(function(p){return p.status==="pending";});
      var candidates=pending.map(function(p){return snap.reduce(function(indices,s,i){if(!used[i]&&eligible(p,s))indices.push(i);return indices;},[]);});
      pending.forEach(function(p,k){
        var choices=candidates[k].filter(function(i){return !used[i];});
        if(!choices.length)return;
        if(lot||byName||!samePlace){
          if(choices.length!==1)return;
          var claimants=candidates.filter(function(indices){return indices.indexOf(choices[0])!==-1;});
          if(claimants.length!==1)return;
        }
        var i=choices[0];used[i]=true;p.snapshot=snap[i];p.status=samePlace?"keep":"move";
      });
    }
    // Resolve repeated holdings by purchase price/currency, then quantity, before name fallback.
    function matchLots(byName,samePlace){match(byName,samePlace,2);match(byName,samePlace,1);match(byName,samePlace,0);}
    matchLots(false,true);
    matchLots(false,false);
    matchLots(true,true);
    matchLots(true,false);
    pairs.forEach(function(p){if(p.status==="pending")p.status="new";});
    snap.forEach(function(s,i){if(!used[i])pairs.push({status:"closed",snapshot:s});});
    pairs.forEach(function(p){var cv=p.current?p.current.value:0, sv=p.snapshot?p.snapshot.value:0; p.abs=Math.abs(cv-sv);});
    var order={keep:0,move:1,"new":2,closed:3};
    pairs.sort(function(a,b){return order[a.status]-order[b.status]||b.abs-a.abs;});
    return pairs;
  }
  function comparePrincipalText(value,missing){
    if(value==null||(typeof value!=="number"&&typeof value!=="string")||String(value).trim()==="")return missing;
    var amount=Number(value);
    return Number.isFinite(amount)&&amount>=0?money(amount,"KRW"):missing;
  }
  function renderComparePrincipals(snapshot){
    var totals=registeredPrincipalTotals(registeredAccounts),current=$("aa-current-principal"),saved=$("aa-snapshot-principal");
    if(current)current.textContent=totals.count&&!totals.missing?comparePrincipalText(totals.total,"미등록"):"미등록";
    if(arguments.length&&saved){
      saved.textContent=snapshot?comparePrincipalText(snapshot.principalKrw,"기록 없음"):"스냅샷 없음";
      saved.title=snapshot&&snapshot.principalKrw==null?"이 스냅샷에는 저장 당시 계획금액이 기록되어 있지 않습니다.":"";
    }
  }
  function renderCompare(snapshot){
    renderComparePrincipals(snapshot);
    var now=currentTotals();
    $("aa-now-cards").innerHTML=summaryCards(now,"current");
    if(!snapshot){$("aa-delta").innerHTML='<article><span>변화</span><strong>비교할 스냅샷이 없습니다.</strong><small>스냅샷을 저장한 뒤 다시 열어 주세요.</small></article>'; $("aa-snap-cards").innerHTML='<div class="aa-snap-empty">아직 스냅샷이 없습니다. 편집 화면의 스냅샷 버튼으로 현재 포트폴리오를 남겨 주세요.</div>'; $("aa-pairs").innerHTML=""; return;}
    var then={total:snapshot.totalValueKrw==null?null:n(snapshot.totalValueKrw),domestic:snapshot.domesticValueKrw==null?null:n(snapshot.domesticValueKrw),overseas:snapshot.overseasValueKrw==null?null:n(snapshot.overseasValueKrw),profit:snapshot.profitKrw==null?null:n(snapshot.profitKrw),rate:snapshot.profitKrw==null?null:(snapshot.profitRate==null?0:n(snapshot.profitRate)),count:n(snapshot.holdingCount),costFallbackCount:n(snapshot.costFallbackCount)};
    if(Array.isArray(snapshot.lines))then.count=distinctStockCounts(snapshot.lines.map(asSnap)).total;
    $("aa-snap-cards").innerHTML=summaryCards(then,"snapshot");
    $("aa-delta").innerHTML=deltaArticle("전체 평가금액",now.total,then.total)+deltaArticle("국내평가금액",now.domestic,then.domestic)+deltaArticle("해외평가금액",now.overseas,then.overseas)+deltaArticle("종목 수",now.count,then.count,"count");
    var html='<div class="aa-pair aa-pair-head"><div class="aa-colhead">상태 · 종목 · 수량 / 평가금액 / 손익</div><div aria-hidden="true"></div><div class="aa-colhead">상태 · 종목 · 수량 / 평가금액 / 손익</div></div>';
    chartStocks=[];
    pairHoldings(snapshot.lines).forEach(function(p,index){
      chartStocks.push(p.current||p.snapshot);
      var change=quantityChange(p);
      html+='<div class="aa-pair">';
      html+=(p.current?lineBox(p.status,p.current,change,index):'<div class="aa-line empty">현재에는 없는 종목입니다.</div>');
      html+=quantityFlow(change);
      html+=(p.snapshot?lineBox(p.status,p.snapshot,null,index):'<div class="aa-line empty">스냅샷에는 없는 종목입니다.</div>');
      html+='</div>';
    });
    $("aa-pairs").innerHTML=html||'<div class="aa-snap-empty">비교할 종목이 없습니다.</div>';
  }
  function historyPoint(snapshot,stock){
    var matches=(snapshot.lines||[]).filter(function(x){var s=asSnap(x);return sameStock(stock,s,false)||sameStock(stock,s,true);});
    return {date:snapshot.snapshotAt,qty:matches.reduce(function(total,x){return total+n(x.quantity);},0)};
  }
  async function loadHistorySnapshot(header){
    var key=String(header.snapshotId);
    if(!historyCache.has(key)){
      var promise=(async function(){
        var res=await fetch(snapshotApi+"/"+encodeURIComponent(key)),data=await jsonResponse(res);
        if(!res.ok)throw new Error(data.message||"스냅샷을 불러오지 못했습니다.");
        return data;
      })();
      historyCache.set(key,promise);
      promise.catch(function(){if(historyCache.get(key)===promise)historyCache.delete(key);});
    }
    return historyCache.get(key);
  }
  function normalizeMarketSymbol(value,region){
    var code=String(value||"").trim().toUpperCase();
    if(region==="국내"){
      var domestic=code.match(/^(?:(?:KRX|KOSPI|KOSDAQ):)?A?(\d{6})(?:\.K[QS])?$/);
      if(domestic)return "KRX:"+domestic[1];
    }
    if(/^(NASDAQ|NYSE|AMEX|NYSEARCA):[A-Z0-9][A-Z0-9._\/-]{0,24}$/.test(code))return code;
    if(region!=="국내"&&/^[A-Z][A-Z0-9.\/-]{0,14}$/.test(code)&&!/^US[A-Z0-9]{9}\d$/.test(code))return code;
    return "";
  }
  function chartQuoteSymbol(stock){
    return stock.quoteSymbolKey===[stock.region,stock.ticker,stock.name,stock.currency].join("|")?normalizeMarketSymbol(stock.quoteSymbol,stock.region):"";
  }
  function historyMarketSymbol(stock){
    var code=normalizeMarketSymbol(stock.ticker,stock.region)||chartQuoteSymbol(stock);
    if(code)return code;
    // Older name-only snapshots can reuse a code already present in this portfolio.
    var candidates=rows;
    for(var i=0;i<candidates.length;i++){
      if(sameStock(stock,candidates[i],true)){
        code=normalizeMarketSymbol(candidates[i].ticker,stock.region)||chartQuoteSymbol(candidates[i]);
        if(code)return code;
      }
    }
    var aliases={"아이온큐":"NYSE:IONQ","리게티컴퓨팅":"NASDAQ:RGTI","뉴스케일파워":"NYSE:SMR","오클로":"NYSE:OKLO","이노데이터":"NASDAQ:INOD","팔로알토네트웍스":"NASDAQ:PANW","삼성전자":"KRX:005930","레인보우로보틱스":"KRX:277810","ACEKRX금현물":"KRX:411060","두산에너빌리티":"KRX:034020","TSMC(ADR)":"NYSE:TSM","TSMC":"NYSE:TSM"};
    return aliases[stockName(stock)]||normalizeMarketSymbol(stock.name,stock.region);
  }
  async function resolveMarketSymbol(stock){
    var symbol=historyMarketSymbol(stock);if(symbol)return symbol;
    var url=api.replace(/\/stock-accounts\/holdings\/?$/,"/stock-prices/latest");
    var response=await fetch(url+"?symbol="+encodeURIComponent(stock.ticker||"")+"&name="+encodeURIComponent(stock.name||"")+"&market="+(stock.region==="국내"?"DOMESTIC":"OVERSEAS")),data=await jsonResponse(response);
    if(!response.ok)throw new Error(data.message||"종목코드를 찾지 못했습니다. 아래에서 코드를 입력해 주세요.");
    if(stock.currency&&data.currency!==stock.currency)throw new Error("시세 통화와 입력 통화가 다릅니다. 종목코드를 확인해 주세요.");
    symbol=normalizeMarketSymbol(data.symbol,stock.region);
    if(!symbol)throw new Error("종목코드를 찾지 못했습니다. 아래에서 코드를 입력해 주세요.");
    stock.quoteSymbol=data.symbol;stock.quoteSymbolKey=[stock.region,stock.ticker,stock.name,stock.currency].join("|");
    return symbol;
  }
  function clearMarketWidget(){
    marketWidgetGeneration++;window.clearTimeout(marketWidgetTimer);marketWidgetTimer=null;
    if(marketLocalChart){marketLocalChart.destroy();marketLocalChart=null;}
    $("aa-market-widget").replaceChildren();
  }
  async function mountMarketWidget(){
    clearMarketWidget();
    var host=$("aa-market-widget"),status=$("aa-market-status"),generation=marketWidgetGeneration;
    $("aa-market-retry").hidden=true;
    $("aa-market-external").href="https://www.tradingview.com/chart/"+(marketSymbol?"?symbol="+encodeURIComponent(marketSymbol):"");
    host.hidden=true;status.textContent="과거 시세 차트를 불러오는 중입니다.";
    function failed(message){
      if(generation!==marketWidgetGeneration)return;
      status.textContent=message;$("aa-market-retry").hidden=false;
    }
    try{
      if(!marketSymbol){
        var resolved=await resolveMarketSymbol(marketStock);
        if(generation!==marketWidgetGeneration)return;
        marketSymbol=resolved;$("aa-market-symbol").value=resolved;$("aa-market-symbol-settings").open=false;
      }
    }catch(e){
      if(generation!==marketWidgetGeneration)return;
      $("aa-market-symbol-settings").open=true;failed(e.message);return;
    }
    $("aa-market-external").href="https://www.tradingview.com/chart/"+(marketSymbol?"?symbol="+encodeURIComponent(marketSymbol):"");
    $("aa-market-ranges").hidden=false;
    host.hidden=false;status.textContent="과거 시세 차트를 불러오는 중입니다.";
    marketLocalChart=window.QuietAlpha.StockMarketChart.mount(host,{
      symbol:marketSymbol,name:marketStock.name||marketSymbol,market:marketStock.region==="국내"?"DOMESTIC":"OVERSEAS",range:marketRange,
      historyUrl:api.replace(/\/stock-accounts\/holdings\/?$/,"/stock-prices/history"),libraryPath:app.dataset.chartLibraryUrl,
      onReady:function(message){if(generation===marketWidgetGeneration){status.textContent=message;$("aa-market-retry").hidden=true;}},
      onProgress:function(message){if(generation===marketWidgetGeneration)status.textContent=message;},onError:failed
    });
  }
  function updateHistoryVisibility(){
    var showPrice=historyView==="market",showPurchases=historyView==="purchases",showQty=historyView==="quantity"&&($("aa-history-quantity").checked||$("aa-history-price").checked);
    $("aa-history-tabs").hidden=false;
    $("aa-history-purchases-view").hidden=!purchaseHistoryLots;
    $("aa-history-quantity-view").hidden=!!purchaseHistoryLots;
    $("aa-history-purchases-view").setAttribute("aria-pressed",String(showPurchases));
    $("aa-purchase-history").hidden=!showPurchases;
    var description=$("aa-history-description");
    if(description)description.textContent=showPrice?"해당 종목의 과거 주가를 기간별로 조회할 수 있습니다. 가격은 거래소 통화 기준입니다.":showPurchases?"입력한 보유 내역 중 이 종목의 구매내역만 표시합니다. 미저장 변경사항도 포함되며, 금액은 종목 통화 기준입니다.":"가장 오래된 스냅샷부터 오늘까지의 보유 수량과 일별 주식가격을 함께 볼 수 있습니다. 보유 수량은 마지막 스냅샷 기준이며, 가격은 거래소 통화로 표시합니다.";
    $("aa-quantity-history").hidden=!showQty;$("aa-market-history").hidden=!showPrice;$("aa-history-empty").hidden=showQty||showPrice||showPurchases;
    $("aa-history-quantity-options").hidden=historyView!=="quantity";
    $("aa-history-quantity-view").setAttribute("aria-pressed",String(historyView==="quantity"));
    $("aa-history-chart-view").setAttribute("aria-pressed",String(showPrice));
    if(showPrice&&marketStock&&!$("aa-market-widget").hasChildNodes())mountMarketWidget();
    if(showPurchases)renderPurchaseHistory();else if(!showPrice)renderHistory();
  }
  function setHistoryView(view){
    historyView=view;updateHistoryVisibility();$("aa-history-dialog").scrollTop=0;
    if(view==="quantity"&&marketStock&&!historyQuantityStarted)return loadQuantityHistory(marketStock,historyMarketFirst);
  }
  function snapshotHistoryWindow(snapshots,now){
    var today=new Date((now==null?Date.now():now)+9*3600000).toISOString().slice(0,10),from=today,dates=[];
    (snapshots||[]).forEach(function(snapshot){
      var date=String(snapshot.snapshotAt||snapshot.date||"").slice(0,10);
      if(/^\d{4}-\d{2}-\d{2}$/.test(date)&&Number.isFinite(Date.parse(date+"T00:00:00Z"))&&date<from)from=date;
    });
    var end=Date.parse(today+"T00:00:00Z");
    for(var time=Date.parse(from+"T00:00:00Z");time<=end;time+=86400000)dates.push(new Date(time).toISOString().slice(0,10));
    return {from:from,to:today,dates:dates};
  }
  function snapshotHistoryTimeline(points,prices,range){
    var quotes={},events=[],lastQty=null;
    var start=Date.parse(range.from+"T00:00:00+09:00"),end=Date.parse(range.to+"T23:59:59.999+09:00");
    prices.forEach(function(p){var value=Number(p.close);if(p.close!=null&&Number.isFinite(value)&&value>0)quotes[p.date]=value;});
    range.dates.forEach(function(date){
      events.push({date:date,time:Date.parse(date+"T23:59:59.999+09:00"),price:Object.prototype.hasOwnProperty.call(quotes,date)?quotes[date]:null});
    });
    var sorted=points.map(function(p){
      var date=String(p.date),text=date.replace(" ","T");
      if(text.length===10)text+="T00:00:00";
      if(!/(Z|[+-]\d{2}:\d{2})$/i.test(text))text+="+09:00";
      return {date:date,time:Date.parse(text),recordedQty:p.qty,price:null,snapshot:true};
    }).filter(function(p){return Number.isFinite(p.time)&&p.time<=end;}).sort(function(a,b){return a.time-b.time;});
    sorted.forEach(function(p){if(p.time<start)lastQty=p.recordedQty;else events.push(p);});
    events.sort(function(a,b){return a.time-b.time;});
    return events.map(function(p){if(p.snapshot)lastQty=p.recordedQty;return {date:p.date,time:p.time,qty:lastQty,price:p.price};});
  }
  function historyQuoteSymbol(stock){
    var symbol=historyMarketSymbol(stock),parts=symbol.split(":");
    if(parts.length===1)return symbol;
    return parts[0]==="KRX"?parts[1]:/^(NYSE|NASDAQ|AMEX|NYSEARCA)$/.test(parts[0])?symbol:"";
  }
  async function loadHistoryPrices(stock){
    var request=++historyPriceRequest,symbol=historyQuoteSymbol(stock),range=historyWindow||snapshotHistoryWindow(historySnapshots);
    historyPrices=[];historyPriceCurrency="";historyPriceSource="";historyPriceError="";historyPriceLoading=true;renderHistory();
    try{
      if(!symbol){await resolveMarketSymbol(stock);if(request!==historyPriceRequest)return;symbol=historyQuoteSymbol(stock);}
      if(!symbol)throw new Error("주식가격을 조회할 종목코드가 없습니다. 계좌 내역에 종목코드를 입력해 주세요.");
      var url=api.replace(/\/stock-accounts\/holdings\/?$/,"/stock-prices/history");
      var res=await fetch(url+"?symbol="+encodeURIComponent(symbol)+"&market="+(stock.region==="국내"?"DOMESTIC":"OVERSEAS")+"&from="+encodeURIComponent(range.from)),data=await jsonResponse(res);
      if(!res.ok)throw new Error(data.message||"주식가격을 불러오지 못했습니다.");
      if(!Array.isArray(data.prices))throw new Error("주식가격 응답을 확인할 수 없습니다.");
      if(request!==historyPriceRequest)return;
      historyPrices=data.prices;historyPriceCurrency=data.currency||"";historyPriceSource=data.source||"한국투자증권 Open API";
      if(!historyPrices.length)historyPriceError="선택한 스냅샷 기간에 제공된 거래 시세가 없습니다.";
    }catch(e){if(request===historyPriceRequest)historyPriceError=e.message;}
    finally{if(request===historyPriceRequest){historyPriceLoading=false;renderHistory();}}
  }
  function hideHistoryTooltip(){
    var tooltip=$("aa-history-tooltip");if(tooltip)tooltip.hidden=true;
    if(historyTooltipPoint)historyTooltipPoint.removeAttribute("aria-describedby");
    historyTooltipPoint=null;
  }
  function showHistoryTooltip(point){
    var tooltip=$("aa-history-tooltip"),graph=point.closest(".aa-history-graph");
    if(!tooltip||!graph)return;
    hideHistoryTooltip();historyTooltipPoint=point;
    tooltip.querySelector(".aa-history-tooltip-date").textContent=point.dataset.historyDate;
    tooltip.querySelector("strong").textContent=point.dataset.historyValue;
    tooltip.dataset.kind=point.dataset.historyKind;
    tooltip.hidden=false;point.setAttribute("aria-describedby","aa-history-tooltip");
    var bounds=graph.getBoundingClientRect(),target=point.getBoundingClientRect(),width=tooltip.offsetWidth,height=tooltip.offsetHeight;
    var left=(target.left+target.right)/2-bounds.left-width/2,top=target.top-bounds.top-height-10;
    if(top<8)top=target.bottom-bounds.top+10;
    tooltip.style.left=Math.max(8,Math.min(left,graph.clientWidth-width-8))+"px";
    tooltip.style.top=Math.max(8,Math.min(top,graph.clientHeight-height-8))+"px";
  }
  function renderHistory(){
    hideHistoryTooltip();
    var content=$("aa-history-content"),showQty=$("aa-history-quantity").checked,showPrice=$("aa-history-price").checked;
    var range=historyWindow||snapshotHistoryWindow(historyPoints),daily=snapshotHistoryTimeline(historyError?[]:historyPoints,historyPrices,range);
    var status=[];
    if(showQty&&historyLoading)status.push("보유 수량 이력을 불러오는 중입니다.");
    if(showQty&&historyError)status.push(historyError);
    if(showPrice&&historyPriceLoading)status.push("스냅샷 기간의 주식가격을 불러오는 중입니다.");
    if(showPrice&&historyPriceError)status.push(historyPriceError);
    if(showPrice&&historyPriceCurrency)status.push("가격: "+(historyPriceSource||"한국투자증권 Open API")+" · "+historyPriceCurrency+" · 일별 종가 (당일은 최신 시세)");
    $("aa-history-price-status").textContent=status.join(" ");
    $("aa-history-price-retry").hidden=!showPrice||!historyPriceError||historyPriceLoading;
    $("aa-quantity-title").textContent="스냅샷 전체 기간 · "+(showQty&&showPrice?"보유 수량 / 주식가격":showPrice?"주식가격":"보유 수량");
    if(!showQty&&!showPrice){content.textContent="보유 주식 수 또는 주식가격을 선택해 주세요.";return;}
    var width=800,height=280,left=78,right=706,top=28,bottom=218;
    var firstTime=daily[0].time,lastTime=daily[daily.length-1].time;
    function x(i){return lastTime===firstTime?(left+right)/2:left+(daily[i].time-firstTime)/(lastTime-firstTime)*(right-left);}
    var qtyMax=Math.max.apply(null,[0.0001].concat(daily.map(function(p){return p.qty||0;})))*1.1;
    var priceValues=daily.filter(function(p){return p.price!=null;}).map(function(p){return p.price;});
    var priceLow=priceValues.length?Math.min.apply(null,priceValues)*0.98:0,priceHigh=priceValues.length?Math.max.apply(null,priceValues)*1.02:1;
    function priceText(value){return Number(value.toFixed(2)).toLocaleString("ko-KR");}
    var svg='<svg viewBox="0 0 '+width+' '+height+'" role="group" aria-label="스냅샷 전체 기간 보유 수량과 주식가격 추이">';
    if(showQty)svg+='<text x="'+left+'" y="16" fill="#2563eb">보유 수량 (주)</text>';
    if(showPrice)svg+='<text x="'+right+'" y="16" text-anchor="end" fill="#b45309">주식가격'+(historyPriceCurrency?' ('+esc(historyPriceCurrency)+')':'')+'</text>';
    for(var tick=0;tick<=4;tick++){
      var y=bottom-(bottom-top)*tick/4;
      svg+='<line x1="'+left+'" y1="'+y+'" x2="'+right+'" y2="'+y+'" stroke="#e2e8f0"/>';
      if(showQty)svg+='<text x="'+(left-8)+'" y="'+(y+4)+'" text-anchor="end" fill="#2563eb">'+esc(qtyText(qtyMax*tick/4))+'</text>';
      if(showPrice&&priceValues.length)svg+='<text x="'+(right+8)+'" y="'+(y+4)+'" fill="#b45309">'+priceText(priceLow+(priceHigh-priceLow)*tick/4)+'</text>';
    }
    function series(key,color,stepped){
      var path="",dots="",started=false;
      daily.forEach(function(p,i){
        if(p[key]==null)return;
        var px=x(i),py=bottom-(key==="qty"?p.qty/qtyMax:(p.price-priceLow)/(priceHigh-priceLow))*(bottom-top);
        path+=started?(stepped?' H '+px+' V '+py:' L '+px+' '+py):' M '+px+' '+py;started=true;
        var value=key==='qty'?"보유 주식 수 "+qtyText(p.qty)+"주":"주식가격 "+priceText(p.price)+(historyPriceCurrency?" "+historyPriceCurrency:"");
        dots+='<g class="aa-history-point" tabindex="0" role="img" aria-label="'+esc(p.date+' · '+value)+'" data-history-date="'+esc(p.date)+'" data-history-value="'+esc(value)+'" data-history-kind="'+key+'"><circle class="aa-history-hit" cx="'+px+'" cy="'+py+'" r="8" fill="transparent"/><circle class="aa-history-dot" cx="'+px+'" cy="'+py+'" r="3" fill="'+color+'"/></g>';
      });
      return '<path d="'+path+'" fill="none" stroke="'+color+'" stroke-width="2.5"/>'+dots;
    }
    if(showQty)svg+=series("qty","#2563eb",true);
    if(showPrice)svg+=series("price","#b45309",false);
    var lastLabel=-Infinity,lastIndex=daily.length-1,longRange=range.from.slice(0,4)!==range.to.slice(0,4);
    daily.forEach(function(p,i){
      var px=x(i);
      if(i!==lastIndex&&(px-lastLabel<120||(i>0&&x(lastIndex)-px<120)))return;
      lastLabel=px;
      var label=String(p.date).slice(longRange?2:5,10);
      if(range.dates.length===1&&String(p.date).length>10)label+=" "+String(p.date).slice(11,16);
      svg+='<text x="'+px+'" y="244" text-anchor="middle" fill="#64748b">'+esc(label)+'</text>';
    });
    svg+='</svg>';
    var hasQty=daily.some(function(p){return p.qty!=null;});
    var note='<p class="aa-history-note">'+range.from+' ~ '+range.to+' · 보유 수량은 마지막으로 저장된 스냅샷 기준입니다. 휴장일에는 가격 기록이 없습니다.</p>';
    if(showQty&&!historyLoading&&!hasQty&&!historyError)note+='<p class="aa-history-note">이 기간의 보유 수량을 확인할 스냅샷이 없습니다.</p>';
    var table='<details class="aa-history-values"><summary>스냅샷 기간 상세 값</summary><table><thead><tr><th>날짜</th>'+(showQty?'<th>보유 주식 수</th>':'')+(showPrice?'<th>주식가격 '+esc(historyPriceCurrency)+'</th>':'')+'</tr></thead><tbody>';
    daily.forEach(function(p){table+='<tr><td>'+p.date+'</td>'+(showQty?'<td>'+(p.qty==null?'수량 기록 없음':qtyText(p.qty)+'주')+'</td>':'')+(showPrice?'<td>'+(p.price==null?'시세 기록 없음':priceText(p.price))+'</td>':'')+'</tr>';});
    content.innerHTML='<div class="aa-history-graph"><div class="aa-history-plot">'+svg+'</div><div class="aa-history-tooltip" id="aa-history-tooltip" role="tooltip" hidden><span class="aa-history-tooltip-date"></span><strong></strong></div></div>'+note+table+'</tbody></table></details>';
  }
  async function loadQuantityHistory(stock,refreshSnapshots){
    var request=historyRequest,snapshots=historySnapshots;
    historyQuantityStarted=true;historyLoading=true;historyError="";renderHistory();
    try{
      if(refreshSnapshots){
        var res=await fetch(pageDiv?snapshotApi+"?div="+encodeURIComponent(pageDiv):snapshotApi),list=await jsonResponse(res);
        if(request!==historyRequest)return;
        if(!res.ok||!Array.isArray(list))throw new Error(list.message||"스냅샷 목록을 불러오지 못했습니다.");
        snapshots=list;
      }
      historyWindow=snapshotHistoryWindow(snapshots);
      loadHistoryPrices(stock);
      var headers=snapshots.slice().sort(function(a,b){return String(a.snapshotAt).localeCompare(String(b.snapshotAt))||Number(a.snapshotId)-Number(b.snapshotId);});
      var points=new Array(headers.length),next=0;
      async function worker(){while(next<headers.length){if(request!==historyRequest)return;var i=next++;points[i]=historyPoint(await loadHistorySnapshot(headers[i]),stock);}}
      await Promise.all(Array.from({length:Math.min(4,headers.length)},worker));
      if(request!==historyRequest)return;
      historyPoints=points;historyLoading=false;renderHistory();
    }catch(e){if(request===historyRequest){historyQuantityStarted=false;historyLoading=false;historyError=e.message;renderHistory();}}
  }
  async function openHistory(stock,initialView,lots){
    var dialog=$("aa-history-dialog");historyRequest++;
    historyMarketFirst=initialView==="market";historyQuantityStarted=false;
    purchaseHistoryLots=initialView==="purchases"?(lots||[]):null;
    dialog.classList.toggle("aa-stock-details-dialog",!!purchaseHistoryLots);
    var chartTab=$("aa-history-chart-view");
    chartTab.textContent="차트";
    $("aa-history-tabs").insertBefore(chartTab,historyMarketFirst?$("aa-history-quantity-view"):null);
    $("aa-history-title").textContent=(stock.name||stock.ticker)+(historyMarketFirst?" · 주가 차트":purchaseHistoryLots?" · 종목 상세":" · 주가 / 보유 수량");
    marketStock=stock;marketSymbol=historyMarketSymbol(stock);marketRange="12M";clearMarketWidget();
    $("aa-market-symbol").value=marketSymbol;$("aa-market-symbol-settings").open=!marketSymbol;
    $("aa-market-ranges").querySelectorAll("[data-range]").forEach(function(button){button.setAttribute("aria-pressed",String(button.dataset.range===marketRange));});
    historyView=historyMarketFirst?"market":purchaseHistoryLots?"purchases":"quantity";$("aa-history-quantity").checked=true;$("aa-history-price").checked=true;historyPriceRequest++;
    historyWindow=snapshotHistoryWindow(historySnapshots);historyPrices=[];historyPriceCurrency="";historyPriceSource="";historyPriceError="";historyPriceLoading=false;historyLoading=false;historyError="";
    historyPoints=[];$("aa-history-content").textContent="스냅샷 이력을 불러오는 중입니다.";
    if(!dialog.open)dialog.showModal();
    updateHistoryVisibility();dialog.scrollTop=0;
    if(!historyMarketFirst&&!purchaseHistoryLots)return loadQuantityHistory(stock,false);
  }
  initProfitInfo($("aa-compare-view"));
  $("aa-stock-summary-body").addEventListener("click",function(e){
    var button=e.target.closest("[data-stock-detail]");if(button)openStockSummaryDetails(button.dataset.stockDetail);
  });
  $("aa-body").addEventListener("click",function(e){
    var button=e.target.closest("[data-grid-chart]"),stock=button&&rows[button.dataset.gridChart];
    if(!stock)return;
    if(!String(stock.name||stock.ticker||"").trim()){notice("종목명 또는 종목코드를 입력한 뒤 차트를 열어 주세요.",true);return;}
    openHistory(Object.assign({},stock),"market");
  });
  $("aa-pairs").addEventListener("click",function(e){var button=e.target.closest("[data-history]");if(button&&chartStocks[button.dataset.history])openHistory(chartStocks[button.dataset.history]);});
  $("aa-history-close").onclick=function(){$("aa-history-dialog").close();};
  $("aa-history-dialog").addEventListener("close",function(){hideHistoryTooltip();historyRequest++;historyPriceRequest++;clearMarketWidget();marketStock=null;purchaseHistoryLots=null;$("aa-purchase-history-body").replaceChildren();});
  $("aa-history-content").addEventListener("pointerover",function(e){var point=e.target.closest(".aa-history-point");if(point)showHistoryTooltip(point);});
  $("aa-history-content").addEventListener("pointerout",function(e){var point=e.target.closest(".aa-history-point");if(point&&(!e.relatedTarget||!point.contains(e.relatedTarget)))hideHistoryTooltip();});
  $("aa-history-content").addEventListener("focusin",function(e){var point=e.target.closest(".aa-history-point");if(point)showHistoryTooltip(point);});
  $("aa-history-content").addEventListener("focusout",hideHistoryTooltip);
  $("aa-history-content").addEventListener("pointerdown",function(e){var point=e.target.closest(".aa-history-point");if(point)showHistoryTooltip(point);else hideHistoryTooltip();});
  $("aa-history-content").addEventListener("scroll",hideHistoryTooltip,true);
  $("aa-history-content").addEventListener("keydown",function(e){if(e.key==="Escape")hideHistoryTooltip();});
  $("aa-history-quantity").onchange=updateHistoryVisibility;
  $("aa-history-price").onchange=function(){
    updateHistoryVisibility();
    if(this.checked&&marketStock&&!historyPriceLoading&&!historyPrices.length&&!historyPriceError)loadHistoryPrices(marketStock);
  };
  $("aa-history-price-retry").onclick=function(){if(marketStock)loadHistoryPrices(marketStock);};
  $("aa-history-purchases-view").onclick=function(){setHistoryView("purchases");};
  $("aa-history-quantity-view").onclick=function(){setHistoryView("quantity");};
  $("aa-history-chart-view").onclick=function(){setHistoryView("market");};
  $("aa-market-retry").onclick=function(){if(marketStock)mountMarketWidget();};
  $("aa-market-ranges").onclick=function(e){
    var button=e.target.closest("[data-range]");if(!button||button.dataset.range===marketRange)return;
    marketRange=button.dataset.range;
    this.querySelectorAll("[data-range]").forEach(function(item){item.setAttribute("aria-pressed",String(item===button));});
    mountMarketWidget();
  };
  $("aa-market-symbol-form").onsubmit=function(e){
    e.preventDefault();
    var symbol=normalizeMarketSymbol($("aa-market-symbol").value,marketStock?marketStock.region:"");
    if(!symbol){$("aa-market-status").textContent="종목코드를 확인해 주세요. 예: IONQ, NASDAQ:AAPL, KRX:005930";return;}
    marketSymbol=symbol;$("aa-market-symbol").value=symbol;mountMarketWidget();
  };
  function renderSnapshotStatus(message,principalText,failed){
    renderComparePrincipals();
    $("aa-now-cards").innerHTML=summaryCards(currentTotals(),"current");
    var saved=$("aa-snapshot-principal");
    if(saved){saved.textContent=principalText;saved.title="";}
    $("aa-snap-cards").innerHTML='<div class="aa-snap-empty" role="'+(failed?"alert":"status")+'">'+esc(message)+'</div>';
    $("aa-delta").innerHTML="";$("aa-pairs").innerHTML="";chartStocks=[];
  }
  async function showSnapshot(id){
    var request=++compareRequest;
    if($('aa-snapshot-toggle')){$('aa-snapshot-pick').value=String(id);renderSnapshotPicker();}
    renderSnapshotStatus("스냅샷을 불러오는 중입니다.","불러오는 중",false);
    try{
      var res=await fetch(snapshotApi+"/"+encodeURIComponent(id)),data=await jsonResponse(res);
      if(request!==compareRequest)return;
      if(!res.ok)throw new Error(data.message||"스냅샷을 불러오지 못했습니다.");
      historyCache.set(String(id),Promise.resolve(data));
      renderCompare(data);
    }catch(e){if(request===compareRequest)renderSnapshotStatus(e.message,"조회 실패",true);}
  }
  if($("aa-compare"))$("aa-compare").onclick=async function(){
    var request=++compareRequest;
    app.classList.add("comparing");
    $("aa-compare-view").hidden=false;
    var sel=$("aa-snapshot-pick");sel.hidden=true;sel.innerHTML="";
    renderSnapshotStatus("스냅샷 목록을 불러오는 중입니다.","불러오는 중",false);
    try{
      var res=await fetch(pageDiv?snapshotApi+"?div="+encodeURIComponent(pageDiv):snapshotApi);
      var list=await jsonResponse(res);
      if(request!==compareRequest)return;
      if(!res.ok||!Array.isArray(list))throw new Error(list.message||"스냅샷 목록을 불러오지 못했습니다.");
      historySnapshots=list;historyCache.clear();
      if($('aa-snapshot-toggle'))renderSnapshotPicker();
      if(!list.length){sel.hidden=true; renderCompare(null); return;}
      sel.hidden=false;
      sel.innerHTML=list.map(function(s){return '<option value="'+s.snapshotId+'">'+esc(s.snapshotAt+(s.note?" · "+s.note:""))+'</option>';}).join("");
      await showSnapshot(list[0].snapshotId);
    }catch(e){if(request===compareRequest)renderSnapshotStatus(e.message,"조회 실패",true);}
  };
  $("aa-compare-close").onclick=function(){compareRequest++;app.classList.remove("comparing"); $("aa-compare-view").hidden=true;};
  $("aa-snapshot-pick").onchange=function(){showSnapshot(this.value);};
  var snapshotDeleting=false;
  function renderSnapshotPicker(){
    var toggle=$('aa-snapshot-toggle'),menu=$('aa-snapshot-menu'),sel=$('aa-snapshot-pick');if(!toggle)return;
    var selected=historySnapshots.find(function(s){return String(s.snapshotId)===String(sel.value);})||historySnapshots[0];
    toggle.textContent=selected?selected.snapshotAt+' ▾':'스냅샷 없음';toggle.disabled=snapshotDeleting||!historySnapshots.length;
    menu.hidden=true;toggle.setAttribute('aria-expanded','false');
    menu.innerHTML=historySnapshots.map(function(s){return '<div class="aa-snapshot-menu-row"><button type="button" class="aa-snapshot-choice" data-snapshot-choice="'+esc(s.snapshotId)+'">'+esc(s.snapshotAt+(s.note?' · '+s.note:''))+'</button><button type="button" class="aa-snapshot-remove" data-snapshot-remove="'+esc(s.snapshotId)+'" aria-label="'+esc(s.snapshotAt+' 스냅샷 삭제')+'">×</button></div>';}).join('');
  }
  if($('aa-snapshot-toggle')){
    $('aa-snapshot-toggle').onclick=function(){var menu=$('aa-snapshot-menu');menu.hidden=!menu.hidden;this.setAttribute('aria-expanded',String(!menu.hidden));};
    document.addEventListener('click',function(e){if(!e.target.closest('.aa-snapshot-picker')){$('aa-snapshot-menu').hidden=true;$('aa-snapshot-toggle').setAttribute('aria-expanded','false');}});
    $('aa-snapshot-menu').addEventListener('keydown',function(e){if(e.key==='Escape'){$('aa-snapshot-menu').hidden=true;$('aa-snapshot-toggle').setAttribute('aria-expanded','false');$('aa-snapshot-toggle').focus();}});
    $('aa-snapshot-menu').onclick=function(e){
      var choice=e.target.closest('[data-snapshot-choice]'),remove=e.target.closest('[data-snapshot-remove]');
      if(choice)showSnapshot(choice.getAttribute('data-snapshot-choice'));
      if(remove){var id=remove.getAttribute('data-snapshot-remove'),snapshot=historySnapshots.find(function(s){return String(s.snapshotId)===id;});if(snapshot)confirmSnapshotDelete(snapshot);}
    };
  }
  function confirmSnapshotDelete(snapshot){
    if(snapshotDeleting)return;
    var overlay=document.createElement('div');overlay.className='modal on aa-snapshot-confirm';
    overlay.innerHTML='<section class="modalbox" role="alertdialog" aria-modal="true" aria-labelledby="aa-snapshot-delete-title"><h2 id="aa-snapshot-delete-title">스냅샷을 삭제하시겠습니까?</h2><p>'+esc(snapshot.snapshotAt)+'</p><p class="aa-snapshot-delete-error" role="alert"></p><div class="aa-snapshot-confirm-actions"><button type="button" class="aa-btn" data-no>아니오</button><button type="button" class="aa-btn danger" data-yes>예</button></div></section>';
    document.body.appendChild(overlay);var yes=overlay.querySelector('[data-yes]'),no=overlay.querySelector('[data-no]'),busy=false;
    function close(){if(busy)return;overlay.remove();$('aa-snapshot-toggle').focus();}
    no.onclick=close;no.focus();
    overlay.onclick=function(e){if(e.target===overlay)close();};
    overlay.onkeydown=function(e){if(e.key==='Escape')close();if(e.key==='Tab'){e.preventDefault();(document.activeElement===no?yes:no).focus();}};
    yes.onclick=async function(){
      if(busy)return;busy=true;snapshotDeleting=true;yes.disabled=true;no.disabled=true;yes.textContent='삭제 중…';renderSnapshotPicker();
      try{
        var res=await fetch(snapshotApi+'/'+encodeURIComponent(snapshot.snapshotId),{method:'DELETE'}),result=await jsonResponse(res);
        if(!res.ok&&res.status!==404)throw new Error(result.message||'스냅샷을 삭제하지 못했습니다.');
        var selected=$('aa-snapshot-pick').value;
        compareRequest++;historyRequest++;historyCache.delete(String(snapshot.snapshotId));
        historySnapshots=historySnapshots.filter(function(s){return String(s.snapshotId)!==String(snapshot.snapshotId);});
        var sel=$('aa-snapshot-pick');sel.innerHTML=historySnapshots.map(function(s){return '<option value="'+esc(s.snapshotId)+'">'+esc(s.snapshotAt)+'</option>';}).join('');
        var next=historySnapshots.find(function(s){return String(s.snapshotId)===String(selected);})||historySnapshots[0];
        busy=false;snapshotDeleting=false;overlay.remove();renderSnapshotPicker();
        if(app.classList.contains('comparing')){if(next){sel.value=String(next.snapshotId);await showSnapshot(next.snapshotId);}else{sel.hidden=true;renderCompare(null);}}
        $('aa-snapshot-toggle').focus();
      }catch(error){overlay.querySelector('.aa-snapshot-delete-error').textContent=error.message;busy=false;snapshotDeleting=false;yes.disabled=false;no.disabled=false;yes.textContent='예';renderSnapshotPicker();}
    };
  }
  $("aa-download").onclick=function(){var sample=[["구분","투자 기간","계좌구분","종목명","통화","보유 수량","환율","평균단가","메모"],["국내","장기",pageDiv==="SCENARIO"?"가상":"실제","삼성전자","KRW",10,1,70000,""]];if(window.XLSX){var ws=XLSX.utils.aoa_to_sheet(sample),wb=XLSX.utils.book_new();XLSX.utils.book_append_sheet(wb,ws,"전체계좌");XLSX.writeFile(wb,"전체계좌_업로드_양식.xlsx");}};
  var botPanel=$("aa-bot"),botOpen=$("aa-open-bot"),botTradeSheet=$("aa-bot-trade-sheet"),botTrades=initBotTrades();
  async function loadBotAccounts(){
    var res=await fetch(botAccountsUrl),data=await jsonResponse(res);
    if(!res.ok)throw new Error(data.message||"가상계좌 목록을 불러오지 못했습니다.");
    paperAccounts=Array.isArray(data)?data:[];
    fillBotAccounts();
  }
  async function loadConnections(){
    var res=await fetch(botConnectionsUrl),data=await jsonResponse(res);
    if(!res.ok)throw new Error(data.message||"봇 연결 정보를 불러오지 못했습니다.");
    serverConnections=Array.isArray(data)?data:[];
    renderLinks();
  }
  function renderLinks(){
    $("aa-bot-count").textContent=serverConnections.length+"개 연결됨";
    var list=$("aa-bot-links");
    if(!list)return;
    if(!serverConnections.length){
      list.innerHTML='<p class="connection-empty">아직 연결된 봇이 없습니다. 아래에서 계좌와 봇을 연결해 보세요.</p>';
      return;
    }
    list.innerHTML=serverConnections.map(function(x){
      return '<article class="connection-row"><div class="connection-main"><b>'+esc(x.botName||x.botCode)+'</b><span>'+esc(x.accountName)+'</span></div><strong class="connection-amount">'+esc(money(n(x.allocatedAmount),"KRW"))+'</strong><button type="button" class="link connection-remove" data-unlink="'+esc(x.instanceId)+'">연결 해제</button></article>';
    }).join("");
  }
  if(botOpen&&botPanel){
    botOpen.onclick=async function(){
      var open=botPanel.hidden;
      botPanel.hidden=!open;
      botTradeSheet.hidden=!open;
      app.classList.toggle("bot-mode",open);
      botOpen.classList.toggle("is-on",open);
      botOpen.setAttribute("aria-expanded",open?"true":"false");
      if(open){
        fillBotAccounts();
        try{await Promise.all([loadBotAccounts(),loadConnections(),botTrades.load()]);}
        catch(error){$("aa-bot-msg").textContent=error.message;}
        botPanel.scrollIntoView({behavior:"smooth",block:"nearest"});
      }else{
        updateSummary();
      }
    };
    $("aa-bot-links").onclick=async function(e){
      var instanceId=e.target.dataset.unlink;if(instanceId===undefined)return;
      var button=e.target,msg=$("aa-bot-msg");button.disabled=true;msg.textContent="연결을 해제하는 중입니다.";
      try{
        var res=await fetch(botConnectionsUrl+"/"+encodeURIComponent(instanceId),{method:"DELETE"}),data=await jsonResponse(res);
        if(!res.ok||data.ok===false)throw new Error(data.message||"연결을 해제하지 못했습니다.");
        msg.textContent=data.message||"봇 연결을 해제했습니다.";
        await Promise.all([loadConnections(),loadBotAccounts(),botTrades.load()]);
      }catch(error){msg.textContent=error.message;button.disabled=false;}
    };
    $("aa-bot-capital").addEventListener("input",function(e){if(!e.isComposing)formatPurchasePriceInput(this);});
    $("aa-bot-capital").addEventListener("compositionend",function(){formatPurchasePriceInput(this);});
    $("aa-bot-form").onsubmit=async function(e){
      e.preventDefault();
      var account=$("aa-bot-account"),pick=$("aa-bot-pick"),capital=$("aa-bot-capital").value.replace(/,/g,"").trim(),msg=$("aa-bot-msg"),submit=e.currentTarget.querySelector('[type="submit"]');
      if(!account.value){msg.textContent="연결할 계좌가 없습니다. 증권사 정보를 먼저 저장해 주세요.";return;}
      if(!pick.value){msg.textContent="AI 봇을 선택해 주세요.";return;}
      if(!/^\d+$/.test(capital)||Number(capital)<=0){msg.textContent="배정 투자금을 숫자로 입력해 주세요.";return;}
      var selected=account.options[account.selectedIndex],isExisting=account.value.indexOf("id:")===0;
      var body={accountId:isExisting?Number(account.value.substring(3)):null,accountName:selected.dataset.accountName||selected.textContent,botId:Number(pick.value),allocatedAmount:capital};
      submit.disabled=true;msg.textContent="계좌에 봇을 연결하는 중입니다.";
      try{
        var res=await fetch(botConnectionsUrl,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}),data=await jsonResponse(res);
        if(!res.ok||data.ok===false)throw new Error(data.message||"봇을 연결하지 못했습니다.");
        localStorage.removeItem("aa-bot-links");
        msg.textContent=data.message||"계좌와 봇을 연결했습니다.";
        $("aa-bot-capital").value="";
        await Promise.all([loadConnections(),loadBotAccounts(),botTrades.load()]);
      }catch(error){msg.textContent=error.message;}
      finally{submit.disabled=false;}
    };
    localStorage.removeItem("aa-bot-links");
    Promise.all([loadBotAccounts(),loadConnections()]).catch(function(error){$("aa-bot-msg").textContent=error.message;});
    if(new URLSearchParams(location.search).get("bot")==="1"&&botPanel.hidden)botOpen.click();
  }
  var saleControlStates=new Map();
  function hasUnsavedSaleRows(){
    return rows.some(function(r){return r.state!=="saved"&&(r.holdingId||[r.name,r.ticker,r.qty,r.avg,r.memo].some(function(value){return String(value==null?'':value).trim()!=='';}));});
  }
  function lockSaleControls(){
    if(saleBusy){
      document.querySelectorAll('#aa-body input,#aa-body select,#aa-body [data-delete],#aa-save,#aa-add,#aa-clear,#aa-account-save,#aa-file,#aa-snapshot,[data-delete-account]').forEach(function(el){if(!saleControlStates.has(el))saleControlStates.set(el,el.disabled);el.disabled=true;});
    }else{saleControlStates.forEach(function(disabled,el){el.disabled=disabled;});saleControlStates.clear();}
  }
  function publishSaleContext(){
    lockSaleControls();
    var saving=savingHoldings||saleBusy||holdingDeletes>0||deletingAccounts.size>0,button=$('aa-open-sale');
    if(button)button.disabled=saving;
    document.dispatchEvent(new CustomEvent('aa:sale-context',{detail:{dirty:hasUnsavedSaleRows(),saving:saving}}));
  }
  function applySaleToRows(sale){
    var allocations=new Map((sale.allocations||[]).map(function(item){return [String(item.holdingId),item];}));
    rows=rows.filter(function(row){
      var allocation=allocations.get(String(row.holdingId));if(!allocation)return true;
      if(allocation.deleted||Number(allocation.remainingQuantity)===0){saveTimers.delete(row);return false;}
      row.qty=String(allocation.remainingQuantity);row.savedQty=row.qty;row.state='saved';row.error='';return true;
    });
    purchaseHistoryLots=null;render();
  }
  document.addEventListener('aa:sale-context-request',publishSaleContext);
  document.addEventListener('aa:sale-saving',function(e){saleBusy=!!e.detail.saving;publishSaleContext();});
  document.addEventListener('aa:sale-saved',function(e){
    applySaleToRows(e.detail.sale);
    e.detail.refresh=load({silent:true,preserveOnError:true,throwOnError:true});
  });
  initExchangeInfo();
  load();
  window.setInterval(function(){if(document.hidden||savingHoldings||saleBusy)return;rows.forEach(function(r){r.quoteKey=null;});requestCurrentPrices();requestExchangeRate(true);updateQuoteDisplay();},60000);
})();

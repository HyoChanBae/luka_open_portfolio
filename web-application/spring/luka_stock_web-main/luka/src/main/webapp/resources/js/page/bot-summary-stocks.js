(function () {
  "use strict";
  window.QuietAlpha = window.QuietAlpha || {};

  function code(value) {
    var text = String(value || "").trim().toUpperCase().replace(/^(KRX|KOSPI|KOSDAQ|NASDAQ|NYSE|AMEX):/, "");
    if (/^A\d{6}$/.test(text)) text = text.slice(1);
    if (/^\d{1,6}$/.test(text)) text = text.padStart(6, "0");
    return text.replace(/\.(KS|KQ)$/, "");
  }
  function name(value) { return String(value || "").normalize("NFKC").replace(/\s+/g, "").toUpperCase(); }
  function numeric(value) {
    if (value == null || String(value).trim() === "") return null;
    var result = Number(value);
    return Number.isFinite(result) && result >= 0 ? result : null;
  }
  function amount(value, quantity, price) {
    var explicit = numeric(value);
    if (explicit != null) return explicit;
    if (quantity === 0) return 0;
    price = numeric(price);
    return quantity == null || price == null ? null : numeric(quantity * price);
  }
  function add(left, right) { return left == null || right == null ? null : numeric(left + right); }

  function aggregate(trades) {
    // A name-only legacy row can join a ticker only when that name is unambiguous.
    var codesByName = new Map(), groups = new Map();
    trades.forEach(function (trade) {
      var key = name(trade.symbolName), ticker = code(trade.symbol);
      if (!key || !ticker) return;
      if (!codesByName.has(key)) codesByName.set(key, new Set());
      codesByName.get(key).add(ticker);
    });
    trades.forEach(function (trade, index) {
      var ticker = code(trade.symbol), stockName = name(trade.symbolName);
      var known = codesByName.get(stockName);
      if (!ticker && known && known.size === 1) ticker = Array.from(known)[0];
      var key = ticker ? "code:" + ticker : stockName ? "name:" + stockName : "unknown:" + index;
      if (!groups.has(key)) groups.set(key, {symbol: ticker, name: String(trade.symbolName || "").trim(), quantity: 0, buyAmount: 0, marketValue: 0});
      var group = groups.get(key), quantity = numeric(trade.buyQty);
      if (!group.name && trade.symbolName) group.name = String(trade.symbolName).trim();
      group.quantity = add(group.quantity, quantity);
      group.buyAmount = add(group.buyAmount, amount(trade.buyAmount, quantity, trade.buyPrice));
      group.marketValue = add(group.marketValue, amount(trade.marketValue, quantity, trade.lastPrice));
    });
    return Array.from(groups.values()).sort(function (a, b) {
      return (b.marketValue == null ? -1 : b.marketValue) - (a.marketValue == null ? -1 : a.marketValue)
        || (a.name || a.symbol).localeCompare(b.name || b.symbol, "ko");
    });
  }
  function format(value, precision) {
    return value == null ? "미확인" : value.toLocaleString("ko-KR", {maximumFractionDigits: precision});
  }
  function element(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }
  function render(container, trades, updatedAt) {
    container.replaceChildren();
    var rows = aggregate(trades);
    var heading = element("div", "bot-stock-heading");
    heading.appendChild(element("h3", "", "종목별 누적 매수 내역"));
    heading.appendChild(element("span", "small", rows.length + "개 종목"));
    container.appendChild(heading);
    if (!rows.length) {
      container.appendChild(element("p", "small bot-stock-status", "아직 매수한 종목이 없습니다."));
      return;
    }
    var scroll = element("div", "bot-stock-table-scroll"), table = element("table", "bot-stock-table");
    var thead = element("thead"), header = element("tr");
    ["종목명", "종목 수 (주)", "총 매수액", "총 평가액"].forEach(function (label) {
      var th = element("th", "", label); th.setAttribute("scope", "col"); header.appendChild(th);
    });
    thead.appendChild(header); table.appendChild(thead);
    var tbody = element("tbody");
    rows.forEach(function (row) {
      var tr = element("tr"), stock = element("th"); stock.setAttribute("scope", "row");
      stock.appendChild(element("span", "bot-stock-name", row.name || row.symbol || "종목 정보 없음"));
      if (row.symbol) stock.appendChild(element("small", "bot-stock-symbol", row.symbol));
      tr.appendChild(stock);
      tr.appendChild(element("td", "", format(row.quantity, 8)));
      tr.appendChild(element("td", "", format(row.buyAmount, 2)));
      tr.appendChild(element("td", "", format(row.marketValue, 2)));
      tbody.appendChild(tr);
    });
    table.appendChild(tbody); scroll.appendChild(table); container.appendChild(scroll);
    container.appendChild(element("p", "small bot-stock-note", "종목 수는 누적 매수 수량이며, 총 평가액은 현재가 기준입니다."));
    if (updatedAt) container.appendChild(element("p", "small bot-stock-note", "현재가 업데이트 " + updatedAt));
    if (rows.some(function (row) { return row.quantity == null || row.buyAmount == null || row.marketValue == null; })) {
      container.appendChild(element("p", "small bot-stock-note", "수량·가격 기록이 없는 항목은 미확인으로 표시됩니다."));
    }
  }
  function bind(container) {
    var request = 0, controller = null;
    function cancel() {
      request++;
      if (controller) controller.abort();
      controller = null;
    }
    function load(url) {
      cancel();
      var id = request;
      container.replaceChildren(element("p", "small bot-stock-status", "종목별 내역을 불러오는 중…"));
      controller = new AbortController();
      var response = url ? fetch(url, {signal: controller.signal}) : Promise.reject(new Error("조회 주소 없음"));
      return response.then(function (res) {
        if (!res.ok) throw new Error("조회 실패");
        return res.json();
      }).then(function (data) {
        if (id !== request) return;
        var trades = Array.isArray(data) ? data : data && data.trades;
        if (!Array.isArray(trades)) throw new Error("거래내역 없음");
        render(container, trades, data.currentPriceUpdatedAt);
      }).catch(function (error) {
        if (id !== request || error.name === "AbortError") return;
        container.replaceChildren();
        var message = element("p", "small bot-stock-status", "종목별 내역을 불러오지 못했습니다.");
        message.setAttribute("role", "alert"); container.appendChild(message);
        var retry = element("button", "btn", "다시 시도"); retry.type = "button";
        retry.addEventListener("click", function () { load(url); }); container.appendChild(retry);
      });
    }
    return {load: load, cancel: cancel};
  }
  QuietAlpha.BotSummaryStocks = {aggregate: aggregate, render: render, bind: bind};
})();

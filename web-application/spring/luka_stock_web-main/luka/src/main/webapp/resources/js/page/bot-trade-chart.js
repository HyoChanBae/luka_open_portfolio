(function () {
  "use strict";
  window.QuietAlpha = window.QuietAlpha || {};
  var DAY = 86400000;
  var NS = "http://www.w3.org/2000/svg";

  function dateValue(value) {
    var date = String(value || "").slice(0, 10);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return null;
    var time = Date.parse(date + "T00:00:00Z");
    return Number.isFinite(time) && new Date(time).toISOString().slice(0, 10) === date ? time : null;
  }
  function dayText(time) { return new Date(time).toISOString().slice(0, 10); }
  function number(value) {
    return value == null || value === "" || !Number.isFinite(Number(value)) ? "—"
      : Number(value).toLocaleString("ko-KR", { maximumFractionDigits: 4 });
  }
  function symbol(value) {
    var code = String(value || "").trim().toUpperCase().replace(/^(KRX|KOSPI|KOSDAQ|NASDAQ|NYSE|AMEX|NYSEARCA):/, "");
    if (/^A\d{6}$/.test(code)) code = code.slice(1);
    if (/^\d{1,6}$/.test(code)) code = code.padStart(6, "0");
    return code.replace(/\.(KS|KQ)$/, "");
  }
  function name(value) { return String(value || "").normalize("NFKC").replace(/\s+/g, "").toUpperCase(); }
  function sameStock(a, b) {
    if (a.botId != null && b.botId != null && String(a.botId) !== String(b.botId)) return false;
    var left = symbol(a.symbol), right = symbol(b.symbol);
    return left && right ? left === right : !!name(a.symbolName) && name(a.symbolName) === name(b.symbolName);
  }
  function timeline(selected, trades) {
    var matching = trades.filter(function (trade) { return sameStock(selected, trade); });
    var requested = String(selected.symbol || (matching.find(function (t) { return symbol(t.symbol); }) || {}).symbol || "").trim().toUpperCase();
    var code = symbol(requested);
    if (!code) throw new Error("이 종목은 종목코드가 없어 시세를 조회할 수 없습니다.");
    var groups = new Map();
    matching.forEach(function (trade) {
      var time = dateValue(trade.buyAtDisplay);
      if (time == null) return;
      if (!groups.has(time)) groups.set(time, []);
      groups.get(time).push(trade);
    });
    var dates = Array.from(groups.keys()).sort(function (a, b) { return a - b; });
    if (!dates.length) throw new Error("매수 날짜가 없어 차트 기간을 설정할 수 없습니다.");
    dates.forEach(function (time) {
      groups.get(time).sort(function (a, b) { return String(a.buyAtDisplay).localeCompare(String(b.buyAtDisplay)); });
    });
    return { symbol: /^(NASDAQ|NYSE|AMEX|NYSEARCA):/.test(requested) ? requested : code, name: selected.symbolName || code,
      market: /^\d{6}$/.test(code) ? "DOMESTIC" : "OVERSEAS",
      from: dates[0] - 7 * DAY, to: dates[dates.length - 1] + 7 * DAY,
      groups: groups, count: dates.reduce(function (sum, time) { return sum + groups.get(time).length; }, 0) };
  }
  function pricesFrom(history) {
    var daily = new Map();
    (history.prices || []).forEach(function (price) {
      var time = dateValue(price.date), value = Number(price.close);
      if (time != null && Number.isFinite(value) && value > 0) daily.set(time, value);
    });
    return Array.from(daily, function (entry) { return { time: entry[0], close: entry[1] }; })
      .sort(function (a, b) { return a.time - b.time; });
  }
  function node(tag, className, text) {
    var element = document.createElement(tag);
    if (className) element.className = className;
    if (text != null) element.textContent = text;
    return element;
  }
  function svgNode(tag, attributes, text) {
    var element = document.createElementNS(NS, tag);
    Object.keys(attributes).forEach(function (key) { element.setAttribute(key, attributes[key]); });
    if (text != null) element.textContent = text;
    return element;
  }

  function draw(host, model, history, view) {
    host.replaceChildren();
    var prices = pricesFrom(history).filter(function (p) { return p.time >= view.from && p.time <= view.to; });
    var priceByDate = new Map(prices.map(function (p) { return [p.time, p.close]; }));
    var currency = history.currency || (model.market === "DOMESTIC" ? "KRW" : "USD");
    var width = Math.max(320, host.clientWidth);
    var height = Math.min(width < 600 ? 330 : 440, Math.max(240, (window.innerHeight || 800) - 340));
    var pad = { left: 75, right: 24, top: 28, bottom: 65 };
    var plotW = width - pad.left - pad.right, plotH = height - pad.top - pad.bottom;
    var values = prices.map(function (p) { return p.close; });
    var minimum = values.length ? Math.min.apply(null, values) : 0;
    var maximum = values.length ? Math.max.apply(null, values) : 1;
    var margin = Math.max((maximum - minimum) * 0.14, maximum * 0.01, 0.01);
    var lower = Math.max(0, minimum - margin), upper = maximum + margin;
    function x(time) { return pad.left + (time - view.from) / (view.to - view.from) * plotW; }
    function y(value) { return pad.top + (upper - value) / (upper - lower) * plotH; }
    var svg = svgNode("svg", { viewBox: "0 0 " + width + " " + height, role: "group", "aria-label": model.name + " 일별 주가와 봇 매수 시점" });
    host.appendChild(svg);
    var tooltip = node("div", "bot-chart-tooltip");
    tooltip.id = "botChartTooltip";
    tooltip.setAttribute("role", "tooltip");
    tooltip.hidden = true;
    host.appendChild(tooltip);
    var hideTimer;
    function keepTooltip() { clearTimeout(hideTimer); }
    function hideTooltip() { keepTooltip(); tooltip.hidden = true; }
    tooltip.addEventListener("mouseenter", keepTooltip);
    tooltip.addEventListener("mouseleave", hideTooltip);
    svg.appendChild(svgNode("text", { x: pad.left, y: 15, class: "bot-chart-axis" }, "주가 (" + currency + ")"));
    for (var i = 0; i <= 4; i++) {
      var value = lower + (upper - lower) * i / 4, yy = y(value);
      svg.appendChild(svgNode("line", { x1: pad.left, x2: width - pad.right, y1: yy, y2: yy, class: "bot-chart-grid" }));
      svg.appendChild(svgNode("text", { x: pad.left - 10, y: yy + 4, "text-anchor": "end", class: "bot-chart-axis" }, values.length ? number(Number(value.toFixed(currency === "KRW" ? 0 : 2))) : "—"));
    }
    var ticks = width < 600 ? 2 : 5;
    for (var j = 0; j <= ticks; j++) {
      var time = view.from + Math.round((view.to - view.from) / DAY * j / ticks) * DAY;
      svg.appendChild(svgNode("text", { x: x(time), y: height - 13, "text-anchor": j === 0 ? "start" : j === ticks ? "end" : "middle", class: "bot-chart-axis" }, dayText(time).slice(5)));
    }
    if (prices.length) {
      svg.appendChild(svgNode("path", { d: prices.map(function (p, index) { return (index ? "L" : "M") + x(p.time) + "," + y(p.close); }).join(" "), class: "bot-chart-line" }));
    }
    function interactivePoint(time, close, trades) {
      var missing = close == null, xx = x(time), yy = missing ? height - 39 : y(close);
      var label = dayText(time) + (missing ? " · 해당일 시세 없음" : " · 종가 " + number(close) + " " + currency);
      if (trades) label += " · 매수 " + trades.length + "회";
      var point = svgNode("g", { tabindex: "0", role: "img", "aria-label": label, "aria-describedby": tooltip.id, class: "bot-chart-point" });
      point.appendChild(svgNode("circle", { cx: xx, cy: yy, r: 13, fill: "transparent" }));
      point.appendChild(svgNode("circle", { cx: xx, cy: yy, r: trades ? 7 : 3.5, class: trades ? "bot-chart-buy" + (missing ? " is-missing" : "") : "bot-chart-price" }));
      if (trades && trades.length > 1) point.appendChild(svgNode("text", { x: xx, y: yy - 14, "text-anchor": "middle", class: "bot-chart-count" }, trades.length + "회"));
      svg.appendChild(point);
      function show() {
        keepTooltip();
        tooltip.replaceChildren(node("strong", "", label));
        (trades || []).forEach(function (trade) {
          tooltip.appendChild(node("div", "", String(trade.buyAtDisplay) + " · " + number(trade.buyQty) + "주 · 매수단가 " + number(trade.buyPrice)));
        });
        tooltip.hidden = false;
        tooltip.style.left = Math.max(0, Math.min(xx + 14, width - tooltip.offsetWidth)) + "px";
        tooltip.style.top = Math.max(0, yy - Math.min(tooltip.offsetHeight + 15, yy)) + "px";
      }
      point.addEventListener("mouseenter", show);
      point.addEventListener("mouseleave", function () { hideTimer = setTimeout(hideTooltip, 150); });
      point.addEventListener("focus", show);
      point.addEventListener("blur", hideTooltip);
      point.addEventListener("click", show);
    }
    prices.forEach(function (p) { if (!model.groups.has(p.time)) interactivePoint(p.time, p.close, null); });
    model.groups.forEach(function (trades, time) {
      if (time >= view.from && time <= view.to) interactivePoint(time, priceByDate.get(time), trades);
    });
    if (!prices.length) host.appendChild(node("p", "bot-chart-no-prices", "이 기간에는 제공된 일별 시세가 없습니다. 매수일만 표시합니다."));
  }

  function bind(popup) {
    var body = popup.querySelector(".bot-chart-body");
    var heading = popup.querySelector("h2");
    var subtitle = popup.querySelector(".bot-chart-subtitle");
    var closeButton = popup.querySelector(".close");
    var dialog = popup.querySelector("[role=dialog]");
    var request = 0, controller = null, observer = null, opener = null, previousOverflow = null;
    function close() {
      request++;
      if (controller) controller.abort();
      if (observer) observer.disconnect();
      controller = null; observer = null;
      var wasOpen = popup.classList.contains("on");
      popup.classList.remove("on");
      if (previousOverflow != null) document.body.style.overflow = previousOverflow;
      previousOverflow = null;
      if (wasOpen && opener && opener.isConnected) opener.focus();
    }
    closeButton.addEventListener("click", close);
    popup.addEventListener("click", function (event) { if (event.target === popup) close(); });
    popup.addEventListener("keydown", function (event) {
      if (event.key === "Escape") { event.preventDefault(); close(); }
      if (event.key !== "Tab") return;
      var items = Array.from(dialog.querySelectorAll('button:not(:disabled), [tabindex="0"]'));
      var first = items[0], last = items[items.length - 1];
      if (event.shiftKey && (document.activeElement === first || document.activeElement === dialog)) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    });
    function display(model, history) {
      body.replaceChildren();
      var toolbar = node("div", "bot-chart-toolbar");
      toolbar.appendChild(node("span", "bot-chart-legend", "○ 봇 매수일 · " + model.count + "회 매수"));
      var actions = node("div", "bot-chart-actions");
      var zoomIn = node("button", "", "+"), zoomOut = node("button", "", "−"), reset = node("button", "", "매수 기간");
      [zoomIn, zoomOut, reset].forEach(function (button) { button.type = "button"; actions.appendChild(button); });
      zoomIn.setAttribute("aria-label", "기간 확대"); zoomOut.setAttribute("aria-label", "기간 축소");
      toolbar.appendChild(actions); body.appendChild(toolbar);
      var range = node("p", "small bot-chart-range"); body.appendChild(range);
      var plot = node("div", "bot-chart-plot"); body.appendChild(plot);
      body.appendChild(node("p", "small bot-chart-note", (history.source || "시세") + " · 일별 종가 (당일은 최신 시세) · " + history.currency
        + " · 원에 마우스를 올리면 매수 시간·수량·단가를 볼 수 있습니다. 휴장일이나 아직 시세가 없는 매수일은 하단에 점선 원으로 표시합니다."));
      var view = { from: model.from, to: model.to };
      function redraw() {
        range.textContent = dayText(view.from) + " ~ " + dayText(view.to);
        zoomIn.disabled = view.to - view.from <= 7 * DAY;
        zoomOut.disabled = view.from <= model.from && view.to >= model.to;
        draw(plot, model, history, view);
      }
      function zoom(factor) {
        var span = Math.min(model.to - model.from, Math.max(7 * DAY, Math.round((view.to - view.from) / DAY * factor) * DAY));
        var center = (view.from + view.to) / 2;
        view.from = Math.max(model.from, Math.min(model.to - span, Math.round((center - span / 2) / DAY) * DAY));
        view.to = view.from + span; redraw();
      }
      zoomIn.onclick = function () { zoom(0.5); }; zoomOut.onclick = function () { zoom(2); };
      reset.onclick = function () { view = { from: model.from, to: model.to }; redraw(); };
      redraw();
      if (window.ResizeObserver) { observer = new ResizeObserver(redraw); observer.observe(plot); }
    }
    function open(selected, trades, botName, returnFocus) {
      close(); opener = returnFocus;
      var id = ++request;
      previousOverflow = document.body.style.overflow; document.body.style.overflow = "hidden";
      heading.textContent = (selected.symbolName || selected.symbol || "종목") + " · 주가 / 봇 매수 시점";
      subtitle.textContent = botName || "";
      body.replaceChildren(node("p", "bot-chart-status", "일별 시세를 불러오는 중…"));
      popup.classList.add("on"); closeButton.focus();
      var model;
      try { model = timeline(selected, trades); }
      catch (error) { body.replaceChildren(node("p", "bot-chart-status", error.message)); return; }
      controller = new AbortController();
      var url = popup.getAttribute("data-price-url") + "?" + new URLSearchParams({ symbol: model.symbol, market: model.market, from: dayText(model.from) });
      fetch(url, { signal: controller.signal }).then(function (res) {
        if (!res.ok) throw new Error("시세를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.");
        return res.json();
      }).then(function (history) {
        if (id !== request) return;
        display(model, history);
      }).catch(function (error) {
        if (id !== request || error.name === "AbortError") return;
        body.replaceChildren();
        var message = node("p", "bot-chart-status", error.message);
        message.setAttribute("role", "alert"); body.appendChild(message);
        var retry = node("button", "btn", "다시 시도"); retry.type = "button";
        retry.onclick = function () { open(selected, trades, botName, returnFocus); }; body.appendChild(retry);
      });
    }
    return { open: open, close: close };
  }
  QuietAlpha.BotTradeChart = { bind: bind, timeline: timeline, pricesFrom: pricesFrom };
})();

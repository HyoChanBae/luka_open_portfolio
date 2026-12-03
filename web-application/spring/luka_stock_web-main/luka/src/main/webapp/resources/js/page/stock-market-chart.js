(function () {
  "use strict";
  window.QuietAlpha = window.QuietAlpha || {};
  var libraryPromise, histories = new Map();

  function loadLibrary(path) {
    if (!path) return Promise.resolve(false);
    if (window.TradingView && typeof window.TradingView.widget === "function") return Promise.resolve(true);
    if (!libraryPromise) {
      libraryPromise = new Promise(function (resolve) {
        var script = document.createElement("script");
        script.src = path + "charting_library.standalone.js";
        script.onload = function () { resolve(Boolean(window.TradingView && typeof window.TradingView.widget === "function")); };
        script.onerror = function () { script.remove(); resolve(false); };
        document.head.appendChild(script);
      });
      libraryPromise.then(function (loaded) { if (!loaded) libraryPromise = null; });
    }
    return libraryPromise;
  }

  function rangeMonths(range) {
    var match = /^(\d+)M$/.exec(range);
    return match ? Number(match[1]) : 12;
  }

  function priceBars(prices) {
    var daily = new Map();
    (prices || []).forEach(function (p) {
      var date = String(p.date || ""), time = Date.parse(date + "T00:00:00Z"), close = Number(p.close);
      if (!/^\d{4}-\d{2}-\d{2}$/.test(date) || !Number.isFinite(time) || new Date(time).toISOString().slice(0, 10) !== date || !Number.isFinite(close) || close <= 0) return;
      var candle = [p.open, p.high, p.low].every(function (v) { return v != null && Number.isFinite(Number(v)) && Number(v) > 0; })
        && Number(p.high) >= Math.max(Number(p.open), close) && Number(p.low) <= Math.min(Number(p.open), close);
      var bar = {time:time, open:candle?Number(p.open):close, high:candle?Number(p.high):close, low:candle?Number(p.low):close, close:close, candle:candle};
      if (p.volume != null && Number.isFinite(Number(p.volume)) && Number(p.volume) >= 0) bar.volume = Number(p.volume);
      daily.set(time, bar);
    });
    return Array.from(daily.values()).sort(function (a, b) { return a.time - b.time; });
  }

  function drawCloseChart(host, bars, options, currency) {
    var last = bars[bars.length - 1], selected = bars;
    if (options.range !== "ALL") {
      var start = new Date(last.time), day = start.getUTCDate();
      start.setUTCDate(1);
      start.setUTCMonth(start.getUTCMonth() - rangeMonths(options.range));
      var lastDay = new Date(Date.UTC(start.getUTCFullYear(), start.getUTCMonth() + 1, 0)).getUTCDate();
      start.setUTCDate(Math.min(day, lastDay));
      selected = bars.filter(function (bar) { return bar.time >= start.getTime(); });
    }
    var first = selected[0];
    var min = selected.reduce(function (value, bar) { return Math.min(value, bar.close); }, Infinity);
    var max = selected.reduce(function (value, bar) { return Math.max(value, bar.close); }, -Infinity);
    var padding = Math.max((max - min) * .12, max * .02);
    var low = Math.max(0, min - padding), high = max + padding;
    var width = Math.max(300, host.clientWidth || 720), height = Math.max(240, host.clientHeight || 360);
    var left = 78, right = width - 18, top = 32, bottom = height - 36;
    function x(time) { return last.time === first.time ? (left + right) / 2 : left + (time - first.time) / (last.time - first.time) * (right - left); }
    function y(price) { return top + (high - price) / (high - low) * (bottom - top); }
    function date(time) { return new Date(time).toISOString().slice(0, 10); }
    function price(value) { return value.toLocaleString("ko-KR", {maximumFractionDigits:currency === "KRW" ? 0 : 4}); }
    function node(tag, attributes, label) {
      var element = document.createElementNS("http://www.w3.org/2000/svg", tag);
      Object.keys(attributes).forEach(function (name) { element.setAttribute(name, attributes[name]); });
      if (label != null) element.textContent = label;
      return element;
    }
    var latest = date(last.time) + " · 종가 " + price(last.close) + " " + currency;
    var svg = node("svg", {width:"100%", height:"100%", viewBox:"0 0 " + width + " " + height, role:"img",
      "aria-label":options.name + " 일별 종가, " + date(first.time) + "부터 " + latest});
    svg.appendChild(node("text", {x:left, y:17, fill:"#475569", "font-size":13}, latest));
    for (var i = 0; i <= 4; i++) {
      var value = low + (high - low) * i / 4, yy = y(value);
      svg.appendChild(node("line", {x1:left, x2:right, y1:yy, y2:yy, stroke:"#e2e8f0"}));
      svg.appendChild(node("text", {x:left - 8, y:yy + 4, "text-anchor":"end", fill:"#475569", "font-size":12}, price(value)));
    }
    var ticks = first === last ? [first] : [first, last];
    ticks.forEach(function (bar) {
      var anchor = first === last ? "middle" : bar === first ? "start" : "end";
      svg.appendChild(node("text", {x:x(bar.time), y:height - 12, "text-anchor":anchor, fill:"#475569", "font-size":12}, date(bar.time)));
    });
    var points = selected.map(function (bar) { return x(bar.time).toFixed(1) + "," + y(bar.close).toFixed(1); }).join(" ");
    svg.appendChild(node("polyline", {points:points, fill:"none", stroke:"#3182f6", "stroke-width":2}));
    svg.appendChild(node("circle", {cx:x(last.time), cy:y(last.close), r:4, fill:"#3182f6"}));
    host.appendChild(svg);
    return svg;
  }

  function datafeed(bars, options) {
    var resolutions = ["1D", "1W", "1M"], domestic = options.market === "DOMESTIC" || /^KRX:/.test(options.symbol);
    var exchange = domestic ? "KRX" : (options.symbol.indexOf(":") >= 0 ? options.symbol.split(":")[0] : "US");
    return {
      onReady:function (done) { setTimeout(function () { done({supported_resolutions:resolutions}); }, 0); },
      searchSymbols:function (input, exchange, type, done) { setTimeout(function () { done([]); }, 0); },
      resolveSymbol:function (symbol, done) {
        setTimeout(function () { done({name:options.symbol, ticker:options.symbol, description:options.name,
          type:"stock", session:domestic?"0900-1530":"0930-1600", timezone:domestic?"Asia/Seoul":"America/New_York", exchange:exchange, listed_exchange:exchange,
          minmov:1, pricescale:domestic?1:10000, currency_code:options.currency, has_intraday:false, has_daily:true,
          daily_multipliers:["1"], has_weekly_and_monthly:false, supported_resolutions:resolutions,
          volume_precision:0, data_status:"endofday", format:"price"}); }, 0);
      },
      getBars:function (symbol, resolution, period, done) {
        // Daily timestamps use UTC midnight; the library builds weekly/monthly candles.
        var previous = bars.filter(function (bar) { return bar.time < period.to * 1000; });
        var first = previous.findIndex(function (bar) { return bar.time >= period.from * 1000; });
        if (first < 0) first = previous.length;
        first = Math.min(first, Math.max(0, previous.length - (period.countBack || 0)));
        var result = previous.slice(first).map(function (bar) {
          var copy = Object.assign({}, bar); delete copy.candle; return copy;
        });
        setTimeout(function () { done(result, {noData:result.length === 0}); }, 0);
      },
      subscribeBars:function () {}, unsubscribeBars:function () {}
    };
  }

  function loadHistory(options) {
    var market = options.market || (/^KRX:/.test(options.symbol) ? "DOMESTIC" : "OVERSEAS");
    var from = "1970-01-02";
    if (options.range !== "ALL") {
      var months = rangeMonths(options.range);
      var start = new Date();
      start.setUTCDate(1);
      start.setUTCMonth(start.getUTCMonth() - Math.max(12, months + 6));
      from = start.toISOString().slice(0, 10);
    }
    var prefix = options.historyUrl + "|" + market + "|" + options.symbol + "|", key = prefix + from;
    var entry = histories.get(key);
    if (entry && entry.until > Date.now()) return entry.promise;
    // A cached wider period also satisfies shorter range selections.
    var wider = Array.from(histories.values()).find(function (item) { return item.prefix === prefix && item.from <= from && item.until > Date.now(); });
    if (wider) return wider.promise;
    var promise = (async function () {
      var response = await fetch(options.historyUrl + "?symbol=" + encodeURIComponent(options.symbol.replace(/^KRX:/, "")) + "&market=" + market + "&from=" + from);
      var history = await response.json();
      if (!response.ok || !Array.isArray(history.prices)) throw new Error(history.message || "일별 시세를 불러오지 못했습니다.");
      if (market === "DOMESTIC" && history.currency !== "KRW") throw new Error("국내 종목의 원화 시세를 확인하지 못했습니다.");
      if (market === "OVERSEAS" && history.currency !== "USD") throw new Error("미국 종목의 달러 시세를 확인하지 못했습니다.");
      return history;
    })();
    if (histories.size >= 32) histories.clear();
    histories.set(key, {promise:promise, prefix:prefix, from:from, until:Date.now() + 900000});
    promise.catch(function () { if (histories.get(key)?.promise === promise) histories.delete(key); });
    return promise;
  }

  function mount(host, options) {
    var closed = false, renderer = null;
    var timer = setTimeout(function () { if (!closed && options.onProgress) options.onProgress("과거 시세를 조회하는 중입니다. 조회 기간이 길면 시간이 걸릴 수 있습니다."); }, 30000);
    var ready = (async function () {
      try {
        var results = await Promise.all([loadHistory(options), loadLibrary(options.libraryPath)]);
        if (closed) return;
        var history = results[0], bars = priceBars(history.prices);
        if (!bars.length) throw new Error("이 종목의 일별 시세가 없습니다.");
        function reportReady(detail) {
          clearTimeout(timer);
          if (!closed) options.onReady((history.source || "한국투자증권 Open API") + " · " + history.currency + " · " + detail + " (지연 가능)");
        }
        if (!results[1]) {
          renderer = drawCloseChart(host, bars, options, history.currency);
          reportReady("일별 종가");
          return;
        }
        var candles = bars.every(function (bar) { return bar.candle; });
        var disabled = ["header_symbol_search", "header_compare", "header_saveload", "use_localstorage_for_settings"];
        if (!candles) disabled.push("header_chart_type");
        renderer = new window.TradingView.widget({container:host, library_path:options.libraryPath,
          symbol:options.symbol, interval:options.range === "ALL" || options.range === "60M" ? "1W" : "1D",
          timeframe:options.range === "ALL" ? {from:bars[0].time/1000, to:bars[bars.length-1].time/1000+86400} : options.range,
          datafeed:datafeed(bars, {symbol:options.symbol, name:options.name, market:options.market, currency:history.currency}),
          locale:"ko", timezone:"Asia/Seoul", autosize:true, theme:"Light", disabled_features:disabled,
          enabled_features:["iframe_loading_compatibility_mode"],
          overrides:{"mainSeriesProperties.style":2}});
        renderer.onChartReady(function () { reportReady(candles ? "일별 시세" : "일별 종가"); });
      } catch (error) { clearTimeout(timer); if (!closed) options.onError(error.message || "차트를 불러오지 못했습니다."); }
    })();
    return {ready:ready, destroy:function () { closed = true; clearTimeout(timer); if (renderer) { renderer.remove(); renderer = null; } }};
  }

  window.QuietAlpha.StockMarketChart = {mount:mount, priceBars:priceBars, datafeed:datafeed};
})();

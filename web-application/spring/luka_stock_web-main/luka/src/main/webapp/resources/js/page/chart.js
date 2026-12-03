(function () {
  "use strict";
  window.QuietAlpha = window.QuietAlpha || {};
  function init() {
    var host = document.getElementById("tv_chart_container"), form = document.getElementById("kis-chart-form");
    if (!host || !form || form.dataset.bound) return;
    form.dataset.bound = "true";
    var input = document.getElementById("kis-chart-symbol"), range = document.getElementById("kis-chart-range");
    var status = document.getElementById("kis-chart-status"), mounted = null, generation = 0;
    function show() {
      var symbol = input.value.trim().toUpperCase(), domestic = symbol.match(/^(?:(?:KRX|KOSPI|KOSDAQ):)?A?(\d{6})(?:\.K[QS])?$/);
      if (domestic) symbol = "KRX:" + domestic[1];
      else if (!/^(?:(?:NASDAQ|NYSE|AMEX|NYSEARCA):)?[A-Z][A-Z0-9.\/-]{0,14}$/.test(symbol)) {
        status.textContent = "국내 6자리 종목코드 또는 미국 티커를 입력해 주세요. 예: 005930, NASDAQ:AAPL";
        return;
      }
      input.value = symbol;
      var current = ++generation;
      if (mounted) mounted.destroy();
      host.replaceChildren();
      status.textContent = "한국투자증권 일별 시세를 불러오는 중입니다.";
      mounted = window.QuietAlpha.StockMarketChart.mount(host, {
        symbol:symbol, name:symbol, market:domestic?"DOMESTIC":"OVERSEAS", range:range.value,
        historyUrl:host.dataset.historyUrl, libraryPath:host.dataset.libraryPath,
        onReady:function (message) { if (current === generation) status.textContent = message; },
        onProgress:function (message) { if (current === generation) status.textContent = message; },
        onError:function (message) { if (current === generation) status.textContent = message + " 종목코드를 확인하고 다시 조회해 주세요."; }
      });
    }
    form.addEventListener("submit", function (event) { event.preventDefault(); show(); });
    range.addEventListener("change", show);
    show();
  }
  window.QuietAlpha.Chart = {init:init};
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();

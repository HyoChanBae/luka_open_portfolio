(function () {
  "use strict";

  function number(value) {
    if (value == null || typeof value === "boolean" || String(value).trim() === "") return null;
    var parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }

  function savedTime(text) {
    var match = /^(\d{4})-(\d{2})-(\d{2}) (\d{2}):(\d{2})$/.exec(text);
    if (!match) return NaN;
    var year = Number(match[1]), month = Number(match[2]), day = Number(match[3]);
    var hour = Number(match[4]), minute = Number(match[5]);
    var date = new Date(Date.UTC(year, month - 1, day, hour, minute));
    if (date.getUTCFullYear() !== year || date.getUTCMonth() !== month - 1 || date.getUTCDate() !== day ||
        date.getUTCHours() !== hour || date.getUTCMinutes() !== minute) return NaN;
    return date.getTime() - 9 * 60 * 60 * 1000;
  }

  // Stored profitRate already represents profit / cost at each snapshot. It is not a daily return.
  function points(rows) {
    return rows.filter(function (row) { return row && row.accountDiv === "REAL"; }).map(function (row) {
      var date = String(row.snapshotAt || "");
      return {
        time: savedTime(date), date: date, value: number(row.profitRate),
        id: number(row.snapshotId) || 0, fallback: number(row.costFallbackCount) || 0
      };
    }).filter(function (point) { return Number.isFinite(point.time) && point.value !== null; })
      .sort(function (a, b) { return a.time - b.time || a.id - b.id; });
  }

  function create(root) {
    var active = false, generation = 0, aborter;
    var summary = null, series = [], snapshotRows = [];
    var summaryState = "idle", snapshotState = "idle", drawdown = 0;
    var history = window.QuietAlpha.LongInvestmentHistory
      ? window.QuietAlpha.LongInvestmentHistory.create(root, {retry: refresh}) : null;
    var source = "투자 기록 · 실제 계좌 전체 기준";
    function el(id) { return root.querySelector("#lt-" + id); }
    function text(id, value) { var node = el(id); if (node) node.textContent = value; }
    function value(id, amount) { var node = el(id); if (node) node.value = amount === null ? "—" : formatted(amount); }
    function formatted(amount) { return amount.toLocaleString("ko-KR", {maximumFractionDigits: 0}); }
    function won(amount) { return amount === null ? "—" : formatted(amount) + "원"; }
    function signed(amount, currency) {
      if (amount === null) return "—";
      var rounded = Number(amount.toFixed(currency ? 0 : 2));
      return (rounded > 0 ? "+" : "") + (currency ? won(rounded) : rounded.toFixed(2) + "%");
    }
    function tone(id, amount, base) {
      var node = el(id);
      if (node) node.className = base + (amount > 0 ? " up" : amount < 0 ? " down" : "");
    }
    function field(key) { return summary ? number(summary[key]) : null; }
    function paragraphs(id, contents) {
      var node = el(id);
      if (!node) return;
      node.replaceChildren();
      contents.forEach(function (content) {
        var p = document.createElement("p"); p.textContent = content; node.appendChild(p);
      });
    }
    var cashInput = el("cash"), principalInput = el("principal");
    var cashReadOnly = cashInput && cashInput.readOnly, principalReadOnly = principalInput && principalInput.readOnly;

    function svgNode(tag, attrs, content) {
      var node = document.createElementNS("http://www.w3.org/2000/svg", tag);
      Object.keys(attrs).forEach(function (key) { node.setAttribute(key, attrs[key]); });
      if (content != null) node.textContent = content;
      return node;
    }

    function renderChart() {
      var svg = el("spark"), empty = el("snapshot-empty");
      if (svg) {
        svg.replaceChildren();
        svg.removeAttribute("aria-hidden");
        svg.setAttribute("role", "img");
        svg.setAttribute("aria-label", "실제 계좌 스냅샷 수익률");
        if (series.length) svg.removeAttribute("hidden");
        else svg.setAttribute("hidden", "");
      }
      if (empty) empty.hidden = !!series.length;
      text("return-title", "누적 수익률 (스냅샷)");
      if (!series.length) {
        ["return-hero", "high", "low"].forEach(function (id) { text(id, "—"); });
        tone("return-hero", null, "lt-hero"); tone("high", null, ""); tone("low", null, "");
        var message = snapshotState === "loading" ? "스냅샷을 불러오는 중…" :
          snapshotState === "error" ? "스냅샷을 불러오지 못했습니다. 새로고침으로 다시 시도해 주세요." :
            snapshotRows.length ? "수익률을 계산할 수 있는 실제 계좌 스냅샷이 없습니다." : "저장된 실제 계좌 스냅샷이 없습니다.";
        text("snapshot-empty", message);
        text("snapshot-dates", "");
        text("snapshot-note", "투자 기록에서 스냅샷을 저장하면 수익률이 표시됩니다.");
        return;
      }
      var first = series[0], latest = series[series.length - 1];
      var minimum = Math.min.apply(null, series.map(function (p) { return p.value; }));
      var maximum = Math.max.apply(null, series.map(function (p) { return p.value; }));
      text("return-hero", signed(latest.value, false)); tone("return-hero", latest.value, "lt-hero");
      text("high", signed(maximum, false)); tone("high", maximum, "");
      text("low", signed(minimum, false)); tone("low", minimum, "");
      text("snapshot-dates", first.date === latest.date ? latest.date + " (한국시간)" : first.date + " ~ " + latest.date + " (한국시간)");
      var missing = snapshotRows.filter(function (row) { return row && row.accountDiv === "REAL"; }).length - series.length;
      var note = "최근 유효 스냅샷 " + latest.date + " · 평가손익 ÷ 구매금액 × 100. 저장된 수익률을 시각별로 표시합니다.";
      if (missing > 0) note += " 수익률 또는 저장시각을 확인할 수 없는 " + missing + "개는 제외했습니다.";
      if (latest.fallback > 0) note += " 현재가 미확인 " + latest.fallback + "개는 평균단가 기준입니다.";
      text("snapshot-note", note);
      if (!svg) return;
      var padding = Math.max((maximum - minimum) * .15, Math.abs(maximum) * .02, Math.abs(minimum) * .02, .1);
      function x(p) { return first.time === latest.time ? 110 : 8 + (p.time - first.time) / (latest.time - first.time) * 204; }
      function y(p) { return 56 - (p.value - minimum + padding) / (maximum - minimum + padding * 2) * 48; }
      var color = latest.value > 0 ? "#16a34a" : latest.value < 0 ? "#ef4444" : "#64748b";
      svg.setAttribute("aria-label", "실제 계좌 스냅샷 수익률 " + series.length + "개, " + first.date + "부터 " + latest.date + "까지, 최근 " + signed(latest.value, false));
      if (series.length > 1) {
        svg.appendChild(svgNode("path", {
          d: series.map(function (p, index) { return (index ? "L" : "M") + x(p).toFixed(2) + "," + y(p).toFixed(2); }).join(" "),
          fill: "none", stroke: color, "stroke-width": 2.5, "stroke-linejoin": "round"
        }));
      }
      series.forEach(function (point) {
        var label = point.date + " · " + signed(point.value, false);
        var dot = svgNode("circle", {cx: x(point), cy: y(point), r: 3, fill: color, tabindex: "0", role: "img", "aria-label": label});
        dot.appendChild(svgNode("title", {}, label));
        svg.appendChild(dot);
      });
    }

    function render(nextDrawdown) {
      if (number(nextDrawdown) !== null) drawdown = Math.max(0, Math.min(100, number(nextDrawdown)));
      if (!active) return;
      if (cashInput) cashInput.readOnly = true;
      if (principalInput) principalInput.readOnly = true;
      var plan = field("plannedAmountKrw"), purchase = field("purchaseAmountKrw"), cash = field("remainingPlanKrw");
      var market = field("marketValueKrw"), profit = field("profitKrw"), rate = field("profitRate");
      var weight = plan !== null && plan > 0 && purchase !== null && purchase >= 0 && cash !== null && cash >= 0 && cash <= plan ? cash / plan * 100 : null;
      var avoided = cash === null ? null : Math.max(cash, 0) * drawdown / 100;
      value("cash", cash); value("principal", plan);
      text("market", won(market)); text("profit", signed(profit, true)); text("return", signed(rate, false));
      tone("profit", profit, "lt-gain"); tone("return", rate, "lt-gain lt-rate");
      text("avoided", signed(avoided, true)); tone("avoided", avoided, "lt-gain");
      text("weight", weight === null ? "—" : weight.toFixed(1) + "%");
      var donut = el("donut");
      if (donut) {
        donut.classList.toggle("is-unknown", weight === null);
        if (weight === null) donut.style.removeProperty("--p");
        else donut.style.setProperty("--p", String(weight));
        donut.setAttribute("aria-label", weight === null ? "현금 비중 계산 불가" : "계획금액 중 남은 현금 " + weight.toFixed(1) + "%");
      }
      text("cash-legend", won(cash) + (weight === null ? "" : " (" + weight.toFixed(1) + "%)"));
      text("stock-legend", won(purchase) + (weight === null ? "" : " (" + (100 - weight).toFixed(1) + "%)"));
      var cashNote = "남은 계획금액 = 계획금액 − 전체 구매금액. 현금 비중 = 남은 계획금액 ÷ 계획금액.";
      if (cash !== null && cash < 0) cashNote = "계획금액 초과: 구매금액이 계획금액보다 " + won(-cash) + " 많습니다. 현금 비중은 표시하지 않습니다.";
      else if (plan === null) cashNote = "등록된 계획금액을 확인할 수 없어 현금 비중을 계산하지 않습니다.";
      else if (plan <= 0) cashNote = "계획금액이 0원 이하이므로 현금 비중을 계산하지 않습니다.";
      else if (weight === null) cashNote = "구매금액 또는 남은 계획금액을 확인할 수 없어 현금 비중을 계산하지 않습니다.";
      text("cash-note", cashNote);
      var loading = summaryState === "loading" || snapshotState === "loading";
      var errors = [];
      if (summaryState === "error") errors.push("계좌 요약 조회 실패");
      if (snapshotState === "error") errors.push("스냅샷 조회 실패");
      var status = loading ? "계좌 요약과 스냅샷을 불러오는 중…" : errors.length ? errors.join(" / ") : "저장된 계획금액과 보유 내역을 반영했습니다.";
      if (!loading && summaryState === "ready" && field("costFallbackCount") > 0) status += " · 현재가 미확인 " + field("costFallbackCount") + "개는 평균단가 기준";
      text("linked-status", status);
      var retry = el("linked-refresh");
      if (retry) { retry.disabled = loading; retry.textContent = errors.length ? "다시 시도" : "새로고침"; }
      renderChart();
      paragraphs("cash-copy", [
        source + ". 보유현금(남은 계획금액)은 " + won(cash) + ", 총 투자원금(계획금액)은 " + won(plan) + ", 전체 구매금액은 " + won(purchase) + "입니다.",
        cashNote,
        "가정 하락률 " + drawdown + "%를 남은 현금의 양수 금액에 적용한 예상 손실 회피액은 " + won(avoided) + "입니다. 이 가정값은 실제 수익률에 포함하지 않습니다."
      ]);
      var report = [
        source + ". 현재 평가금액은 " + won(market) + ", 평가손익은 " + signed(profit, true) + ", 구매금액 대비 수익률은 " + signed(rate, false) + "입니다.",
        "계획금액 " + won(plan) + " 중 구매금액은 " + won(purchase) + ", 남은 계획금액은 " + won(cash) + "입니다. 현금 비중은 " + (weight === null ? "계산할 수 없습니다." : weight.toFixed(1) + "%입니다.")
      ];
      if (field("costFallbackCount") > 0) report.push("현재가 미확인 " + field("costFallbackCount") + "개 종목은 투자 기록과 동일하게 구매가로 평가했습니다.");
      report.push(series.length ? "스냅샷 수익률은 저장 시점의 평가손익을 구매금액으로 나눈 값이며, 기간별 수익률을 더하거나 곱하지 않습니다. 최근 유효 스냅샷: " + series[series.length - 1].date + ", " + signed(series[series.length - 1].value, false) + "." : "표시할 실제 계좌 스냅샷 수익률이 없습니다.");
      paragraphs("report", report);
    }

    function url(attribute) {
      var path = root.getAttribute(attribute);
      if (!path) throw new Error("조회 주소 없음");
      return path + (path.indexOf("?") === -1 ? "?" : "&") + "div=REAL";
    }

    function refresh() {
      if (!active) return Promise.resolve();
      var request = ++generation;
      if (aborter) aborter.abort();
      aborter = new AbortController();
      var signal = aborter.signal;
      summary = null; series = []; snapshotRows = [];
      summaryState = "loading"; snapshotState = "loading"; render();
      if (history) history.update(snapshotRows, snapshotState);
      function load(attribute, consume, failed) {
        return Promise.resolve().then(function () { return fetch(url(attribute), {signal: signal}); })
          .then(function (response) { if (!response.ok) throw new Error("조회 실패"); return response.json(); })
          .then(function (data) {
            if (!active || request !== generation) return;
            consume(data); render();
          }).catch(function (error) {
            if (!active || request !== generation || error.name === "AbortError") return;
            failed(); render();
          });
      }
      return Promise.all([
        load("data-summary-url", function (data) {
          if (!data || Array.isArray(data) || typeof data !== "object" || !Object.prototype.hasOwnProperty.call(data, "plannedAmountKrw")) throw new Error("잘못된 계좌 요약");
          summary = data; summaryState = "ready";
        }, function () { summary = null; summaryState = "error"; }),
        load("data-snapshots-url", function (data) {
          if (!Array.isArray(data)) throw new Error("잘못된 스냅샷");
          snapshotRows = data; series = points(data); snapshotState = "ready";
          if (history) history.update(snapshotRows, snapshotState);
        }, function () {
          series = []; snapshotRows = []; snapshotState = "error";
          if (history) history.update(snapshotRows, snapshotState);
        })
      ]);
    }

    var refreshButton = el("linked-refresh");
    if (refreshButton) refreshButton.addEventListener("click", refresh);
    return {
      activate: function (nextDrawdown) {
        if (number(nextDrawdown) !== null) drawdown = Math.max(0, Math.min(100, number(nextDrawdown)));
        if (active) { render(); return Promise.resolve(); }
        active = true; return refresh();
      },
      deactivate: function () {
        active = false; generation++;
        if (history) history.close();
        if (aborter) aborter.abort();
        if (cashInput) cashInput.readOnly = cashReadOnly;
        if (principalInput) principalInput.readOnly = principalReadOnly;
        var donut = el("donut"); if (donut) donut.classList.remove("is-unknown");
        var svg = el("spark");
        if (svg) {
          svg.removeAttribute("hidden"); svg.removeAttribute("role"); svg.removeAttribute("aria-label");
          svg.setAttribute("aria-hidden", "true");
        }
      },
      render: render,
      refresh: refresh
    };
  }

  window.QuietAlpha = window.QuietAlpha || {};
  window.QuietAlpha.LongInvestmentPortfolio = {create: create, points: points};
})();

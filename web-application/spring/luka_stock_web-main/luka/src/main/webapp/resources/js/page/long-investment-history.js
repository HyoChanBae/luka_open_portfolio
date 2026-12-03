(function () {
  "use strict";

  var metrics = {
    cash: {title: "보유현금(남은 계획금액)", label: "남은 계획금액", decimals: 0, unit: "원", formula: "저장 당시 계획금액에서 전체 구매금액을 뺀 금액입니다."},
    plan: {title: "총 투자원금(계획금액)", label: "계획금액", decimals: 0, unit: "원", formula: "각 스냅샷에 함께 저장된 실제계좌 전체 계획금액입니다."},
    weight: {title: "현금 비중", label: "현금 비중", decimals: 1, unit: "%", formula: "저장 당시 남은 계획금액 ÷ 계획금액 × 100입니다. 계획금액이 없거나 초과 투자한 시점은 비중을 표시하지 않습니다."},
    return: {title: "누적 수익률", label: "수익률", decimals: 2, unit: "%", formula: "저장 당시 평가손익 ÷ 구매금액 × 100입니다. 누적액은 저장 당시 보유 종목의 평가손익(평가금액 − 구매금액)입니다. 스냅샷별 수익률·손익금액을 합산하거나 복리로 계산하지 않습니다."},
    profit: {title: "누적 손익금액", label: "누적 손익금액", decimals: 0, unit: "원"}
  };

  function number(value) {
    if ((typeof value !== "number" && typeof value !== "string") || String(value).trim() === "") return null;
    var result = Number(value);
    return Number.isFinite(result) ? result : null;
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

  function snapshotValue(row, metric) {
    var plan = number(row.principalKrw), cost = number(row.totalCostKrw), rate = number(row.profitRate);
    if (metric === "return") return {value: rate, reason: rate === null ? "수익률 기록 없음" : ""};
    if (metric === "profit") {
      var profit = number(row.profitKrw);
      return {value: profit, reason: profit === null ? "손익금액 기록 없음" : ""};
    }
    if (plan === null || plan < 0) return {value: null, reason: plan === null ? "계획금액 기록 없음" : "계획금액 확인 필요"};
    if (metric === "plan") return {value: plan, reason: ""};
    if (cost === null || cost < 0) return {value: null, reason: cost === null ? "구매금액 기록 없음" : "구매금액 확인 필요"};
    var cash = plan - cost;
    if (metric === "cash") return {value: cash, reason: cash < 0 ? "계획금액 초과" : ""};
    if (plan <= 0) return {value: null, reason: "계획금액이 0원"};
    if (cash < 0 || cash > plan) return {value: null, reason: "계획금액 초과"};
    return {value: cash / plan * 100, reason: ""};
  }

  function buildHistory(snapshots, metric) {
    var config = metrics[metric];
    if (!config) return null;
    var rows = (Array.isArray(snapshots) ? snapshots : []).filter(function (row) {
      return row && row.accountDiv === "REAL";
    }).map(function (row, index) {
      var result = snapshotValue(row, metric), date = String(row.snapshotAt || "");
      return {
        date: date, time: savedTime(date), id: number(row.snapshotId) || 0, order: index,
        value: result.value, reason: result.reason, change: null,
        rate: number(row.profitRate), profit: number(row.profitKrw),
        fallback: Math.max(0, number(row.costFallbackCount) || 0)
      };
    }).sort(function (a, b) {
      var aTime = Number.isFinite(a.time) ? a.time : -Infinity;
      var bTime = Number.isFinite(b.time) ? b.time : -Infinity;
      return (aTime === bTime ? 0 : aTime - bTime) || a.id - b.id || a.order - b.order;
    });
    rows.forEach(function (row, index) {
      var previous = rows[index - 1];
      if (previous && Number.isFinite(row.time) && Number.isFinite(previous.time) && row.value !== null && previous.value !== null) {
        row.change = row.value - previous.value;
      }
    });
    return {metric: metric, config: config, rows: rows, points: rows.filter(function (row) {
      return Number.isFinite(row.time) && row.value !== null;
    })};
  }

  function rounded(value, decimals) {
    var result = Number(value.toFixed(decimals));
    return Object.is(result, -0) ? 0 : result;
  }

  function format(value, config, change) {
    if (value === null) return "—";
    var amount = rounded(value, config.decimals);
    var sign = (change || config === metrics.return || config === metrics.profit) && amount > 0 ? "+" : "";
    return sign + amount.toLocaleString("ko-KR", {
      minimumFractionDigits: config.unit === "%" ? config.decimals : 0,
      maximumFractionDigits: config.decimals
    }) + (change && config.unit === "%" ? "%p" : config.unit);
  }

  function create(root, options) {
    options = options || {};
    var rows = [], state = "idle", metric = "cash", chartChoice = "rate", opened = false, opener = null, priorOverflow = "";
    function el(name) { return root.querySelector("#lt-history-" + name); }
    var dialog = el("dialog"), panel = el("panel"), closeButton = el("close"), retryButton = el("retry");
    var chartControls = el("chart-controls"), rateButton = el("chart-rate"), profitButton = el("chart-profit"), profitHeader = el("profit-header");
    function text(name, value) { var node = el(name); if (node) node.textContent = value; }
    function node(tag, content, className) {
      var result = document.createElement(tag);
      if (content != null) result.textContent = content;
      if (className) result.className = className;
      return result;
    }
    function svgNode(tag, attrs, content) {
      var result = document.createElementNS("http://www.w3.org/2000/svg", tag);
      Object.keys(attrs).forEach(function (name) { result.setAttribute(name, attrs[name]); });
      if (content != null) result.textContent = content;
      return result;
    }
    function emptyRow(message) {
      var body = el("body");
      if (!body) return;
      body.replaceChildren();
      var tr = node("tr"), td = node("td", message, "lt-history-table-empty");
      td.colSpan = metric === "return" ? 4 : 3; tr.appendChild(td); body.appendChild(tr);
    }
    function hideChart(message) {
      var chart = el("chart"), empty = el("chart-empty");
      if (chart) { chart.replaceChildren(); chart.setAttribute("hidden", ""); }
      if (empty) { empty.hidden = false; empty.textContent = message; }
      text("point-readout", "");
    }
    function renderTable(history) {
      var body = el("body");
      if (!body) return;
      body.replaceChildren();
      history.rows.slice().reverse().forEach(function (row) {
        var tr = node("tr", null, "lt-history-row");
        var dateCell = node("td", Number.isFinite(row.time) ? row.date : "저장시각 미확인");
        var valueCell = node("td");
        var label = node("span", format(row.value, history.config, false));
        if (metric === "return" || metric === "cash") {
          var amount = row.value === null ? 0 : rounded(row.value, history.config.decimals);
          label.className = amount > 0 && metric === "return" ? "up" : amount < 0 ? "down" : "";
        }
        valueCell.appendChild(label);
        if (row.reason) valueCell.appendChild(node("small", row.reason, "lt-history-cell-note"));
        if (metric === "return" && row.fallback > 0) {
          valueCell.appendChild(node("small", "현재가 미확인 " + row.fallback + "개 평균단가 기준", "lt-history-cell-note"));
        }
        var change = row.change === null ? 0 : rounded(row.change, history.config.decimals);
        var changeCell = node("td", format(row.change, history.config, true), change > 0 ? "up" : change < 0 ? "down" : "");
        tr.appendChild(dateCell); tr.appendChild(valueCell);
        if (metric === "return") {
          var profit = row.profit === null ? 0 : rounded(row.profit, 0);
          var profitCell = node("td", format(row.profit, metrics.profit, false), profit > 0 ? "up" : profit < 0 ? "down" : "");
          tr.appendChild(profitCell);
        }
        tr.appendChild(changeCell); body.appendChild(tr);
      });
    }
    function renderChart(history) {
      var chart = el("chart"), empty = el("chart-empty"), points = history.points;
      if (!chart) return;
      chart.replaceChildren();
      if (!points.length) { hideChart("이 항목을 차트로 표시할 수 있는 기록이 없습니다."); return; }
      chart.removeAttribute("hidden");
      if (empty) empty.hidden = true;
      var minimum = points.reduce(function (value, point) { return Math.min(value, point.value); }, Infinity);
      var maximum = points.reduce(function (value, point) { return Math.max(value, point.value); }, -Infinity);
      var padding = Math.max((maximum - minimum) * .12, Math.abs(maximum) * .02, Math.abs(minimum) * .02, history.config.unit === "원" ? 2 : .1);
      var lower = minimum - padding, upper = maximum + padding;
      if (history.metric === "weight") { lower = Math.max(0, lower); upper = Math.min(100, upper); }
      var left = 100, right = 620, top = 30, bottom = 270;
      var first = points[0], last = points[points.length - 1];
      function x(point) { return first.time === last.time ? (left + right) / 2 : left + (point.time - first.time) / (last.time - first.time) * (right - left); }
      function y(value) { return bottom - (value - lower) / (upper - lower || 1) * (bottom - top); }
      chart.setAttribute("aria-label", history.config.title + " 이력 " + points.length + "개, " + first.date + "부터 " + last.date + "까지");
      chart.appendChild(svgNode("text", {x: left, y: 16, fill: "#64748b", "font-size": 12}, "단위: " + history.config.unit));
      for (var i = 0; i <= 4; i++) {
        var value = lower + (upper - lower) * i / 4, position = y(value);
        chart.appendChild(svgNode("line", {x1: left, y1: position, x2: right, y2: position, stroke: "#e2e8f0", "stroke-width": 1}));
        chart.appendChild(svgNode("text", {x: left - 10, y: position + 4, "text-anchor": "end", fill: "#64748b", "font-size": 12}, rounded(value, history.config.unit === "원" ? 0 : 2).toLocaleString("ko-KR", {maximumFractionDigits: 2})));
      }
      // Actual-time spacing can bunch many saves into a few pixels. Choose labels by visual distance.
      var ticks = [first], lastTick = first;
      points.forEach(function (point) {
        if (point.time !== last.time && x(point) - x(lastTick) >= 130 && x(last) - x(point) >= 130) {
          ticks.push(point); lastTick = point;
        }
      });
      if (last.time !== first.time) ticks.push(last);
      ticks.forEach(function (point) {
        var anchor = x(point) === left ? "start" : x(point) === right ? "end" : "middle";
        chart.appendChild(svgNode("text", {x: x(point), y: bottom + 23, "text-anchor": anchor, fill: "#64748b", "font-size": 12}, point.date.slice(0, 10)));
        chart.appendChild(svgNode("text", {x: x(point), y: bottom + 41, "text-anchor": anchor, fill: "#94a3b8", "font-size": 11}, point.date.slice(11)));
      });
      // Missing values interrupt the line rather than implying a known change across the gap.
      var segment = [];
      function flushSegment() {
        if (segment.length > 1) chart.appendChild(svgNode("path", {
          d: segment.map(function (point, index) { return (index ? "L" : "M") + x(point).toFixed(2) + "," + y(point.value).toFixed(2); }).join(" "),
          fill: "none", stroke: "#3478f6", "stroke-width": 2.5, "stroke-linejoin": "round", "stroke-linecap": "round"
        }));
        segment = [];
      }
      history.rows.forEach(function (row) {
        if (row.value === null || !Number.isFinite(row.time)) flushSegment();
        else segment.push(row);
      });
      flushSegment();
      function pointLabel(point) {
        return metric === "return" ? point.date + " · 수익률 " + format(point.rate, metrics.return, false) +
          " · 누적 손익금액 " + format(point.profit, metrics.profit, false) : point.date + " · " + format(point.value, history.config, false);
      }
      points.forEach(function (point) {
        var label = pointLabel(point);
        var dot = svgNode("circle", {cx: x(point), cy: y(point.value), r: point === last ? 4.5 : 3.5, fill: "#3478f6", tabindex: "0", role: "img", "aria-label": label});
        dot.addEventListener("focus", function () { text("point-readout", label + " (한국시간)"); });
        dot.addEventListener("pointerenter", function () { text("point-readout", label + " (한국시간)"); });
        dot.appendChild(svgNode("title", {}, label)); chart.appendChild(dot);
      });
      text("point-readout", pointLabel(last) + " (한국시간)");
    }

    function render() {
      if (!opened) return;
      var history = buildHistory(rows, metric), config = history.config;
      var chartHistory = metric === "return" && chartChoice === "profit" ? buildHistory(rows, "profit") : history;
      text("title", config.title + " 이력");
      text("description", "실제계좌 전체 · 스냅샷 저장 시점 기준. " + config.formula);
      text("value-header", config.label + " (" + config.unit + ")");
      text("change-header", metric === "return" ? "수익률 증감" : "직전 대비");
      text("count", "");
      if (profitHeader) profitHeader.hidden = metric !== "return";
      if (chartControls) chartControls.hidden = metric !== "return";
      if (rateButton) rateButton.setAttribute("aria-pressed", chartChoice === "rate" ? "true" : "false");
      if (profitButton) profitButton.setAttribute("aria-pressed", chartChoice === "profit" ? "true" : "false");
      if (panel) panel.setAttribute("aria-busy", state === "loading" ? "true" : "false");
      if (retryButton) { retryButton.hidden = state !== "error"; retryButton.disabled = state === "loading"; }
      if (state === "loading" || state === "idle") {
        text("status", "저장된 스냅샷 이력을 불러오는 중입니다.");
        emptyRow("이력을 불러오는 중입니다."); hideChart("이력을 불러오는 중입니다."); text("chart-note", ""); return;
      }
      if (state === "error") {
        text("status", "이력을 불러오지 못했습니다. 다시 시도해 주세요.");
        emptyRow("이력 조회 실패"); hideChart("이력을 불러오면 차트가 표시됩니다."); text("chart-note", ""); return;
      }
      if (!history.rows.length) {
        text("status", "저장된 실제계좌 스냅샷이 없습니다. 투자 기록에서 스냅샷을 저장해 주세요.");
        emptyRow("저장된 이력이 없습니다."); hideChart("저장된 이력이 없습니다."); text("chart-note", ""); return;
      }
      text("status", "표는 최근 저장순, 차트는 시간순입니다. 증감은 직전 스냅샷과 비교하며, 기록이 없으면 —로 표시합니다.");
      text("count", "스냅샷 " + history.rows.length.toLocaleString("ko-KR") + "개 · 차트 " + chartHistory.points.length.toLocaleString("ko-KR") + "개");
      renderTable(history); renderChart(chartHistory);
      var invalid = chartHistory.rows.length - chartHistory.points.length;
      var note = "한국시간 기준 · 점에 마우스를 올리거나 키보드로 선택하면 저장시각과 값을 확인할 수 있습니다.";
      if (chartHistory.points.length === 1) note = "유효한 기록이 1개이므로 점으로 표시합니다. " + note;
      if (invalid > 0) note += " 값 또는 저장시각이 없는 " + invalid + "개는 차트에서 제외했습니다. 누락 구간은 선으로 연결하지 않습니다.";
      text("chart-note", note);
    }

    function visible(node) { return node && node.isConnected && !node.hidden && node.getClientRects().length > 0; }
    function close() {
      if (!opened) return;
      opened = false;
      if (dialog) dialog.hidden = true;
      document.body.style.overflow = priorOverflow;
      if (visible(opener)) opener.focus();
      opener = null;
    }
    function open(nextMetric, trigger) {
      if (["cash", "plan", "weight", "return"].indexOf(nextMetric) === -1 || !dialog || !panel) return;
      metric = nextMetric; chartChoice = "rate";
      if (!opened) {
        priorOverflow = document.body.style.overflow;
        opener = trigger || document.activeElement;
        opened = true; dialog.hidden = false; document.body.style.overflow = "hidden";
      }
      render();
      if (closeButton) closeButton.focus(); else panel.focus();
    }
    if (closeButton) closeButton.addEventListener("click", close);
    if (rateButton) rateButton.addEventListener("click", function () {
      if (!opened || metric !== "return") return;
      chartChoice = "rate"; render();
    });
    if (profitButton) profitButton.addEventListener("click", function () {
      if (!opened || metric !== "return") return;
      chartChoice = "profit"; render();
    });
    if (retryButton) retryButton.addEventListener("click", function () {
      if (state === "loading") return;
      if (typeof options.retry === "function") options.retry();
    });
    if (dialog) {
      dialog.addEventListener("click", function (event) { if (event.target === dialog) close(); });
      dialog.addEventListener("keydown", function (event) {
        if (!opened) return;
        if (event.key === "Escape") { event.preventDefault(); close(); return; }
        if (event.key !== "Tab") return;
        var focusable = Array.from(panel.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')).filter(function (node) {
          return !node.disabled && visible(node);
        });
        var first = focusable[0], last = focusable[focusable.length - 1], current = document.activeElement;
        if (!first) { event.preventDefault(); panel.focus(); }
        else if (event.shiftKey && (current === first || current === panel || !panel.contains(current))) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && (current === last || !panel.contains(current))) { event.preventDefault(); first.focus(); }
      });
    }
    document.addEventListener("focusin", function (event) {
      if (opened && panel && !panel.contains(event.target)) panel.focus();
    });
    root.querySelectorAll("[data-lt-history]").forEach(function (button) {
      button.addEventListener("click", function () { open(button.getAttribute("data-lt-history"), button); });
    });
    return {
      update: function (snapshots, nextState) {
        rows = Array.isArray(snapshots) ? snapshots.slice() : [];
        state = ["idle", "loading", "ready", "error"].indexOf(nextState) === -1 ? "error" : nextState;
        render();
      },
      open: open,
      close: close
    };
  }

  window.QuietAlpha = window.QuietAlpha || {};
  window.QuietAlpha.LongInvestmentHistory = {create: create, buildHistory: buildHistory};
})();

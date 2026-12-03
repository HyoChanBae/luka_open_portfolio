(function () {
  "use strict";
  function points(rows, div) {
    return rows.filter(function (row) { return row.accountDiv === div; }).map(function (row) {
      var text = String(row.snapshotAt || "");
      var time = /^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$/.test(text) ? Date.parse(text.replace(" ", "T") + ":00+09:00") : NaN;
      var value = row.totalValueKrw == null || row.totalValueKrw === "" ? NaN : Number(row.totalValueKrw);
      return {time: time, value: value, date: text, id: Number(row.snapshotId), count: row.holdingCount};
    }).filter(function (point) { return Number.isFinite(point.time) && Number.isFinite(point.value) && point.value >= 0; })
      .sort(function (a, b) { return a.time - b.time || a.id - b.id; });
  }
  window.QuietAlpha = window.QuietAlpha || {};
  QuietAlpha.DashboardPortfolio = {points: points};
  var app = document.getElementById("dashboard-portfolio");
  if (!app) return;
  function el(id) { return document.getElementById("portfolio-" + id); }
  function won(value) { return value.toLocaleString("ko-KR", {maximumFractionDigits: 0}) + "원"; }
  function svgNode(tag, attrs, text) {
    var node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.keys(attrs).forEach(function (key) { node.setAttribute(key, attrs[key]); });
    if (text != null) node.textContent = text;
    return node;
  }
  function chart(data) {
    var host = el("chart"); host.replaceChildren();
    var svg = svgNode("svg", {viewBox: "0 0 900 230", role: "group", "aria-label": "저장 시각별 포트폴리오 평가금액"});
    var min = Math.min.apply(null, data.map(function (p) { return p.value; }));
    var max = Math.max.apply(null, data.map(function (p) { return p.value; }));
    var margin = Math.max((max - min) * .15, max * .02, 1);
    var from = data[0].time, to = data[data.length - 1].time;
    function x(p) { return from === to ? 450 : 35 + (p.time - from) / (to - from) * 830; }
    function y(p) { return 175 - (p.value - min + margin) / (max - min + 2 * margin) * 150; }
    svg.appendChild(svgNode("path", {d: data.map(function (p, i) {return (i ? "L" : "M") + x(p) + "," + y(p);}).join(" "), fill: "none", stroke: "#3182f6", "stroke-width": 3}));
    var guide = svgNode("line", {y1: 15, y2: 185, class: "portfolio-hover-guide", visibility: "hidden"});
    svg.appendChild(guide);
    var tooltip = document.createElement("div"); tooltip.className = "portfolio-tooltip";
    tooltip.id = "portfolio-tooltip"; tooltip.setAttribute("role", "tooltip"); tooltip.hidden = true;
    function tooltipText(tag, className, text) {
      var node = document.createElement(tag); node.className = className; node.textContent = text; tooltip.appendChild(node);
    }
    var activePoint;
    function hide() {
      tooltip.hidden = true; guide.setAttribute("visibility", "hidden");
      if (activePoint) { activePoint.setAttribute("r", 5); activePoint.classList.remove("is-active"); }
      activePoint = null;
    }
    var labelBoxes = [];
    data.forEach(function (p) {
      var point = svgNode("circle", {cx: x(p), cy: y(p), r: 5, fill: "#3182f6", tabindex: "0", role: "img", "aria-label": p.date + " · " + won(p.value), "aria-describedby": tooltip.id});
      function show() {
        hide(); activePoint = point; point.setAttribute("r", 7); point.classList.add("is-active");
        guide.setAttribute("x1", x(p)); guide.setAttribute("x2", x(p)); guide.setAttribute("visibility", "visible");
        tooltip.replaceChildren();
        tooltipText("span", "portfolio-tooltip-date", p.date.slice(0, 10).replace(/-/g, ".") + "  ·  " + p.date.slice(11));
        tooltipText("span", "portfolio-tooltip-label", div === "REAL" ? "실제 계좌 평가금액" : "가상 계좌 평가금액");
        tooltipText("strong", "portfolio-tooltip-value", won(p.value));
        tooltip.hidden = false;
        var bounds = host.getBoundingClientRect(), dot = point.getBoundingClientRect();
        var centerX = dot.left + dot.width / 2 - bounds.left, centerY = dot.top + dot.height / 2 - bounds.top;
        var width = tooltip.offsetWidth, height = tooltip.offsetHeight;
        tooltip.style.left = Math.max(8, Math.min(centerX - width / 2, bounds.width - width - 8)) + "px";
        var top = centerY - height - 16;
        if (top < 8) top = centerY + 18;
        tooltip.style.top = Math.max(8, Math.min(top, bounds.height - height - 8)) + "px";
      }
      point.addEventListener("mouseenter", show); point.addEventListener("focus", show);
      point.addEventListener("mouseleave", hide); point.addEventListener("blur", hide);
      point.addEventListener("click", show);
      point.addEventListener("keydown", function (event) { if (event.key === "Escape") hide(); });
      svg.appendChild(point);
      var text = Math.trunc(p.value / 10000).toLocaleString("ko-KR");
      var labelWidth = text.length * 7 + 12, position;
      // Spread nearby labels into separate rows while retaining a link to each dot.
      var candidatesY = [y(p) - 15, y(p) + 25, y(p) - 37, y(p) + 47, 18, 40, 62, 84, 106, 128, 150, 172];
      for (var shift = 0; shift < 900 && !position; shift += 55) {
        for (var side = 0; side < (shift ? 2 : 1) && !position; side++) {
          var left = Math.max(8, Math.min(x(p) - labelWidth / 2 + (side ? -shift : shift), 892 - labelWidth));
          for (var k = 0; k < candidatesY.length; k++) {
            var top = candidatesY[k] - 12;
            if (top < 3 || top > 175) continue;
            var box = {left: left, right: left + labelWidth, top: top, bottom: top + 18};
            if (!labelBoxes.some(function (other) { return box.left < other.right + 5 && box.right > other.left - 5 && box.top < other.bottom + 3 && box.bottom > other.top - 3; })) {
              position = box; break;
            }
          }
        }
      }
      position = position || {left: Math.max(8, x(p) - labelWidth / 2), top: 3};
      labelBoxes.push(position);
      var center = position.left + labelWidth / 2, baseline = position.top + 12;
      if (Math.abs(center - x(p)) > 8 || Math.abs(baseline - y(p)) > 24) {
        svg.appendChild(svgNode("line", {x1: x(p), y1: y(p), x2: center, y2: baseline + 2, class: "portfolio-value-link"}));
      }
      svg.appendChild(svgNode("text", {x: center, y: baseline, "text-anchor": "middle", class: "portfolio-point-value", "aria-hidden": "true"}, text));
    });
    var firstDate = data[0].date.slice(0, 10), lastDate = data[data.length - 1].date.slice(0, 10);
    var spacing = Math.max(110, 105 * 900 / (host.clientWidth || 900)), previousX = 35;
    function dateLabel(position, date, anchor) {
      svg.appendChild(svgNode("text", {x: position, y: 215, "text-anchor": anchor, fill: "#718096", "font-size": 13}, date));
    }
    dateLabel(x(data[0]), firstDate, from === to ? "middle" : "start");
    var shownDates = new Set([firstDate, lastDate]);
    data.slice(1, -1).forEach(function (p) {
      var date = p.date.slice(0, 10), position = x(p);
      if (shownDates.has(date)) return;
      if (position - previousX < spacing + (previousX === 35 ? 40 : 0) || 865 - position < spacing + 40) return;
      dateLabel(position, date, "middle"); previousX = position; shownDates.add(date);
    });
    if (firstDate !== lastDate) dateLabel(865, lastDate, "end");
    host.appendChild(svg);
    host.appendChild(tooltip);
  }
  function latestLabel(data) { el("saved-at").textContent = "최근 스냅샷 · " + data[data.length - 1].date; }
  var div = "REAL", generation = 0, controller;
  function clear(message) {
    ["amount", "count", "change", "holdings"].forEach(function (key) { el(key).textContent = "—"; });
    el("saved-at").textContent = message; el("chart").replaceChildren();
  }
  function load() {
    var current = ++generation;
    if (controller) controller.abort();
    controller = new AbortController();
    el("label").textContent = (div === "REAL" ? "실제" : "가상") + " 평가금액";
    el("toggle").textContent = div === "REAL" ? "가상" : "실제";
    el("toggle").setAttribute("aria-pressed", String(div === "SCENARIO"));
    clear("스냅샷을 불러오는 중…");
    fetch(app.getAttribute("data-snapshots-url") + "?div=" + div, {signal: controller.signal}).then(function (res) {
      if (!res.ok) throw new Error("조회 실패");
      return res.json();
    }).then(function (rows) {
      if (current !== generation) return;
      if (!Array.isArray(rows)) throw new Error("조회 실패");
      var data = points(rows, div);
      if (!data.length) { clear("저장된 " + (div === "REAL" ? "실제" : "가상") + " 계좌 스냅샷이 없습니다."); return; }
      var latest = data[data.length - 1], difference = latest.value - data[0].value;
      el("amount").textContent = won(latest.value); el("count").textContent = data.length + "개";
      el("holdings").textContent = latest.count == null ? "—" : latest.count + "개";
      el("change").textContent = (difference > 0 ? "+" : "") + won(difference);
      latestLabel(data); chart(data);
    }).catch(function (error) {
      if (current !== generation || error.name === "AbortError") return;
      clear("스냅샷을 불러오지 못했습니다.");
      var retry = document.createElement("button"); retry.type = "button"; retry.className = "btn"; retry.textContent = "다시 시도";
      retry.onclick = load; el("chart").appendChild(retry);
    });
  }
  el("toggle").onclick = function () { div = div === "REAL" ? "SCENARIO" : "REAL"; load(); };
  load();
})();

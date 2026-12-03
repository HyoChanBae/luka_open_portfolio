(function () {
  "use strict";
  var root = document.getElementById("macroCalendar");
  if (!root) return;

  var grid = document.getElementById("calendarGrid");
  var state = document.getElementById("calendarState");
  var monthLabel = document.getElementById("calendarMonth");
  var filterBox = document.getElementById("categoryFilters");
  var importance = document.getElementById("importanceFilter");
  var agendaTitle = document.getElementById("calendarAgendaTitle");
  var agendaCount = document.getElementById("calendarAgendaCount");
  var agendaList = document.getElementById("calendarAgendaList");
  var current = new Date();
  current = new Date(current.getFullYear(), current.getMonth(), 1);
  var events = [], selected = new Set(), categoriesInitialized = false, selectedDay = key(new Date());
  var seriesRequest = 0;
  var colors = ["#3182f6", "#00a878", "#8b5cf6", "#f59f00", "#e8590c", "#0ca678", "#d6336c", "#4c6ef5"];

  function pad(n) { return String(n).padStart(2, "0"); }
  function key(date) { return date.getFullYear() + "-" + pad(date.getMonth() + 1) + "-" + pad(date.getDate()); }
  function range() {
    var first = new Date(current.getFullYear(), current.getMonth(), 1);
    var start = new Date(first); start.setDate(1 - first.getDay()); start.setHours(0, 0, 0, 0);
    var end = new Date(start); end.setDate(start.getDate() + 42);
    return { start: start, end: end };
  }
  function showState(message) { state.textContent = message; state.hidden = false; }
  function hideState() { state.hidden = true; }
  function localDate(event) { return new Date(event.releaseAtUtc); }
  function colorFor(category, categories) { return colors[Math.max(0, categories.indexOf(category)) % colors.length]; }

  function load() {
    var r = range();
    monthLabel.textContent = current.getFullYear() + "년 " + (current.getMonth() + 1) + "월";
    showState("일정을 불러오는 중입니다.");
    var url = root.dataset.api + "?start=" + encodeURIComponent(r.start.toISOString()) + "&end=" + encodeURIComponent(r.end.toISOString());
    fetch(url, { headers: { "Accept": "application/json" } }).then(function (res) {
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    }).then(function (data) {
      events = Array.isArray(data) ? data : [];
      buildFilters(); render(); hideState();
    }).catch(function () {
      events = []; render(); showState("일정을 불러오지 못했습니다. DB 연결과 조회 권한을 확인해 주세요.");
    });
  }

  function buildFilters() {
    var counts = {};
    events.forEach(function (e) { var c = e.category || "기타"; counts[c] = (counts[c] || 0) + 1; });
    var cats = Object.keys(counts).sort();
    if (!categoriesInitialized) { cats.forEach(function (c) { selected.add(c); }); categoriesInitialized = true; }
    else { cats.forEach(function (c) { if (![].some.call(filterBox.querySelectorAll("input"), function (i) { return i.value === c; })) selected.add(c); }); }
    filterBox.replaceChildren();
    if (!cats.length) { var empty = document.createElement("p"); empty.className = "small"; empty.textContent = "이 달의 지표가 없습니다."; filterBox.appendChild(empty); return; }
    cats.forEach(function (cat) {
      var label = document.createElement("label"); label.className = "category-check";
      var input = document.createElement("input"); input.type = "checkbox"; input.value = cat; input.checked = selected.has(cat);
      input.addEventListener("change", function () { input.checked ? selected.add(cat) : selected.delete(cat); render(); updateToggle(); });
      var dot = document.createElement("i"); dot.className = "importance-dot"; dot.style.background = colorFor(cat, cats);
      var name = document.createElement("span"); name.textContent = cat;
      var count = document.createElement("em"); count.textContent = counts[cat];
      label.append(input, dot, name, count); filterBox.appendChild(label);
    });
    updateToggle();
  }

  function visibleEvents() {
    var min = Number(importance.value || 0);
    return events.filter(function (e) { return selected.has(e.category || "기타") && Number(e.importance || 0) >= min; });
  }

  function render() {
    var r = range(), byDay = {}, filtered = visibleEvents();
    filtered.forEach(function (e) { var d = localDate(e); if (!isNaN(d)) (byDay[key(d)] ||= []).push(e); });
    grid.replaceChildren();
    var todayKey = key(new Date());
    for (var i = 0; i < 42; i++) {
      var date = new Date(r.start); date.setDate(r.start.getDate() + i);
      var cell = document.createElement("div"); cell.className = "calendar-day"; cell.tabIndex = 0; cell.setAttribute("role", "button");
      cell.setAttribute("aria-label", (date.getMonth() + 1) + "월 " + date.getDate() + "일 일정 보기");
      if (date.getMonth() !== current.getMonth()) cell.classList.add("outside");
      if (key(date) === todayKey) cell.classList.add("today");
      if (key(date) === selectedDay) cell.classList.add("selected");
      var number = document.createElement("span"); number.className = "calendar-date"; number.textContent = date.getDate(); cell.appendChild(number);
      var dayEvents = byDay[key(date)] || [];
      dayEvents.forEach(function (event) {
        var button = document.createElement("button"); button.type = "button"; button.className = "calendar-event";
        var dot = document.createElement("i"); dot.className = "importance-dot importance-" + Math.max(1, Math.min(3, event.importance || 1));
        var time = document.createElement("span"); time.className = "calendar-event-time"; time.textContent = localDate(event).toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit", hour12: false });
        var name = document.createElement("span"); name.className = "calendar-event-name"; name.textContent = event.indicatorName;
        button.title = event.indicatorName; button.append(dot, time, name); button.addEventListener("click", function (clickEvent) { clickEvent.stopPropagation(); if (window.matchMedia("(max-width: 680px)").matches) selectDay(key(localDate(event))); else openDetail(event); }); cell.appendChild(button);
      });
      (function (dayKey) {
        cell.addEventListener("click", function () { selectDay(dayKey); });
        cell.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); selectDay(dayKey); } });
      })(key(date));
      grid.appendChild(cell);
    }
    renderAgenda(byDay[selectedDay] || []);
  }

  function selectDay(dayKey) { selectedDay = dayKey; render(); }

  function renderAgenda(dayEvents) {
    var parts = selectedDay.split("-");
    agendaTitle.textContent = Number(parts[1]) + "월 " + Number(parts[2]) + "일 일정";
    agendaCount.textContent = dayEvents.length + "개";
    agendaList.replaceChildren();
    if (!dayEvents.length) {
      var empty = document.createElement("div"); empty.className = "calendar-agenda-empty"; empty.textContent = "등록된 지표 일정이 없습니다."; agendaList.appendChild(empty); return;
    }
    dayEvents.forEach(function (event) {
      var item = document.createElement("button"); item.type = "button"; item.className = "calendar-agenda-item";
      var time = document.createElement("span"); time.className = "calendar-agenda-time"; time.textContent = localDate(event).toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit", hour12: false });
      var dot = document.createElement("i"); dot.className = "importance-dot importance-" + Math.max(1, Math.min(3, event.importance || 1));
      var copy = document.createElement("span"); copy.className = "calendar-agenda-copy";
      var name = document.createElement("b"); name.textContent = event.indicatorName;
      var meta = document.createElement("small"); meta.textContent = (event.category || "기타") + (event.referencePeriod ? " · " + event.referencePeriod : "");
      var chevron = document.createElement("span"); chevron.className = "calendar-agenda-chevron"; chevron.textContent = "›";
      copy.append(name, meta); item.append(time, dot, copy, chevron); item.addEventListener("click", function () { openDetail(event); }); agendaList.appendChild(item);
    });
  }

  function addDetail(list, term, value) { var dt = document.createElement("dt"), dd = document.createElement("dd"); dt.textContent = term; dd.textContent = value || "-"; list.append(dt, dd); }
  function formatSeriesValue(value) {
    var abs = Math.abs(value);
    var digits = abs >= 1000 ? 1 : abs >= 10 ? 2 : 3;
    return value.toLocaleString("ko-KR", { maximumFractionDigits: digits });
  }

  function seriesLabel(point) {
    if (point.period) return point.period;
    if (!point.releasedAt) return "";
    var date = new Date(point.releasedAt);
    return isNaN(date) ? point.releasedAt : date.toLocaleDateString("ko-KR");
  }

  function drawSeries(body, note, latest, data, event) {
    body.replaceChildren();
    var points = (data && data.points) || [];
    if (!points.length) {
      latest.textContent = "";
      note.textContent = "O_API_FRED에 이 지표의 시계열이 없습니다.";
      return;
    }
    var width = 640, height = 220, navHeight = 46, left = 54, right = 16, top = 16, bottom = 32;
    var times = points.map(function (point) { var time = Date.parse(point.releasedAt || point.period); return isNaN(time) ? null : time; });
    var useTime = times.every(function (time) { return time != null; }) && times[times.length - 1] > times[0];
    var view = { start: 0, end: points.length };
    var preset = "1Y";
    var guide, hoverDot, dragging = false;
    var ranges = [
      { id: "1M", label: "1M", days: 31 },
      { id: "3M", label: "3M", days: 92 },
      { id: "1Y", label: "1Y", days: 365 },
      { id: "5Y", label: "5Y", days: 365 * 5 },
      { id: "ALL", label: "전체", days: null }
    ];
    var rangeBox = document.createElement("div");
    rangeBox.className = "calendar-series-ranges";
    var rangeButtons = {};
    ranges.forEach(function (range) {
      var button = document.createElement("button");
      button.type = "button";
      button.textContent = range.label;
      button.addEventListener("click", function () { applyPreset(range.id); });
      rangeButtons[range.id] = button;
      rangeBox.appendChild(button);
    });
    var frame = document.createElement("div");
    frame.className = "calendar-series-frame";
    var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "calendar-series-chart");
    svg.setAttribute("viewBox", "0 0 " + width + " " + height);
    svg.setAttribute("role", "img");
    var nav = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    nav.setAttribute("class", "calendar-series-nav");
    nav.setAttribute("viewBox", "0 0 " + width + " " + navHeight);
    nav.setAttribute("aria-label", "전체 기간에서 보이는 구간");
    var tip = document.createElement("div");
    tip.className = "calendar-series-tip";
    tip.hidden = true;
    var tipWhen = document.createElement("span");
    var tipValue = document.createElement("b");
    tip.append(tipWhen, tipValue);
    frame.append(svg, tip);
    body.append(rangeBox, frame, nav);

    function svgEl(name, attrs) {
      var node = document.createElementNS("http://www.w3.org/2000/svg", name);
      Object.keys(attrs).forEach(function (keyName) { node.setAttribute(keyName, attrs[keyName]); });
      return node;
    }
    function hideTip() {
      tip.hidden = true;
      if (guide) guide.setAttribute("visibility", "hidden");
      if (hoverDot) hoverDot.setAttribute("visibility", "hidden");
    }
    function fullX(index) {
      if (points.length === 1) return (left + width - right) / 2;
      var scale = useTime ? (times[index] - times[0]) / (times[times.length - 1] - times[0]) : index / (points.length - 1);
      return left + scale * (width - left - right);
    }
    function indexFromX(x) {
      if (points.length <= 1) return 0;
      var ratio = Math.min(1, Math.max(0, (x - left) / (width - left - right)));
      if (!useTime) return Math.round(ratio * (points.length - 1));
      var time = times[0] + ratio * (times[times.length - 1] - times[0]);
      var nearest = 0, best = Infinity;
      for (var i = 0; i < times.length; i++) {
        var distance = Math.abs(times[i] - time);
        if (distance < best) { best = distance; nearest = i; }
      }
      return nearest;
    }
    function clampView(start, end) {
      var span = Math.max(points.length > 1 ? 2 : 1, Math.min(points.length, end - start));
      start = Math.max(0, Math.min(start, points.length - span));
      return { start: start, end: start + span };
    }
    function applyPreset(id) {
      preset = id;
      var range = ranges.filter(function (item) { return item.id === id; })[0];
      if (!range || range.days == null || !useTime) {
        view = { start: 0, end: points.length };
      } else {
        var from = times[times.length - 1] - range.days * 86400000;
        var start = 0;
        for (var i = 0; i < times.length; i++) if (times[i] >= from) { start = i; break; }
        view = clampView(start, points.length);
      }
      render();
    }
    function render() {
      hideTip();
      var slice = points.slice(view.start, view.end);
      var sliceTimes = times.slice(view.start, view.end);
      var sliceUseTime = useTime && sliceTimes.length > 1 && sliceTimes[sliceTimes.length - 1] > sliceTimes[0];
      var values = slice.map(function (point) { return Number(point.value); });
      var min = Math.min.apply(null, values), max = Math.max.apply(null, values);
      var pad = Math.max((max - min) * 0.12, Math.abs(max) * 0.02, 0.5);
      var low = min - pad, high = max + pad;
      function xAt(index) {
        if (slice.length === 1) return (left + width - right) / 2;
        var scale = sliceUseTime ? (sliceTimes[index] - sliceTimes[0]) / (sliceTimes[sliceTimes.length - 1] - sliceTimes[0]) : index / (slice.length - 1);
        return left + scale * (width - left - right);
      }
      function yAt(value) { return top + (1 - (value - low) / (high - low)) * (height - top - bottom); }
      svg.replaceChildren();
      svg.setAttribute("aria-label", (event.indicatorName || "지표") + " 시계열 " + slice.length + "개, 최근 " + formatSeriesValue(slice[slice.length - 1].value));
      [0, 0.5, 1].forEach(function (ratio) {
        var value = low + (high - low) * (1 - ratio);
        var y = top + ratio * (height - top - bottom);
        svg.appendChild(svgEl("line", { x1: left, x2: width - right, y1: y, y2: y, stroke: "#edf0f3" }));
        var label = svgEl("text", { x: left - 8, y: y + 4, "text-anchor": "end", fill: "#8b95a1", "font-size": "11" });
        label.textContent = formatSeriesValue(value);
        svg.appendChild(label);
      });
      if (slice.length > 1) {
        var line = slice.map(function (point, index) { return (index ? "L" : "M") + xAt(index).toFixed(1) + "," + yAt(point.value).toFixed(1); }).join(" ");
        svg.appendChild(svgEl("path", { d: line + " L" + xAt(slice.length - 1).toFixed(1) + "," + (height - bottom) + " L" + xAt(0).toFixed(1) + "," + (height - bottom) + " Z", fill: "rgba(49,130,246,.12)" }));
        svg.appendChild(svgEl("path", { d: line, fill: "none", stroke: "#3182f6", "stroke-width": "2.5", "stroke-linejoin": "round", "stroke-linecap": "round" }));
      }
      var releaseIndex = -1;
      if (event.releaseAtUtc) {
        var releaseTime = Date.parse(event.releaseAtUtc);
        if (!isNaN(releaseTime)) points.forEach(function (point, index) { var time = times[index]; if (time != null && time <= releaseTime) releaseIndex = index; });
      }
      [0, Math.floor((slice.length - 1) / 2), slice.length - 1].forEach(function (index, order, labels) {
        if (slice.length === 0 || (order > 0 && index === labels[order - 1])) return;
        var text = svgEl("text", { x: xAt(index), y: height - 8, "text-anchor": index === 0 ? "start" : index === slice.length - 1 ? "end" : "middle", fill: "#8b95a1", "font-size": "11" });
        text.textContent = seriesLabel(slice[index]);
        svg.appendChild(text);
      });
      slice.forEach(function (point, index) {
        var selected = view.start + index === releaseIndex;
        if (!selected && slice.length > 48) return;
        svg.appendChild(svgEl("circle", { cx: xAt(index).toFixed(1), cy: yAt(point.value).toFixed(1), r: selected ? "5" : "3", fill: selected ? "#f04452" : "#3182f6", stroke: "#fff", "stroke-width": "1.5" }));
      });
      guide = svgEl("line", { y1: top, y2: height - bottom, stroke: "#c5ccd3", "stroke-dasharray": "3 3", visibility: "hidden" });
      hoverDot = svgEl("circle", { r: "4.5", fill: "#191f28", stroke: "#fff", "stroke-width": "1.5", visibility: "hidden" });
      svg.appendChild(guide);
      svg.appendChild(hoverDot);
      svg.appendChild(svgEl("rect", { x: left, y: top, width: width - left - right, height: height - top - bottom, fill: "transparent" }));
      var fullValues = points.map(function (point) { return Number(point.value); });
      var fullMin = Math.min.apply(null, fullValues), fullMax = Math.max.apply(null, fullValues);
      var fullPad = Math.max((fullMax - fullMin) * 0.12, Math.abs(fullMax) * 0.02, 0.5);
      function navY(value) { return 8 + (1 - (value - (fullMin - fullPad)) / (fullMax - fullMin + fullPad * 2)) * 26; }
      var overview = points.map(function (point, index) { return (index ? "L" : "M") + fullX(index).toFixed(1) + "," + navY(point.value).toFixed(1); }).join(" ");
      var x1 = fullX(view.start), x2 = fullX(Math.max(view.start, view.end - 1));
      nav.replaceChildren();
      if (points.length > 1) nav.appendChild(svgEl("path", { d: overview, fill: "none", stroke: "#b8c4d4", "stroke-width": "1.5", "stroke-linejoin": "round" }));
      nav.appendChild(svgEl("rect", { x: x1, y: 4, width: Math.max(8, x2 - x1), height: 34, rx: 4, fill: "rgba(49,130,246,.16)", stroke: "#3182f6" }));
      nav.appendChild(svgEl("rect", { x: x1 - 3, y: 4, width: 6, height: 34, fill: "#3182f6", cursor: "ew-resize" }));
      nav.appendChild(svgEl("rect", { x: x2 - 3, y: 4, width: 6, height: 34, fill: "#3182f6", cursor: "ew-resize" }));
      Object.keys(rangeButtons).forEach(function (id) { rangeButtons[id].classList.toggle("on", id === preset); });
      var shownLast = slice[slice.length - 1];
      latest.textContent = (data.valueLabel || "값") + " " + formatSeriesValue(shownLast.value);
      note.textContent = slice.length + "개 표시 · " + seriesLabel(slice[0]) + " ~ " + seriesLabel(shownLast) + " · 전체 " + points.length + "개";
    }

    svg.addEventListener("mousemove", function (moveEvent) {
      if (dragging || !guide) return;
      var rect = svg.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      var x = (moveEvent.clientX - rect.left) / rect.width * width;
      if (x < left || x > width - right) { hideTip(); return; }
      var slice = points.slice(view.start, view.end);
      var sliceTimes = times.slice(view.start, view.end);
      var sliceUseTime = useTime && sliceTimes.length > 1 && sliceTimes[sliceTimes.length - 1] > sliceTimes[0];
      function xAt(index) {
        if (slice.length === 1) return (left + width - right) / 2;
        var scale = sliceUseTime ? (sliceTimes[index] - sliceTimes[0]) / (sliceTimes[sliceTimes.length - 1] - sliceTimes[0]) : index / (slice.length - 1);
        return left + scale * (width - left - right);
      }
      var nearest = 0, best = Infinity;
      for (var i = 0; i < slice.length; i++) {
        var distance = Math.abs(xAt(i) - x);
        if (distance < best) { best = distance; nearest = i; }
      }
      var point = slice[nearest];
      var values = slice.map(function (item) { return Number(item.value); });
      var min = Math.min.apply(null, values), max = Math.max.apply(null, values);
      var padY = Math.max((max - min) * 0.12, Math.abs(max) * 0.02, 0.5);
      var py = top + (1 - (point.value - (min - padY)) / (max - min + padY * 2)) * (height - top - bottom);
      var px = xAt(nearest);
      guide.setAttribute("x1", px.toFixed(1));
      guide.setAttribute("x2", px.toFixed(1));
      guide.setAttribute("visibility", "visible");
      hoverDot.setAttribute("cx", px.toFixed(1));
      hoverDot.setAttribute("cy", py.toFixed(1));
      hoverDot.setAttribute("visibility", "visible");
      tipWhen.textContent = seriesLabel(point);
      tipValue.textContent = formatSeriesValue(point.value);
      tip.hidden = false;
      tip.style.left = Math.min(Math.max(px / width * rect.width, 48), rect.width - 48) + "px";
      tip.style.top = (py / height * rect.height) + "px";
      tip.style.transform = py < 42 ? "translate(-50%, 12px)" : "translate(-50%, calc(-100% - 10px))";
    });
    svg.addEventListener("mouseleave", hideTip);
    svg.addEventListener("wheel", function (wheelEvent) {
      wheelEvent.preventDefault();
      var rect = svg.getBoundingClientRect();
      var x = (wheelEvent.clientX - rect.left) / rect.width * width;
      var spanNow = Math.max(1, view.end - view.start);
      var ratioX = Math.min(1, Math.max(0, (x - left) / (width - left - right)));
      var anchor = view.start + Math.round(ratioX * (spanNow - 1));
      var span = view.end - view.start;
      var next = wheelEvent.deltaY > 0 ? Math.min(points.length, Math.ceil(span * 1.25)) : Math.max(points.length > 1 ? 2 : 1, Math.floor(span * 0.8));
      var ratio = span <= 1 ? 1 : (anchor - view.start) / (span - 1);
      var start = Math.round(anchor - ratio * (next - 1));
      preset = null;
      view = clampView(start, start + next);
      render();
    }, { passive: false });

    var pan = null;
    svg.addEventListener("pointerdown", function (pointerEvent) {
      if (pointerEvent.button !== 0) return;
      pan = { x: pointerEvent.clientX, start: view.start, end: view.end, pointer: pointerEvent.pointerId };
      svg.setPointerCapture(pointerEvent.pointerId);
    });
    svg.addEventListener("pointermove", function (pointerEvent) {
      if (!pan || pan.pointer !== pointerEvent.pointerId) return;
      var rect = svg.getBoundingClientRect();
      var plot = rect.width * (width - left - right) / width;
      var shift = Math.round(-(pointerEvent.clientX - pan.x) / Math.max(plot, 1) * (pan.end - pan.start));
      if (!shift) return;
      dragging = true;
      hideTip();
      preset = null;
      view = clampView(pan.start + shift, pan.end + shift);
      render();
    });
    function endPan(pointerEvent) {
      if (!pan || pointerEvent.pointerId !== pan.pointer) return;
      pan = null;
      dragging = false;
    }
    svg.addEventListener("pointerup", endPan);
    svg.addEventListener("pointercancel", endPan);

    var brush = null;
    nav.addEventListener("pointerdown", function (pointerEvent) {
      var rect = nav.getBoundingClientRect();
      var x = (pointerEvent.clientX - rect.left) / rect.width * width;
      var x1 = fullX(view.start), x2 = fullX(Math.max(view.start, view.end - 1));
      var mode = Math.abs(x - x1) <= 8 ? "start" : Math.abs(x - x2) <= 8 ? "end" : "move";
      brush = { mode: mode, x: x, start: view.start, end: view.end, pointer: pointerEvent.pointerId };
      nav.classList.add("dragging");
      nav.setPointerCapture(pointerEvent.pointerId);
      pointerEvent.preventDefault();
    });
    nav.addEventListener("pointermove", function (pointerEvent) {
      if (!brush || brush.pointer !== pointerEvent.pointerId) return;
      var rect = nav.getBoundingClientRect();
      var x = (pointerEvent.clientX - rect.left) / rect.width * width;
      var origin = indexFromX(brush.x), current = indexFromX(x), delta = current - origin;
      var start = brush.start, end = brush.end;
      if (brush.mode === "move") { start += delta; end += delta; }
      else if (brush.mode === "start") start = Math.min(brush.end - 1, brush.start + delta);
      else end = Math.max(brush.start + 1, brush.end + delta);
      preset = null;
      view = clampView(start, end);
      render();
    });
    function endBrush(pointerEvent) {
      if (!brush || pointerEvent.pointerId !== brush.pointer) return;
      brush = null;
      nav.classList.remove("dragging");
    }
    nav.addEventListener("pointerup", endBrush);
    nav.addEventListener("pointercancel", endBrush);
    applyPreset(points.length > 1 && useTime ? "1Y" : "ALL");
  }

  function loadSeries(event) {
    var body = document.getElementById("calendarSeriesBody");
    var note = document.getElementById("calendarSeriesNote");
    var latest = document.getElementById("calendarSeriesLatest");
    var requestId = ++seriesRequest;
    body.replaceChildren();
    latest.textContent = "";
    if (!event.indicatorCode) {
      note.textContent = "지표 코드가 없어 시계열을 표시할 수 없습니다.";
      return;
    }
    note.textContent = "시계열을 불러오는 중입니다.";
    var url = root.dataset.seriesApi + "?code=" + encodeURIComponent(event.indicatorCode);
    fetch(url, { headers: { "Accept": "application/json" } }).then(function (res) {
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    }).then(function (data) {
      if (requestId !== seriesRequest) return;
      drawSeries(body, note, latest, data, event);
    }).catch(function () {
      if (requestId !== seriesRequest) return;
      body.replaceChildren();
      latest.textContent = "";
      note.textContent = "시계열을 불러오지 못했습니다.";
    });
  }

  function openDetail(event) {
    var modal = document.getElementById("calendarDetail"), list = document.getElementById("calendarDetailList"), link = document.getElementById("calendarDetailLink"), date = localDate(event);
    document.getElementById("calendarDetailCategory").textContent = event.category || "기타";
    document.getElementById("calendarDetailTitle").textContent = event.indicatorName;
    list.replaceChildren(); addDetail(list, "발표 시각", date.toLocaleString("ko-KR", { dateStyle: "long", timeStyle: "short" })); addDetail(list, "지표 코드", event.indicatorCode); addDetail(list, "기준 기간", event.referencePeriod); addDetail(list, "출처", event.source); addDetail(list, "중요도", String(event.importance)); addDetail(list, "상태", event.status);
    if (event.eventUrl) { link.href = event.eventUrl; link.hidden = false; } else { link.removeAttribute("href"); link.hidden = true; }
    loadSeries(event);
    modal.classList.add("on"); modal.setAttribute("aria-hidden", "false"); document.getElementById("calendarDetailClose").focus();
  }
  function closeDetail() { var modal = document.getElementById("calendarDetail"); modal.classList.remove("on"); modal.setAttribute("aria-hidden", "true"); }
  function updateToggle() { document.getElementById("categoryToggle").textContent = selected.size ? "전체 해제" : "전체 선택"; }

  document.getElementById("calendarPrev").addEventListener("click", function () { current.setMonth(current.getMonth() - 1); selectedDay = key(current); load(); });
  document.getElementById("calendarNext").addEventListener("click", function () { current.setMonth(current.getMonth() + 1); selectedDay = key(current); load(); });
  monthLabel.addEventListener("click", function () { var now = new Date(); current = new Date(now.getFullYear(), now.getMonth(), 1); selectedDay = key(now); load(); });
  importance.addEventListener("change", render);
  document.getElementById("categoryToggle").addEventListener("click", function () { var boxes = filterBox.querySelectorAll("input[type=checkbox]"), selectAll = selected.size === 0; selected.clear(); boxes.forEach(function (box) { box.checked = selectAll; if (selectAll) selected.add(box.value); }); render(); updateToggle(); });
  document.getElementById("calendarDetailClose").addEventListener("click", closeDetail);
  document.getElementById("calendarDetail").addEventListener("click", function (e) { if (e.target === this) closeDetail(); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeDetail(); });
  load();
})();

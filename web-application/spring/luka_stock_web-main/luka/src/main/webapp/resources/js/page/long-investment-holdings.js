(function () {
  "use strict";

  function number(value) {
    if (value == null || typeof value === "boolean" || String(value).trim() === "") return null;
    var parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }

  function quantity(value) {
    var amount = number(value);
    return amount === null ? "—" : amount.toLocaleString("ko-KR", {maximumFractionDigits: 8});
  }

  function money(value, currency, average, signed) {
    var amount = number(value);
    if (amount === null) return "—";
    var decimals = currency === "KRW" ? (average ? 4 : 0) : (average ? 4 : 2);
    var rounded = Number(amount.toFixed(decimals));
    var prefix = rounded < 0 ? "-" : signed && rounded > 0 ? "+" : "";
    var digits = Math.abs(rounded).toLocaleString("ko-KR", {
      minimumFractionDigits: currency === "USD" && !average ? 2 : 0,
      maximumFractionDigits: decimals
    });
    return prefix + (currency === "USD" ? "$" + digits : digits + (currency === "KRW" ? "원" : " " + (currency || "")));
  }

  function rate(value) {
    var amount = number(value);
    if (amount === null) return "—";
    var rounded = Number(amount.toFixed(2));
    return (rounded > 0 ? "+" : "") + rounded.toFixed(2) + "%";
  }

  function quoteTime(value) {
    if (value == null || String(value).trim() === "") return "";
    var source = String(value).trim();
    var match = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2})(?:\.\d{1,9})?)?(Z|[+-]\d{2}:\d{2})?$/.exec(source);
    if (!match) return "시세 조회시각 미확인";
    var year = Number(match[1]), month = Number(match[2]), day = Number(match[3]);
    var leap = year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0);
    var days = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
    if (month < 1 || month > 12 || day < 1 || day > days[month - 1] || Number(match[4]) > 23 || Number(match[5]) > 59 || Number(match[6] || 0) > 59) return "시세 조회시각 미확인";
    // Legacy plain timestamps are already KST; ISO offsets must be converted, never merely relabelled.
    if (!match[7]) return source.replace("T", " ") + " (한국시간)";
    var date = new Date(source.replace(" ", "T"));
    if (!Number.isFinite(date.getTime())) return "시세 조회시각 미확인";
    var parts = new Intl.DateTimeFormat("en-CA", {
      timeZone: "Asia/Seoul", year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23"
    }).formatToParts(date).reduce(function (result, part) { result[part.type] = part.value; return result; }, {});
    return parts.year + "-" + parts.month + "-" + parts.day + " " + parts.hour + ":" + parts.minute + ":" + parts.second + " (한국시간)";
  }

  function target(raw, years) {
    var text = String(raw == null ? "" : raw).trim();
    if (!text) return null;
    if (years) {
      if (!/^\d+$/.test(text) || Number(text) > 100) throw new Error("목표 투자 연수는 0~100 사이의 정수로 입력해 주세요.");
      return Number(text);
    }
    if (!/^(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,8})?$/.test(text)) {
      throw new Error("목표 주식 수는 0 이상, 소수점 8자리 이하의 숫자로 입력해 주세요.");
    }
    text = text.replace(/,/g, "");
    // Compare decimal digits before conversion so 1,000,000,000,000.00000001 is not rounded down.
    var parts = text.split("."), whole = parts[0].replace(/^0+(?=\d)/, "");
    if (whole.length > 13 || (whole.length === 13 && (whole > "1000000000000" || (whole === "1000000000000" && /[1-9]/.test(parts[1] || ""))))) {
      throw new Error("목표 주식 수는 1,000,000,000,000 이하로 입력해 주세요.");
    }
    return whole + (parts.length > 1 ? "." + parts[1] : "");
  }

  function create(root) {
    var active = false, generation = 0, aborter = null, saveAborter = null;
    var data = null, state = "idle", error = "", sector = "", saving = false;
    var drafts = Object.create(null), rowMessages = Object.create(null), commits = Object.create(null);
    var portfolioDraft = null, portfolioCommit = null, version = 0, goalMessage = "";
    var maxOverflow = null;
    function el(id) { return root.querySelector("#lt-" + id); }
    function text(id, value) { var node = el(id); if (node) node.textContent = value; }
    function attr(name) { return root.getAttribute("data-" + name) || ""; }
    function node(tag, value, className) {
      var item = document.createElement(tag);
      if (value != null) item.textContent = value;
      if (className) item.className = className;
      return item;
    }
    function enabled() { return !!(active && data && data.goalSchemaReady === true && !saving && state === "ready"); }
    function goalValues(goal) {
      goal = goal || {};
      return {targetQuantity: number(goal.targetQuantity) === null ? "" : quantity(goal.targetQuantity), targetYears: number(goal.targetYears) === null ? "" : String(goal.targetYears)};
    }
    function rowByKey(key) {
      return data && data.holdings.find(function (row) { return row.stockKey === key; });
    }
    function summaryCell(tr, value, note, className) {
      var td = node("td");
      td.appendChild(node("div", value, className));
      if (note) td.appendChild(node("div", note, "lt-sub"));
      tr.appendChild(td);
      return td;
    }
    function maxNote(row) {
      return String(row.maxQuantitySource || "").toUpperCase() === "SNAPSHOT" ? "스냅샷 " + (row.maxQuantityAt || "") : "현재 보유 기준";
    }
    function tone(amount) { return number(amount) > 0 ? "up" : number(amount) < 0 ? "down" : ""; }
    function inputCell(tr, row, field, label) {
      var td = node("td"), input = node("input"), draft = drafts[row.stockKey] || goalValues(row);
      input.type = "text";
      input.inputMode = field === "targetYears" ? "numeric" : "decimal";
      input.className = "lt-cellinput";
      input.value = draft[field];
      input.disabled = !enabled();
      input.setAttribute("data-lt-goal-key", row.stockKey);
      input.setAttribute("data-lt-goal-field", field);
      input.setAttribute("aria-label", (row.stockName || row.shortCode || "종목") + " " + label);
      input.setAttribute("autocomplete", "off");
      td.appendChild(input); tr.appendChild(td);
    }
    function renderRows() {
      var tbody = el("holdings");
      if (!tbody) return;
      tbody.replaceChildren();
      var rows = data ? data.holdings.filter(function (row) { return !sector || row.sector === sector; }) : [];
      if (!rows.length) {
        var empty = node("tr"), cell = node("td", state === "loading" ? "장기 보유 종목을 불러오는 중입니다." : state === "error" ? "보유 종목을 불러오지 못했습니다. 다시 시도해 주세요." : sector ? "선택한 섹터의 장기 보유 종목이 없습니다." : "전체 탭에서 장기로 분류해 저장한 실제계좌 보유 종목이 없습니다.", "lt-hint");
        cell.setAttribute("colspan", "13"); empty.appendChild(cell); tbody.appendChild(empty);
        return;
      }
      rows.forEach(function (row, index) {
        var tr = node("tr"), currency = row.currencyCode || "", name = row.stockName || row.shortCode || "종목명 미확인";
        summaryCell(tr, String(index + 1));
        summaryCell(tr, name, [row.shortCode, row.marketScope === "DOMESTIC" ? "국내" : row.marketScope === "OVERSEAS" ? "해외" : row.marketScope, currency].filter(Boolean).join(" · "), "lt-name");
        summaryCell(tr, number(row.currentPrice) === null ? "미확인" : money(row.currentPrice, currency), quoteTime(row.quoteAsOf));
        summaryCell(tr, quantity(row.quantity));
        summaryCell(tr, money(row.averagePrice, currency, true));
        var fallback = number(row.fallbackCount) > 0 ? "현재가 미확인 " + quantity(row.fallbackCount) + "건 · 평균단가 기준 포함" : "";
        summaryCell(tr, money(row.marketValue, currency), fallback);
        summaryCell(tr, money(row.profit, currency, false, true), fallback ? "평균단가 대체분 포함" : "", tone(row.profit));
        summaryCell(tr, rate(row.profitRate), "", tone(row.profitRate));
        summaryCell(tr, quantity(row.maxQuantity) + (number(row.maxQuantity) === null ? "" : "주"), maxNote(row));
        inputCell(tr, row, "targetQuantity", "목표 주식 수");
        inputCell(tr, row, "targetYears", "목표 투자 연수");
        var memoCell = node("td"), memos = (Array.isArray(row.memos) ? row.memos : []).concat(row.memo ? [row.memo] : []).filter(function (memo, i, list) { return typeof memo === "string" && memo.trim() && list.indexOf(memo) === i; });
        if (memos.length) {
          var details = node("details", null, "lt-holding-memos");
          details.appendChild(node("summary", "메모 (" + memos.length + ")", "lt-link"));
          memos.forEach(function (memo) { details.appendChild(node("p", memo, "lt-sub")); });
          memoCell.appendChild(details);
        } else memoCell.textContent = "—";
        tr.appendChild(memoCell);
        var action = node("td"), button = node("button", saving ? "저장 중" : "저장", "lt-link");
        button.type = "button"; button.disabled = !enabled();
        button.setAttribute("data-lt-goal-save", row.stockKey);
        button.setAttribute("aria-label", name + " 목표 저장");
        action.appendChild(button);
        if (rowMessages[row.stockKey]) {
          var message = node("div", rowMessages[row.stockKey], "lt-sub"); message.setAttribute("role", "status"); action.appendChild(message);
        }
        tr.appendChild(action); tbody.appendChild(tr);
      });
    }
    function renderSector() {
      var select = el("sector");
      if (!select) return;
      var sectors = data ? Array.from(new Set(data.holdings.map(function (row) { return row.sector; }).filter(function (value) { return typeof value === "string" && value.trim(); }))).sort() : [];
      if (sector && sectors.indexOf(sector) < 0 && state === "ready") sector = "";
      select.replaceChildren();
      var all = node("option", "전체 섹터"); all.value = ""; select.appendChild(all);
      sectors.forEach(function (value) { var option = node("option", value); option.value = value; select.appendChild(option); });
      select.value = sector;
      select.disabled = state !== "ready";
    }
    function maxRows() {
      return (data ? data.holdings.slice() : []).sort(function (a, b) {
        var left = number(a.marketValueKrw), right = number(b.marketValueKrw);
        if (left === null && right !== null) return 1;
        if (right === null && left !== null) return -1;
        if (left !== right) return right - left;
        var byName = String(a.stockName || a.shortCode || "").localeCompare(String(b.stockName || b.shortCode || ""), "ko");
        return byName || String(a.stockKey).localeCompare(String(b.stockKey));
      });
    }
    function maxIdentity(row) {
      return [row.shortCode, row.currencyCode].filter(Boolean).join(" · ");
    }
    function maxFallback(row) {
      return number(row.fallbackCount) > 0 ? "현재가 미확인 · 평균단가 기준 포함" : "";
    }
    function renderMaxDialog() {
      var tbody = el("max-body");
      if (!tbody) return;
      tbody.replaceChildren();
      var rows = maxRows(), unknown = rows.filter(function (row) { return number(row.marketValueKrw) === null; }).length;
      var status = state === "loading" ? "보유 수량 기록을 불러오는 중입니다." : state === "error" ? error : "전체 " + rows.length + "개 종목 · 평가금액 내림차순";
      if (unknown) status += " · 평가금액 미확인 " + unknown + "개는 목록 끝에 표시합니다.";
      if (data && !data.maxHistoryAvailable) status += " " + (data.maxHistoryMessage || "스냅샷 이력을 확인할 수 없습니다.");
      text("max-status", status);
      if (!rows.length) {
        var empty = node("tr"), cell = node("td", state === "loading" ? "불러오는 중입니다." : state === "error" ? "기록을 불러오지 못했습니다." : "장기 보유 종목의 수량 기록이 없습니다.", "lt-hint");
        cell.setAttribute("colspan", "6"); empty.appendChild(cell); tbody.appendChild(empty); return;
      }
      rows.forEach(function (row, index) {
        var tr = node("tr");
        summaryCell(tr, String(index + 1));
        summaryCell(tr, row.stockName || row.shortCode || "종목명 미확인", maxIdentity(row));
        summaryCell(tr, number(row.marketValueKrw) === null ? "미확인" : money(row.marketValueKrw, "KRW"), maxFallback(row));
        summaryCell(tr, quantity(row.quantity) + (number(row.quantity) === null ? "" : "주"));
        summaryCell(tr, quantity(row.maxQuantity) + (number(row.maxQuantity) === null ? "" : "주"));
        summaryCell(tr, maxNote(row));
        tbody.appendChild(tr);
      });
    }
    function renderMax() {
      var list = el("max");
      if (!list) return;
      list.replaceChildren();
      var open = el("max-open");
      if (open) open.disabled = state !== "ready" || !data || !data.holdings.length;
      renderMaxDialog();
      if (!data || !data.holdings.length) {
        list.appendChild(node("p", state === "loading" ? "보유 수량 기록을 불러오는 중입니다." : state === "error" ? "보유 수량 기록을 불러오지 못했습니다." : "장기 보유 종목의 수량 기록이 없습니다.", "lt-hint")); return;
      }
      var ranked = maxRows().filter(function (row) { return number(row.marketValueKrw) !== null; });
      ranked.slice(0, 5).forEach(function (row) {
        var line = node("div", null, "lt-rowline"), left = node("div", row.stockName || row.shortCode), right = node("div");
        var identity = maxIdentity(row);
        if (identity) left.appendChild(node("span", " (" + identity + ")"));
        left.appendChild(node("div", "평가금액 " + money(row.marketValueKrw, "KRW"), "lt-sub"));
        if (maxFallback(row)) left.appendChild(node("div", maxFallback(row), "lt-sub"));
        right.appendChild(node("strong", "최대 " + quantity(row.maxQuantity) + (number(row.maxQuantity) === null ? "" : "주")));
        right.appendChild(node("div", "현재 " + quantity(row.quantity) + (number(row.quantity) === null ? "" : "주"), "lt-sub"));
        right.appendChild(node("div", maxNote(row), "lt-sub"));
        line.appendChild(left); line.appendChild(right); list.appendChild(line);
      });
      if (ranked.length < data.holdings.length) list.appendChild(node("p", "평가금액 미확인 종목은 상위 목록에서 제외됩니다. 전체보기에서 확인할 수 있습니다.", "lt-hint"));
      if (!data.maxHistoryAvailable) list.appendChild(node("p", data.maxHistoryMessage || "스냅샷 이력을 확인할 수 없어 현재 수량만 표시합니다.", "lt-hint"));
    }
    function closeMaxDialog() {
      var dialog = el("max-dialog");
      if (dialog && dialog.open) dialog.close();
      restoreMaxScroll();
    }
    function restoreMaxScroll() {
      if (maxOverflow !== null) {
        document.documentElement.style.overflow = maxOverflow;
        maxOverflow = null;
      }
    }
    function openMaxDialog() {
      var dialog = el("max-dialog");
      if (!active || state !== "ready" || !data || !data.holdings.length || !dialog || dialog.open) return;
      renderMaxDialog();
      dialog.showModal();
      maxOverflow = document.documentElement.style.overflow;
      document.documentElement.style.overflow = "hidden";
    }
    function renderGoals() {
      var goal = data ? data.goal || {} : {}, values = portfolioDraft || goalValues(goal);
      ["years", "shares"].forEach(function (key) {
        var input = el("goal-" + key); if (!input) return;
        input.value = values[key === "years" ? "targetYears" : "targetQuantity"];
        input.disabled = !enabled();
      });
      var save = el("goal-save"); if (save) { save.disabled = !enabled(); save.textContent = saving ? "저장 중" : "목표 저장"; }
      text("years-view", quantity(goal.targetYears)); text("shares-view", quantity(goal.targetQuantity));
      var count = data ? number(data.totalQuantity) : null, total = number(goal.targetQuantity);
      var percentage = count !== null && total !== null && total > 0 ? count / total * 100 : null;
      var bar = el("bar"); if (bar) bar.style.width = (percentage === null ? 0 : Math.min(100, Math.max(0, percentage))) + "%";
      text("progress", count === null ? "장기 보유 수량을 확인할 수 없습니다." : percentage === null ? "현재 " + quantity(count) + "주 · 목표 주식 수 미설정" : "현재 " + quantity(count) + "주 / " + quantity(total) + "주 · " + quantity(Number(percentage.toFixed(1))) + "%");
      text("goal-status", data && !data.goalSchemaReady ? (data.goalMessage || "목표 저장 테이블이 준비되지 않았습니다. 안내된 DDL 반영 후 새로고침해 주세요.") : goalMessage);
    }
    function render() {
      if (!active) return;
      renderSector(); renderRows(); renderMax(); renderGoals();
      var holdingsStatus = state === "loading" ? "실제계좌에서 장기 보유 종목을 불러오는 중입니다." : state === "error" ? error : "전체 탭 · 실제계좌 · 장기로 분류한 " + (data ? data.holdings.length : 0) + "개 종목입니다. 같은 종목·통화는 합산됩니다.";
      if (data && !data.goalSchemaReady) holdingsStatus += " " + (data.goalMessage || "목표 저장 테이블이 준비되지 않았습니다. 안내된 DDL 반영 후 새로고침해 주세요.");
      text("holdings-status", holdingsStatus);
      var retry = el("holdings-retry"); if (retry) { retry.hidden = state !== "error"; retry.disabled = state === "loading" || saving; }
      var refreshButton = el("focus-price"); if (refreshButton) refreshButton.disabled = state === "loading" || saving;
    }
    async function jsonRequest(url, options) {
      if (!url) throw new Error("데이터 요청 주소가 설정되지 않았습니다.");
      var response = await fetch(url, options), body;
      try { body = await response.json(); } catch (ignored) { throw new Error("서버 응답을 확인할 수 없습니다. 다시 시도해 주세요."); }
      if (!response.ok || (body && body.ok === false)) throw new Error(body && body.message ? body.message : "요청을 처리하지 못했습니다. 다시 시도해 주세요.");
      return body;
    }
    function validData(body) {
      if (!body || body.accountDiv !== "REAL" || body.investmentTerm !== "LONG" || !Array.isArray(body.holdings)) return false;
      var seen = new Set();
      return body.holdings.every(function (row) {
        if (!row || typeof row.stockKey !== "string" || !row.stockKey || seen.has(row.stockKey)) return false;
        seen.add(row.stockKey); return true;
      });
    }
    async function refresh() {
      if (!active || saving) return;
      var token = ++generation;
      if (aborter) aborter.abort();
      aborter = new AbortController();
      data = null; state = "loading"; error = ""; render();
      try {
        var body = await jsonRequest(attr("long-holdings-url"), {credentials: "same-origin", signal: aborter.signal, headers: {Accept: "application/json"}});
        if (!active || token !== generation) return;
        if (!validData(body)) throw new Error("실제계좌의 장기 보유 종목 응답을 확인할 수 없습니다.");
        data = body; state = "ready";
        Object.keys(commits).forEach(function (key) {
          if (drafts[key] && drafts[key].version === commits[key]) delete drafts[key];
          delete commits[key];
        });
        if (portfolioCommit !== null) {
          if (portfolioDraft && portfolioDraft.version === portfolioCommit) portfolioDraft = null;
          portfolioCommit = null;
        }
      } catch (err) {
        if (!active || token !== generation) return;
        state = "error"; data = null;
        error = "보유 종목 조회 실패: " + (err.message || "다시 시도해 주세요.");
      }
      if (active && token === generation) render();
    }
    function readPortfolioDraft() {
      return {targetQuantity: el("goal-shares") ? el("goal-shares").value : "", targetYears: el("goal-years") ? el("goal-years").value : "", version: ++version};
    }
    async function saveGoal(key) {
      if (!enabled()) return;
      var row = key ? rowByKey(key) : null;
      if (key && !row) return;
      var draft = key ? drafts[key] || Object.assign(goalValues(row), {version: ++version}) : portfolioDraft || readPortfolioDraft();
      if (key) drafts[key] = draft; else portfolioDraft = draft;
      var payload;
      try {
        payload = {targetQuantity: target(draft.targetQuantity, false), targetYears: target(draft.targetYears, true)};
      } catch (err) {
        if (key) rowMessages[key] = err.message;
        goalMessage = err.message; render(); return;
      }
      if (key) { payload.stockKey = key; payload.sector = row.sector == null ? null : row.sector; payload.memo = row.memo == null ? null : row.memo; }
      var token = generation;
      saving = true; goalMessage = "목표를 저장하는 중입니다.";
      if (key) rowMessages[key] = "저장 중";
      saveAborter = new AbortController(); render();
      try {
        await jsonRequest(attr(key ? "long-stock-goal-url" : "long-portfolio-goal-url"), {
          method: "POST", credentials: "same-origin", signal: saveAborter.signal,
          headers: {"Content-Type": "application/json", Accept: "application/json"}, body: JSON.stringify(payload)
        });
        if (!active || token !== generation) return;
        if (key) { commits[key] = draft.version; rowMessages[key] = "저장되었습니다."; }
        else portfolioCommit = draft.version;
        goalMessage = "목표를 저장했습니다. 저장된 내용을 다시 불러옵니다.";
        saving = false; await refresh();
      } catch (err) {
        if (!active || token !== generation) return;
        saving = false; goalMessage = "목표 저장 실패: " + (err.message || "다시 시도해 주세요.");
        if (key) rowMessages[key] = goalMessage;
        render();
      }
    }
    var tbody = el("holdings");
    if (tbody) {
      tbody.addEventListener("input", function (event) {
        if (!enabled()) return;
        var input = event.target, field = input.getAttribute("data-lt-goal-field"), key = input.getAttribute("data-lt-goal-key");
        if ((field !== "targetQuantity" && field !== "targetYears") || !rowByKey(key)) return;
        var draft = drafts[key] || goalValues(rowByKey(key));
        draft[field] = input.value; draft.version = ++version; drafts[key] = draft;
        delete rowMessages[key]; goalMessage = "변경한 목표는 저장 버튼을 눌러 반영해 주세요."; text("goal-status", goalMessage);
      });
      tbody.addEventListener("click", function (event) {
        if (!active) return;
        var button = event.target.closest("[data-lt-goal-save]");
        if (button) return saveGoal(button.getAttribute("data-lt-goal-save"));
      });
    }
    ["goal-years", "goal-shares"].forEach(function (id) {
      var input = el(id); if (input) input.addEventListener("input", function () {
        if (!enabled()) return;
        portfolioDraft = readPortfolioDraft(); goalMessage = "변경한 목표는 목표 저장 버튼을 눌러 반영해 주세요."; text("goal-status", goalMessage);
      });
    });
    var goalSave = el("goal-save"); if (goalSave) goalSave.addEventListener("click", function () { return saveGoal(null); });
    var select = el("sector"); if (select) select.addEventListener("change", function () { if (active) { sector = select.value; renderRows(); } });
    ["holdings-retry", "focus-price"].forEach(function (id) { var button = el(id); if (button) button.addEventListener("click", function () { return refresh(); }); });
    var manage = el("add-open"); if (manage) manage.addEventListener("click", function () { if (active && attr("accounts-url")) window.location.assign(attr("accounts-url")); });
    var maxOpen = el("max-open"); if (maxOpen) maxOpen.addEventListener("click", openMaxDialog);
    var maxClose = el("max-close"); if (maxClose) maxClose.addEventListener("click", closeMaxDialog);
    var maxDialog = el("max-dialog");
    if (maxDialog) {
      maxDialog.addEventListener("close", function () { if (!maxDialog.open) restoreMaxScroll(); });
      maxDialog.addEventListener("keydown", function (event) {
        if (event.key !== "Tab") return;
        var first = el("max-close"), last = el("max-scroll"), focused = document.activeElement;
        if (!first || !last) return;
        if (event.shiftKey && focused === first) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && focused === last) { event.preventDefault(); first.focus(); }
      });
      maxDialog.addEventListener("click", function (event) {
        if (event.target !== maxDialog) return;
        var rect = maxDialog.getBoundingClientRect();
        if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) closeMaxDialog();
      });
    }
    return {
      activate: function () { if (active) { render(); return Promise.resolve(); } active = true; return refresh(); },
      deactivate: function () {
        active = false; generation++; saving = false;
        closeMaxDialog();
        if (aborter) aborter.abort(); if (saveAborter) saveAborter.abort();
        ["goal-years", "goal-shares", "sector", "focus-price", "goal-save"].forEach(function (id) { var item = el(id); if (item) item.disabled = false; });
      },
      refresh: refresh,
      render: render
    };
  }

  window.QuietAlpha = window.QuietAlpha || {};
  window.QuietAlpha.LongInvestmentHoldings = {create: create};
}());

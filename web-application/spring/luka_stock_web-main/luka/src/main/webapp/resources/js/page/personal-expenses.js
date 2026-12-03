(function () {
  "use strict";
  var modal = document.getElementById("personal-expense-modal");
  if (!modal) return;
  function $(id) { return document.getElementById("expense-" + id); }
  var opener = document.getElementById("personal-expense-open"), busy = false, request = 0, entryId;
  function freshId() { entryId = crypto.randomUUID(); }
  function today() { return new Intl.DateTimeFormat("sv-SE", {timeZone: "Asia/Seoul"}).format(new Date()); }
  function money(value) { return Number(value).toLocaleString("ko-KR") + "원"; }
  function node(tag, text) { var el = document.createElement(tag); if (text != null) el.textContent = text; return el; }
  function message(text, error) { $("message").textContent = text; $("message").className = error ? "expense-error" : "expense-success"; }
  async function api(options) {
    var res = await fetch(modal.getAttribute("data-api"), options);
    var data = await res.json().catch(function () { return {}; });
    if (!res.ok) throw new Error(data.message || "요청을 처리하지 못했습니다. 잠시 후 다시 시도해 주세요.");
    return data;
  }
  async function load() {
    var current = ++request;
    $("list").replaceChildren(node("p", "지출 내역을 불러오는 중…")); $("total").textContent = "";
    try {
      var rows = await api(); if (current !== request) return;
      if (!Array.isArray(rows)) throw new Error("지출 내역을 불러오지 못했습니다.");
      $("list").replaceChildren();
      if (!rows.length) { $("list").appendChild(node("p", "등록된 개인지출이 없습니다.")); return; }
      var table = node("table"), head = node("thead"), tr = node("tr"), body = node("tbody");
      ["날짜", "개인지출내역", "개인지출금액"].forEach(function (title) { var th = node("th", title); th.scope = "col"; tr.appendChild(th); });
      head.appendChild(tr); table.appendChild(head);
      rows.forEach(function (row) {
        var line = node("tr");
        [row.expenseDate, row.description, money(row.amountKrw)].forEach(function (text) { line.appendChild(node("td", text)); });
        body.appendChild(line);
      });
      table.appendChild(body); $("list").appendChild(table);
      $("total").textContent = "총 " + money(rows.reduce(function (sum, row) { return sum + Number(row.amountKrw); }, 0));
    } catch (error) {
      if (current !== request) return;
      var alert = node("p", error.message); alert.className = "expense-error"; alert.setAttribute("role", "alert");
      var retry = node("button", "다시 불러오기"); retry.type = "button"; retry.className = "btn"; retry.onclick = load;
      $("list").replaceChildren(alert, retry);
    }
  }
  function close() { request++; modal.classList.remove("on"); opener.focus(); }
  opener.onclick = function () {
    if (!$("date").value) $("date").value = today();
    if (!entryId) freshId();
    message("", false); modal.classList.add("on"); $("description").focus(); load();
  };
  $("close").onclick = close;
  modal.addEventListener("click", function (event) { if (event.target === modal) close(); });
  modal.addEventListener("keydown", function (event) {
    if (event.key === "Escape") close();
    if (event.key !== "Tab") return;
    var fields = Array.from(modal.querySelectorAll("button:not(:disabled), input:not(:disabled)"));
    var first = fields[0], last = fields[fields.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  });
  $("form").addEventListener("input", function () { if (!busy) freshId(); });
  $("form").onsubmit = async function (event) {
    event.preventDefault(); if (busy || !$("form").reportValidity()) return;
    var description = $("description").value.trim(), amount = Number($("amount").value);
    if (!description || !Number.isSafeInteger(amount) || amount <= 0) { message("지출 내역과 올바른 원화 금액을 입력해 주세요.", true); return; }
    busy = true; $("save").disabled = true; $("save").textContent = "저장 중…";
    var inputs = Array.from($("form").querySelectorAll("input")); inputs.forEach(function (input) { input.disabled = true; });
    message("", false);
    try {
      await api({method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({id: entryId, description: description, amountKrw: amount, expenseDate: $("date").value})});
      $("description").value = ""; $("amount").value = ""; freshId();
      message("개인지출을 저장했습니다.", false);
      if (modal.classList.contains("on")) await load();
    } catch (error) { message(error.message, true); }
    finally { busy = false; $("save").disabled = false; $("save").textContent = "저장"; inputs.forEach(function (input) { input.disabled = false; }); }
  };
})();

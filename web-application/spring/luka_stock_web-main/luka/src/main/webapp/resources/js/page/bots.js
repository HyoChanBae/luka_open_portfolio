window.QuietAlpha = window.QuietAlpha || {};

QuietAlpha.BotConnection = {
  init: function () {
    var workspace = document.querySelector(".bot-connect-workspace");
    if (!workspace) return;

    var form = document.getElementById("botConnectionForm");
    var accountSelect = document.getElementById("botAccountSelect");
    var accountNameWrap = document.getElementById("newAccountNameWrap");
    var accountName = document.getElementById("botAccountName");
    var botSelect = document.getElementById("botSelect");
    var amountInput = document.getElementById("botAllocatedAmount");
    var balanceHint = document.getElementById("accountBalanceHint");
    var message = document.getElementById("botConnectionMessage");
    var submit = document.getElementById("botConnectSubmit");
    var list = document.getElementById("botConnectionsList");
    var count = document.getElementById("botConnectionCount");
    var accounts = [];

    function money(value) {
      return new Intl.NumberFormat("ko-KR").format(Number(value || 0)) + "원";
    }

    function api(url, options) {
      return fetch(url, options).then(function (res) {
        return res.json().catch(function () { return {}; }).then(function (data) {
          if (!res.ok) throw new Error(data.message || "요청을 처리하지 못했습니다.");
          return data;
        });
      });
    }

    function updateAccountUi() {
      var selectedId = Number(accountSelect.value || 0);
      var selected = accounts.find(function (item) { return Number(item.accountId) === selectedId; });
      accountNameWrap.hidden = !!selected;
      if (selected) {
        balanceHint.textContent = "배정 가능 " + money(selected.availableToAllocate) + " · 현금 " + money(selected.balance);
      } else {
        balanceHint.textContent = "새 계좌의 초기 현금과 봇 배정금이 함께 설정됩니다.";
      }
    }

    function loadAccounts(preferredId) {
      return api(workspace.dataset.accountsUrl).then(function (data) {
        accounts = Array.isArray(data) ? data : [];
        var current = preferredId ? String(preferredId) : accountSelect.value;
        accountSelect.replaceChildren();
        var fresh = document.createElement("option");
        fresh.value = "";
        fresh.textContent = "새 가상계좌 만들기";
        accountSelect.appendChild(fresh);
        accounts.forEach(function (account) {
          var option = document.createElement("option");
          option.value = account.accountId;
          option.textContent = account.accountName + " · 배정 가능 " + money(account.availableToAllocate);
          accountSelect.appendChild(option);
        });
        if (current && accounts.some(function (item) { return String(item.accountId) === current; })) {
          accountSelect.value = current;
        }
        updateAccountUi();
      });
    }

    function renderConnections(items) {
      list.replaceChildren();
      count.textContent = items.length;
      if (!items.length) {
        var empty = document.createElement("p");
        empty.className = "connection-empty";
        empty.textContent = "아직 연결된 봇이 없습니다. 왼쪽에서 첫 연결을 만들어 보세요.";
        list.appendChild(empty);
        return;
      }
      items.forEach(function (item) {
        var row = document.createElement("article");
        row.className = "connection-row";

        var main = document.createElement("div");
        main.className = "connection-main";
        var title = document.createElement("b");
        title.textContent = item.botName || item.botCode;
        var meta = document.createElement("span");
        meta.textContent = item.accountName;
        main.append(title, meta);

        var amount = document.createElement("strong");
        amount.className = "connection-amount";
        amount.textContent = money(item.allocatedAmount);

        var remove = document.createElement("button");
        remove.type = "button";
        remove.className = "link connection-remove";
        remove.textContent = "연결 해제";
        remove.addEventListener("click", function () {
          remove.disabled = true;
          api(workspace.dataset.listUrl + "/" + item.instanceId, { method: "DELETE" })
            .then(function (data) {
              message.className = "form-message success";
              message.textContent = data.message;
              return Promise.all([loadConnections(), loadAccounts(accountSelect.value)]);
            })
            .catch(function (error) {
              message.className = "form-message error";
              message.textContent = error.message;
              remove.disabled = false;
            });
        });
        row.append(main, amount, remove);
        list.appendChild(row);
      });
    }

    function loadConnections() {
      return api(workspace.dataset.listUrl).then(function (data) {
        renderConnections(Array.isArray(data) ? data : []);
      });
    }

    accountSelect.addEventListener("change", updateAccountUi);
    amountInput.addEventListener("input", function () {
      var digits = amountInput.value.replace(/[^0-9]/g, "");
      amountInput.value = digits ? new Intl.NumberFormat("ko-KR").format(Number(digits)) : "";
    });

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      var rawAmount = amountInput.value.replace(/,/g, "");
      message.textContent = "";
      submit.disabled = true;
      submit.textContent = "연결하는 중...";
      var body = {
        accountId: accountSelect.value ? Number(accountSelect.value) : null,
        accountName: accountName.value,
        botId: botSelect.value ? Number(botSelect.value) : null,
        allocatedAmount: rawAmount
      };
      api(workspace.dataset.connectUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
      }).then(function (data) {
        message.className = "form-message success";
        message.textContent = data.message;
        amountInput.value = "";
        botSelect.value = "";
        accountName.value = "";
        return Promise.all([loadConnections(), loadAccounts()]);
      }).catch(function (error) {
        message.className = "form-message error";
        message.textContent = error.message;
      }).finally(function () {
        submit.disabled = false;
        submit.textContent = "계좌에 봇 연결";
      });
    });

    Promise.all([loadAccounts(), loadConnections()]).catch(function (error) {
      message.className = "form-message error";
      message.textContent = error.message;
      list.textContent = "연결 정보를 불러오지 못했습니다.";
    });
  }
};

QuietAlpha.ScenarioSummary = {
  init: function () {
    var modal = document.getElementById("scenarioSummaryModal");
    var title = document.getElementById("scenarioSummaryBot");
    if (!modal || !title) {
      return;
    }

    var stocks = QuietAlpha.BotSummaryStocks.bind(modal.querySelector(".bot-summary-stocks"));
    var summaryOpener = null;

    var fields = {
      tradeStart: "data-trade-start",
      tradeEnd: "data-trade-end",
      tradeDays: "data-trade-days",
      totalBuy: "data-total-buy",
      marketValue: "data-market-value",
      virtualStart: "data-virtual-start",
      virtualBalance: "data-virtual-balance",
      virtualValue: "data-virtual-value"
    };

    function close() {
      stocks.cancel();
      modal.classList.remove("on");
      if (summaryOpener) summaryOpener.focus();
    }

    modal.addEventListener("click", function (event) {
      if (event.target === modal) {
        close();
      }
    });
    var closeBtn = modal.querySelector(".close");
    if (closeBtn) {
      closeBtn.addEventListener("click", close);
    }
    modal.addEventListener("keydown", function (event) {
      if (event.key === "Escape") { event.preventDefault(); close(); }
      if (event.key === "Tab") {
        var buttons = Array.from(modal.querySelectorAll("button:not(:disabled)"));
        var first = buttons[0], last = buttons[buttons.length - 1];
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
      }
    });

    document.querySelectorAll(".js-scenario-summary").forEach(function (btn) {
      btn.addEventListener("click", function () {
        summaryOpener = btn;
        title.textContent = btn.getAttribute("data-bot-name") || "";
        Object.keys(fields).forEach(function (key) {
          var cell = modal.querySelector('[data-field="' + key + '"]');
          if (cell) {
            cell.textContent = btn.getAttribute(fields[key]) || "-";
          }
        });
        modal.classList.add("on");
        stocks.load(btn.getAttribute("data-trades-url"));
        if (closeBtn) closeBtn.focus();
      });
    });
  }
};

QuietAlpha.BotDetail = {
  init: function () {
    var modal = document.getElementById("tradeModal");
    var title = document.getElementById("tradeModalBot");
    var quoteAt = document.getElementById("tradeModalQuoteAt");
    var body = document.getElementById("tradeModalBody");
    var chartPopup = document.getElementById("tradeChartPopup");
    if (!modal || !title || !body) {
      return;
    }

    var chart = chartPopup && QuietAlpha.BotTradeChart.bind(chartPopup);
    var currentTrades = [];
    var detailRequest = 0;
    var opener = null;
    var tradeBox = modal.querySelector(".trade-box");
    var tradeHead = tradeBox && tradeBox.querySelector("h2");
    bindDraggable(tradeBox, tradeHead);

    function setQuoteAt(value) {
      if (!quoteAt) {
        return;
      }
      quoteAt.textContent = value ? "현재가 업데이트 시각 " + value : "";
    }

    function resetTradeBox() {
      if (!tradeBox) {
        return;
      }
      tradeBox.classList.remove("dragging");
      tradeBox.style.position = "";
      tradeBox.style.margin = "";
      tradeBox.style.left = "";
      tradeBox.style.top = "";
      tradeBox.style.width = "";
    }

    function close() {
      detailRequest++;
      modal.classList.remove("on");
      resetTradeBox();
      if (chart) {
        chart.close();
      }
    }

    modal.addEventListener("click", function (event) {
      if (event.target === modal) {
        close();
      }
    });
    var closeBtn = modal.querySelector(".close");
    if (closeBtn) {
      closeBtn.addEventListener("click", close);
    }

    body.addEventListener("click", function (event) {
      var btn = event.target.closest(".trade-chart-link");
      if (!btn || !chart) {
        return;
      }
      event.preventDefault();
      event.stopPropagation();
      var row = btn.closest(".trade-row");
      if (!row || !row.tradeRecord) return;
      modal.classList.remove("on");
      resetTradeBox();
      chart.open(row.tradeRecord, currentTrades, title.textContent, opener);
    });

    document.querySelectorAll(".js-bot-detail").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var request = ++detailRequest;
        opener = btn;
        currentTrades = [];
        if (chart) chart.close();
        var name = btn.getAttribute("data-bot-name") || "";
        var url = btn.getAttribute("data-trades-url");
        title.textContent = name;
        setQuoteAt("");
        body.textContent = "불러오는 중...";
        modal.classList.add("on");
        if (!url) {
          body.textContent = "거래내역 주소를 찾을 수 없습니다.";
          return;
        }
        fetch(url)
          .then(function (res) {
            if (!res.ok) {
              throw new Error("조회에 실패했습니다.");
            }
            return res.json();
          })
          .then(function (data) {
            if (request !== detailRequest) return;
            var trades = Array.isArray(data) ? data : (data && data.trades) || [];
            currentTrades = trades;
            setQuoteAt(data && data.currentPriceUpdatedAt);
            render(body, trades);
          })
          .catch(function () {
            if (request !== detailRequest) return;
            setQuoteAt("");
            body.textContent = "거래내역을 불러오지 못했습니다.";
          });
      });
    });
  }
};

function createChartLink() {
  var btn = document.createElement("button");
  btn.type = "button";
  btn.className = "link trade-chart-link";
  btn.textContent = "Chart";
  return btn;
}

function isEmptyDisplay(value) {
  return value == null || value === "" || value === "—";
}

function createField(label, value, options) {
  var opts = options || {};
  var field = document.createElement("div");
  field.className = "trade-field";
  if (opts.className) {
    field.classList.add(opts.className);
  }
  if (!opts.keep && isEmptyDisplay(value)) {
    field.classList.add("is-empty");
  }

  var k = document.createElement("span");
  k.className = "trade-k";
  k.textContent = label;

  var v = document.createElement("span");
  v.className = "trade-v";
  field.appendChild(k);
  field.appendChild(v);

  if (opts.chart) {
    var num = document.createElement("span");
    num.textContent = isEmptyDisplay(value) ? "—" : value;
    v.appendChild(num);
    v.appendChild(createChartLink());
    return field;
  }

  if (opts.valueClass) {
    v.classList.add(opts.valueClass);
  }
  v.textContent = isEmptyDisplay(value) ? "—" : value;
  return field;
}

function render(body, trades) {
  body.replaceChildren();
  if (!trades || trades.length === 0) {
    var empty = document.createElement("p");
    empty.className = "small";
    empty.textContent = "이 봇의 거래내역이 아직 없습니다.";
    body.appendChild(empty);
    return;
  }

  var head = document.createElement("div");
  head.className = "trade-row trade-head";
  ["종목명", "종목코드", "종목 선정 이유", "구매단가", "구매수", "현재가", "등락률", "구매총액", "현가치", "구매일시"].forEach(function (label) {
    var col = document.createElement("div");
    col.textContent = label;
    head.appendChild(col);
  });
  body.appendChild(head);

  trades.forEach(function (trade) {
    var row = document.createElement("div");
    row.className = "trade-row";
    row.tradeRecord = trade;

    var name = document.createElement("div");
    name.className = "trade-name";
    var nameStrong = document.createElement("b");
    nameStrong.textContent = trade.symbolName || "—";
    name.appendChild(nameStrong);

    var symbol = document.createElement("div");
    symbol.className = "trade-symbol";
    symbol.textContent = trade.symbol || "—";

    var reason = document.createElement("div");
    reason.className = "trade-reason small";
    reason.textContent = trade.selectReason || "";

    row.appendChild(name);
    row.appendChild(symbol);
    row.appendChild(reason);
    row.appendChild(createField("구매단가", trade.buyPriceDisplay));
    row.appendChild(createField("구매수", trade.buyQtyDisplay));
    row.appendChild(createField("현재가", trade.lastPriceDisplay, {
      className: "trade-last",
      keep: true,
      chart: true
    }));
    row.appendChild(createField("등락률", trade.changePctDisplay, {
      valueClass: trade.changeClass || ""
    }));
    row.appendChild(createField("구매총액", trade.buyAmountDisplay));
    row.appendChild(createField("현가치", trade.marketValueDisplay));
    row.appendChild(createField("구매일시", trade.buyAtDisplay));
    body.appendChild(row);
  });
}

function bindDraggable(el, handle) {
  if (!el || !handle) {
    return;
  }

  var dragging = false;
  var startX = 0;
  var startY = 0;
  var origLeft = 0;
  var origTop = 0;

  function point(event) {
    if (event.touches && event.touches[0]) {
      return { x: event.touches[0].clientX, y: event.touches[0].clientY };
    }
    return { x: event.clientX, y: event.clientY };
  }

  function onMove(event) {
    if (!dragging) {
      return;
    }
    event.preventDefault();
    var p = point(event);
    var left = origLeft + (p.x - startX);
    var top = origTop + (p.y - startY);
    var maxLeft = Math.max(8, window.innerWidth - el.offsetWidth - 8);
    el.style.left = Math.min(Math.max(8, left), maxLeft) + "px";
    el.style.top = Math.min(Math.max(8, top), window.innerHeight - 48) + "px";
  }

  function stopDrag() {
    if (!dragging) {
      return;
    }
    dragging = false;
    el.classList.remove("dragging");
    document.removeEventListener("mousemove", onMove);
    document.removeEventListener("mouseup", stopDrag);
    document.removeEventListener("touchmove", onMove);
    document.removeEventListener("touchend", stopDrag);
  }

  function startDrag(event) {
    if (event.target.closest(".close") || event.target.closest(".trade-chart-link")) {
      return;
    }
    var p = point(event);
    var rect = el.getBoundingClientRect();
    dragging = true;
    startX = p.x;
    startY = p.y;
    origLeft = rect.left;
    origTop = rect.top;
    el.classList.add("dragging");
    el.style.position = "fixed";
    el.style.margin = "0";
    el.style.left = rect.left + "px";
    el.style.top = rect.top + "px";
    el.style.width = rect.width + "px";
    document.addEventListener("mousemove", onMove);
    document.addEventListener("mouseup", stopDrag);
    document.addEventListener("touchmove", onMove, { passive: false });
    document.addEventListener("touchend", stopDrag);
    event.preventDefault();
  }

  handle.addEventListener("mousedown", startDrag);
  handle.addEventListener("touchstart", startDrag, { passive: false });
}

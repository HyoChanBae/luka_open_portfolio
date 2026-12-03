window.QuietAlpha = window.QuietAlpha || {};

QuietAlpha.LongInvestment = {
  init: function () {
    var root = document.getElementById("lt-app");
    var journal = document.getElementById("ij-app");
    if (!root || !journal) {
      return;
    }

    var $ = function (id) {
      return document.getElementById(id);
    };
    var fx = 1350;
    var storageKey = "quietalpha-long-v1";
    var sellTarget = null;
    var loadedHorizon = "";
    var profile = null;
    var portfolio = QuietAlpha.LongInvestmentPortfolio.create(root);
    var linkedHoldings = QuietAlpha.LongInvestmentHoldings.create(root);
    $("lt-linked-refresh").addEventListener("click", function () { linkedHoldings.refresh(); });
    var linkedActive = false;
    var profiles = {
      long: {
        storageKey: "quietalpha-long-v1",
        title: "장기 투자",
        sub: "시간과 함께 주식을 모아가는 투자 여정을 기록해보세요. 현금 관리, 목표 주식 수, 매도 기록까지 한눈에 확인할 수 있습니다.",
        plan: "장기 투자 계획",
        period: "장기 투자 연수",
        unit: "년",
        goalLead: "목표 장기 투자 연수와 목표 장기 주식 수를 정하고, 모아가며 비교합니다.",
        goalHint: "장기적인 투자 목표를 설정하고 진행 상황을 확인합니다."
      },
      mid: {
        storageKey: "quietalpha-mid-v2",
        title: "중기 투자",
        sub: "실적을 확인하며 주식을 모아가는 중기 여정을 기록해보세요. 현금 관리, 목표 주식 수, 매도 기록까지 한눈에 확인할 수 있습니다.",
        plan: "중기 투자 계획",
        period: "중기 투자 기간",
        unit: "개월",
        goalLead: "목표 중기 투자 기간과 목표 주식 수를 정하고, 실적과 함께 비교합니다.",
        goalHint: "중기 목표를 설정하고 진행 상황을 확인합니다."
      },
      short: {
        storageKey: "quietalpha-short-v2",
        title: "단기 투자",
        sub: "진입과 청산을 나누어 보는 단기 여정을 기록해보세요. 현금 관리, 목표 주식 수, 매도 기록까지 한눈에 확인할 수 있습니다.",
        plan: "단기 투자 계획",
        period: "단기 투자 기간",
        unit: "주",
        goalLead: "목표 단기 투자 기간과 목표 주식 수를 정하고, 청산 조건과 함께 비교합니다.",
        goalHint: "단기 목표를 설정하고 진행 상황을 확인합니다."
      }
    };
    var journalTitle = "투자 기록";
    var journalSub = "생각부터 투자 내역까지, 셀에 바로 기록하세요.";

    function seed(kind) {
      if (kind === "mid") {
        return {
          cash: 3000000,
          principal: 8000000,
          drawdown: 20,
          goalYears: 12,
          goalShares: 120,
          sector: "",
          holdings: [
            { id: "hynix", name: "SK하이닉스", ticker: "000660", market: "한국", sector: "반도체", currency: "KRW", price: 185000, avg: 172000, qty: 20, maxQty: 40, maxDate: "2025-11-02", targetQty: 40, years: 12, memos: ["실적 확인 후 추가", "HBM 수요"] },
            { id: "hyundai", name: "현대차", ticker: "005380", market: "한국", sector: "자동차", currency: "KRW", price: 245000, avg: 268000, qty: 15, maxQty: 30, maxDate: "2025-08-14", targetQty: 25, years: 9, memos: ["실적 발표 대기"] },
            { id: "msft", name: "마이크로소프트", ticker: "MSFT", market: "미국", sector: "기술", currency: "USD", price: 420, avg: 380, qty: 8, maxQty: 12, maxDate: "2025-06-20", targetQty: 15, years: 12, memos: ["클라우드 실적"] },
            { id: "naver", name: "NAVER", ticker: "035420", market: "한국", sector: "인터넷", currency: "KRW", price: 198000, avg: 175000, qty: 10, maxQty: 18, maxDate: "2025-09-01", targetQty: 20, years: 6, memos: [] }
          ],
          sells: [
            { id: "m1", holdingId: "hyundai", name: "현대차", ticker: "005380", date: "2025-10-12", qty: 15, reason: "실적 확인 전 비중 축소", plan: "실적 발표 이후 목표 수량까지 다시 모은다.", large: true },
            { id: "m2", holdingId: "hynix", name: "SK하이닉스", ticker: "000660", date: "2025-07-03", qty: 10, reason: "단기 급등 일부 정리", plan: "조정이 오면 12개월 목표까지 재매수한다.", large: false }
          ]
        };
      }
      if (kind === "short") {
        return {
          cash: 1500000,
          principal: 4000000,
          drawdown: 12,
          goalYears: 4,
          goalShares: 80,
          sector: "",
          holdings: [
            { id: "sec-s", name: "삼성전자", ticker: "005930", market: "한국", sector: "반도체", currency: "KRW", price: 72300, avg: 69800, qty: 12, maxQty: 25, maxDate: "2026-09-02", targetQty: 20, years: 3, memos: ["눌림 대기", "분할 청산"] },
            { id: "tsla-s", name: "테슬라", ticker: "TSLA", market: "미국", sector: "기술", currency: "USD", price: 198.25, avg: 214, qty: 8, maxQty: 15, maxDate: "2026-08-18", targetQty: 12, years: 2, memos: ["이벤트 전 비중"] },
            { id: "kakao", name: "카카오", ticker: "035720", market: "한국", sector: "인터넷", currency: "KRW", price: 41200, avg: 38900, qty: 12, maxQty: 20, maxDate: "2026-09-10", targetQty: 18, years: 4, memos: ["단기 박스권"] }
          ],
          sells: [
            { id: "sh1", holdingId: "sec-s", name: "삼성전자", ticker: "005930", date: "2026-09-15", qty: 13, reason: "단기 목표 달성 후 일부 청산", plan: "다음 눌림에서 목표 수량까지 다시 모은다.", large: true },
            { id: "sh2", holdingId: "tsla-s", name: "테슬라", ticker: "TSLA", date: "2026-08-28", qty: 7, reason: "이벤트 전 비중 축소", plan: "변동성이 줄어들면 다시 진입한다.", large: false }
          ]
        };
      }
      return { cash: 0, principal: 0, drawdown: 47, goalYears: 0, goalShares: 0,
        sector: "", holdings: [], sells: [] };
    }

    var state = seed("long");

    function horizonKey() {
      if (location.hash === "#mid") {
        return "mid";
      }
      if (location.hash === "#short") {
        return "short";
      }
      if (location.hash === "#long") {
        return "long";
      }
      return "";
    }

    function applyProfile(kind) {
      profile = profiles[kind];
      storageKey = profile.storageKey;
      $("lt-years-col").textContent = profile.period;
      $("lt-years-label").textContent = "목표 " + profile.period;
      $("lt-goal-years").setAttribute("aria-label", "목표 " + profile.period);
      $("lt-years-unit").textContent = profile.unit;
      $("lt-years-caption").textContent = "목표 " + profile.period;
      $("lt-years-unit-view").textContent = profile.unit;
      var shareLabel = "목표 " + profile.title.replace(" 투자", "") + " 주식 수 (전체)";
      $("lt-shares-label").textContent = shareLabel;
      $("lt-shares-caption").textContent = shareLabel;
      $("lt-goal-shares").setAttribute("aria-label", shareLabel);
      $("lt-holdings-lead").textContent = "현재 보유 중인 종목의 수량, 평균단가, 수익률을 확인하고 " + profile.title + " 목표를 설정할 수 있습니다.";
      $("lt-goal-lead").textContent = profile.goalLead;
      $("lt-goal-hint").textContent = profile.goalHint;
      $("lt-add-years-label").textContent = profile.period;
      var planButton = $("lt-open-goal");
      if (planButton) {
        planButton.textContent = profile.plan;
      }
    }

    function loadState(kind) {
      applyProfile(kind);
      state = seed(kind);
      try {
        var saved = JSON.parse(localStorage.getItem(storageKey) || "null");
        if (kind === "long") {
          var display = JSON.parse(localStorage.getItem("quietalpha-long-display-v1") || "null") || saved;
          if (display && Number.isFinite(Number(display.drawdown))) state.drawdown = Math.max(0, Math.min(100, Number(display.drawdown)));
        } else if (saved && Array.isArray(saved.holdings) && Array.isArray(saved.sells)) {
          state = saved;
        }
      } catch (err) {
        state = seed(kind);
      }
      loadedHorizon = kind;
    }

    function persist() {
      if (loadedHorizon === "long") {
        localStorage.setItem("quietalpha-long-display-v1", JSON.stringify({ drawdown: state.drawdown }));
      } else {
        localStorage.setItem(storageKey, JSON.stringify(state));
      }
    }

    function esc(value) {
      return String(value == null ? "" : value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function money(value, currency) {
      var formatted = Math.round(value).toLocaleString("ko-KR");
      return currency === "USD" ? formatted + " USD" : formatted + "원";
    }

    function krw(value, currency) {
      return currency === "USD" ? value * fx : value;
    }

    function cls(value) {
      return value > 0 ? "up" : value < 0 ? "down" : "";
    }

    function totals() {
      var market = 0;
      var shares = 0;
      state.holdings.forEach(function (row) {
        market += krw(row.price * row.qty, row.currency);
        shares += Number(row.qty) || 0;
      });
      var profit = market - Number(state.principal || 0);
      var rate = state.principal > 0 ? profit / state.principal * 100 : 0;
      var assets = market + Number(state.cash || 0);
      var weight = assets > 0 ? state.cash / assets * 100 : 0;
      var avoided = Number(state.cash || 0) * Number(state.drawdown || 0) / 100;
      return { market: market, profit: profit, rate: rate, weight: weight, shares: shares, avoided: avoided, assets: assets };
    }

    function visibleHoldings() {
      return state.holdings.filter(function (row) {
        return !state.sector || row.sector === state.sector;
      });
    }

    function fillSector() {
      var select = $("lt-sector");
      var names = [];
      state.holdings.forEach(function (row) {
        if (row.sector && names.indexOf(row.sector) === -1) {
          names.push(row.sector);
        }
      });
      select.replaceChildren();
      var all = document.createElement("option");
      all.value = "";
      all.textContent = "전체 섹터";
      select.append(all);
      names.forEach(function (name) {
        var option = document.createElement("option");
        option.value = name;
        option.textContent = name;
        select.append(option);
      });
      select.value = names.indexOf(state.sector) !== -1 ? state.sector : "";
      state.sector = select.value;
    }

    function renderSpark(rate) {
      var low = -Math.abs(Number(state.drawdown) || 0);
      var high = Math.max(rate, 4);
      var svg = $("lt-spark");
      var steps = 8;
      var coords = [];
      for (var i = 0; i <= steps; i++) {
        var t = i / steps;
        var value = low + (high - low) * Math.pow(t, 1.4);
        var x = 8 + t * 204;
        var y = 54 - ((value - low) / (high - low || 1)) * 44;
        coords.push(x.toFixed(1) + "," + y.toFixed(1));
      }
      var color = rate >= 0 ? "#16a34a" : "#ef4444";
      svg.innerHTML = '<polyline fill="none" stroke="' + color + '" stroke-width="2.5" points="' + coords.join(" ") + '"/>';
      $("lt-high").textContent = (high >= 0 ? "+" : "") + high.toFixed(2) + "%";
      $("lt-high").className = "up";
      $("lt-low").textContent = low.toFixed(2) + "%";
      $("lt-low").className = "down";
    }

    function renderCards() {
      var sum = totals();
      $("lt-drawdown").value = String(loadedHorizon === "long" ? Math.max(0, Math.min(100, Number(state.drawdown) || 0)) : state.drawdown);
      if (loadedHorizon === "long") {
        portfolio.render(state.drawdown);
        return;
      } else {
        $("lt-cash").value = Math.round(state.cash).toLocaleString("ko-KR");
        $("lt-principal").value = Math.round(state.principal).toLocaleString("ko-KR");
        $("lt-avoided").textContent = "+" + money(sum.avoided, "KRW");
        $("lt-avoided").className = "lt-gain";
        $("lt-market").textContent = money(sum.market, "KRW");
        $("lt-profit").textContent = (sum.profit > 0 ? "+" : "") + money(sum.profit, "KRW");
        $("lt-profit").className = "lt-gain " + cls(sum.profit);
        $("lt-return").textContent = (sum.rate > 0 ? "+" : "") + sum.rate.toFixed(2) + "%";
        $("lt-return").className = "lt-gain lt-rate " + cls(sum.rate);
        $("lt-return-hero").textContent = (sum.rate > 0 ? "+" : "") + sum.rate.toFixed(2) + "%";
        $("lt-return-hero").className = "lt-hero " + cls(sum.rate);
        $("lt-weight").textContent = sum.weight.toFixed(1) + "%";
        $("lt-donut").style.setProperty("--p", String(Math.max(0, Math.min(100, sum.weight))));
        $("lt-cash-legend").textContent = money(state.cash, "KRW") + " (" + sum.weight.toFixed(0) + "%)";
        $("lt-stock-legend").textContent = money(sum.market, "KRW") + " (" + (100 - sum.weight).toFixed(0) + "%)";
        renderSpark(sum.rate);
      }
      var progress = state.goalShares > 0 ? Math.min(100, sum.shares / state.goalShares * 100) : 0;
      $("lt-years-view").textContent = String(state.goalYears || 0);
      $("lt-shares-view").textContent = Number(state.goalShares || 0).toLocaleString("ko-KR");
      $("lt-goal-years").value = String(state.goalYears || 0);
      $("lt-goal-shares").value = String(state.goalShares || 0);
      $("lt-bar").style.width = progress.toFixed(1) + "%";
      $("lt-progress").textContent = "현재 " + sum.shares.toLocaleString("ko-KR") + "주 / " + Number(state.goalShares || 0).toLocaleString("ko-KR") + "주    " + progress.toFixed(0) + "%";
    }

    function renderHoldings() {
      var body = $("lt-holdings");
      body.replaceChildren();
      var rows = visibleHoldings();
      if (!rows.length) {
        var empty = document.createElement("tr");
        var cell = document.createElement("td");
        cell.colSpan = 13;
        cell.className = "lt-hint";
        cell.textContent = "아직 종목이 없습니다. 종목 추가로 기록을 시작하세요.";
        empty.append(cell);
        body.append(empty);
        return;
      }
      rows.forEach(function (row, index) {
        var value = row.price * row.qty;
        var cost = row.avg * row.qty;
        var profit = value - cost;
        var rate = cost > 0 ? profit / cost * 100 : 0;
        var tr = document.createElement("tr");
        tr.innerHTML =
          "<td>" + (index + 1) + "</td>" +
          "<td><div class='lt-name'><span class='lt-mark' style='background:" + markColor(row.ticker) + "'>" + esc(row.name.slice(0, 1)) + "</span><div>" + esc(row.name) + "<small>" + esc(row.ticker) + " · " + esc(row.market) + "</small></div></div></td>" +
          "<td><input class='lt-cellinput' data-field='price' data-id='" + row.id + "' value='" + row.price + "'/><small class='lt-sub'>" + row.currency + "</small></td>" +
          "<td><input class='lt-cellinput' data-field='qty' data-id='" + row.id + "' value='" + row.qty + "'/></td>" +
          "<td><input class='lt-cellinput' data-field='avg' data-id='" + row.id + "' value='" + row.avg + "'/><small class='lt-sub'>" + row.currency + "</small></td>" +
          "<td>" + money(value, row.currency) + "</td>" +
          "<td class='" + cls(profit) + "'>" + (profit > 0 ? "+" : "") + money(profit, row.currency) + "</td>" +
          "<td class='" + cls(rate) + "'>" + (rate > 0 ? "+" : "") + rate.toFixed(1) + "%</td>" +
          "<td>" + Number(row.maxQty).toLocaleString("ko-KR") + "주<small class='lt-sub'>" + (row.maxDate || "") + "</small></td>" +
          "<td><input class='lt-cellinput' data-field='targetQty' data-id='" + row.id + "' value='" + (row.targetQty || "") + "'/></td>" +
          "<td><input class='lt-cellinput' data-field='years' data-id='" + row.id + "' value='" + (row.years || "") + "'/></td>" +
          "<td><button type='button' class='lt-link' data-memo='" + row.id + "'>메모 (" + (row.memos || []).length + ")</button></td>" +
          "<td><button type='button' class='lt-link' data-sell='" + row.id + "'>매도</button></td>";
        body.append(tr);
      });
    }

    function markColor(ticker) {
      var colors = { AAPL: "#111827", TSLA: "#dc2626", "005930": "#1d4ed8", NVDA: "#16a34a" };
      return colors[ticker] || "#64748b";
    }

    function renderMax() {
      var box = $("lt-max");
      box.replaceChildren();
      state.holdings.forEach(function (row) {
        var line = document.createElement("div");
        line.className = "lt-rowline";
        line.innerHTML = "<div><b>" + esc(row.name) + " (" + esc(row.ticker) + ")</b></div><div><b>" + Number(row.maxQty).toLocaleString("ko-KR") + "주</b><span>" + esc(row.maxDate || "") + "</span></div>";
        box.append(line);
      });
    }

    function renderSells() {
      var box = $("lt-sells");
      var feed = $("lt-trades");
      box.replaceChildren();
      feed.replaceChildren();
      if (!state.sells.length) {
        box.textContent = "아직 매도 기록이 없습니다.";
        feed.textContent = "매도 기록이 없습니다. 보유 종목에서 매도를 남기면 이유와 다시 모아갈 계획이 여기에 쌓입니다.";
        return;
      }
      state.sells.forEach(function (sell) {
        var line = document.createElement("div");
        line.className = "lt-sellline";
        line.innerHTML = "<div><span>" + esc(sell.date) + "</span><b>" + esc(sell.name) + "</b><span>" + esc(sell.reason) + "</span></div><b>" + Number(sell.qty).toLocaleString("ko-KR") + "주</b>";
        box.append(line);
        var article = document.createElement("article");
        article.innerHTML = "<h3>" + esc(sell.date) + " · " + esc(sell.name) + " " + Number(sell.qty).toLocaleString("ko-KR") + "주" + (sell.large ? "<span class='lt-badge'>대량 청산</span>" : "") + "</h3><p>매도 이유: " + esc(sell.reason) + "</p><p>다시 모아갈 계획: " + esc(sell.plan) + "</p>";
        feed.append(article);
      });
    }

    function renderCopy() {
      if (loadedHorizon === "long") {
        return;
      }
      var sum = totals();
      $("lt-cash-copy").innerHTML =
        "<p>보유 현금 <strong>" + money(state.cash, "KRW") + "</strong>, 실제 투자 총액 <strong>" + money(state.principal, "KRW") + "</strong>입니다.</p>" +
        "<p>가정 하락률 " + state.drawdown + "%라면, 현금을 주식에 넣지 않아 피한 손실은 <strong>+" + money(sum.avoided, "KRW") + "</strong>입니다. 마이너스 장에서는 이 금액을 인버스 수익처럼 읽어 두면, 팔지 않고 수량을 모아가는 쪽이 더 또렷해집니다.</p>" +
        "<p>달러 종목은 1달러 = " + fx.toLocaleString("ko-KR") + "원으로 평가금액에 합산합니다.</p>";
      $("lt-report").innerHTML =
        "<p>현재 평가금액은 <strong>" + money(sum.market, "KRW") + "</strong>이고, 투자 원금 대비 수익률은 <strong class='" + cls(sum.rate) + "'>" + (sum.rate > 0 ? "+" : "") + sum.rate.toFixed(2) + "%</strong>입니다.</p>" +
        "<p>현금 비중은 " + sum.weight.toFixed(1) + "%입니다. 시장이 " + state.drawdown + "% 빠질 때 현금은 그대로라, 지켜 둔 금액 <strong>+" + money(sum.avoided, "KRW") + "</strong>을 얻은 수익처럼 기록합니다.</p>" +
        "<p>보유 주식 수 합계는 " + sum.shares.toLocaleString("ko-KR") + "주이고, 목표 " + Number(state.goalShares).toLocaleString("ko-KR") + "주까지 " + state.goalYears + profile.unit + "을 보고 모읍니다.</p>";
    }

    function render() {
      if (loadedHorizon === "long") {
        renderCards();
        linkedHoldings.render();
        renderLinkedTradeLinks();
        return;
      }
      fillSector();
      renderCards();
      renderHoldings();
      renderMax();
      renderSells();
      renderCopy();
    }

    function renderLinkedTradeLinks() {
      ["lt-sells", "lt-trades"].forEach(function (id) {
        var box = $(id);
        var note = document.createElement("p");
        note.className = "lt-hint";
        note.textContent = "실제계좌의 매수·매도 기록은 전체 탭에서 확인할 수 있습니다.";
        var link = document.createElement("a");
        link.className = "lt-btn";
        link.href = root.getAttribute("data-accounts-url");
        link.textContent = "전체에서 기록 보기";
        box.replaceChildren(note, link);
      });
    }

    function numberOf(value) {
      var n = Number(String(value).replace(/,/g, ""));
      return Number.isFinite(n) && n >= 0 ? n : 0;
    }

    $("lt-cash").onchange = function () {
      if (loadedHorizon === "long") return;
      state.cash = numberOf($("lt-cash").value);
      persist();
      render();
    };
    $("lt-principal").onchange = function () {
      if (loadedHorizon === "long") return;
      state.principal = numberOf($("lt-principal").value);
      persist();
      render();
    };
    $("lt-drawdown").onchange = function () {
      state.drawdown = numberOf($("lt-drawdown").value);
      if (loadedHorizon === "long") state.drawdown = Math.min(100, state.drawdown);
      persist();
      render();
    };
    $("lt-goal-years").onchange = function () {
      if (loadedHorizon === "long") return;
      state.goalYears = numberOf($("lt-goal-years").value);
      persist();
      render();
    };
    $("lt-goal-shares").onchange = function () {
      if (loadedHorizon === "long") return;
      state.goalShares = numberOf($("lt-goal-shares").value);
      persist();
      render();
    };
    $("lt-sector").onchange = function () {
      if (loadedHorizon === "long") return;
      state.sector = $("lt-sector").value;
      persist();
      renderHoldings();
    };
    $("lt-holdings").addEventListener("change", function (event) {
      if (loadedHorizon === "long") return;
      var input = event.target.closest("[data-field]");
      if (!input) {
        return;
      }
      var row = state.holdings.filter(function (item) {
        return item.id === input.getAttribute("data-id");
      })[0];
      if (!row) {
        return;
      }
      var field = input.getAttribute("data-field");
      var value = numberOf(input.value);
      if (field === "qty" && value > Number(row.maxQty || 0)) {
        row.maxQty = value;
        row.maxDate = new Date().toISOString().slice(0, 10);
      }
      row[field] = value;
      persist();
      render();
    });
    $("lt-holdings").addEventListener("click", function (event) {
      if (loadedHorizon === "long") return;
      var sell = event.target.closest("[data-sell]");
      var memo = event.target.closest("[data-memo]");
      if (sell) {
        sellTarget = sell.getAttribute("data-sell");
        var row = state.holdings.filter(function (item) { return item.id === sellTarget; })[0];
        $("lt-sell-title").textContent = row ? row.name + " 매도 기록" : "매도 기록";
        $("lt-sell-form").reset();
        $("lt-sell").hidden = false;
      }
      if (memo) {
        var holding = state.holdings.filter(function (item) { return item.id === memo.getAttribute("data-memo"); })[0];
        if (!holding) {
          return;
        }
        var text = window.prompt("메모를 추가하세요. 비우면 기존 메모만 유지됩니다.", (holding.memos || []).join("\n"));
        if (text === null) {
          return;
        }
        holding.memos = text.split("\n").map(function (line) { return line.trim(); }).filter(Boolean);
        persist();
        renderHoldings();
      }
    });

    $("lt-sell-form").onsubmit = function (event) {
      event.preventDefault();
      if (loadedHorizon === "long") return;
      var row = state.holdings.filter(function (item) { return item.id === sellTarget; })[0];
      if (!row) {
        return;
      }
      var data = new FormData(event.target);
      var qty = numberOf(data.get("qty"));
      if (qty <= 0 || qty > row.qty) {
        window.alert("매도 수량은 보유 수량 이하로 입력해 주세요.");
        return;
      }
      var before = row.qty;
      row.qty -= qty;
      state.sells.unshift({
        id: "s" + Date.now(),
        holdingId: row.id,
        name: row.name,
        ticker: row.ticker,
        date: new Date().toISOString().slice(0, 10),
        qty: qty,
        reason: String(data.get("reason") || "").trim(),
        plan: String(data.get("plan") || "").trim(),
        large: qty >= before * 0.5
      });
      $("lt-sell").hidden = true;
      persist();
      render();
      showPanel("trades");
    };
    $("lt-sell-cancel").onclick = function () {
      $("lt-sell").hidden = true;
    };
    $("lt-add-open").onclick = function () {
      if (loadedHorizon === "long") return;
      $("lt-add").hidden = false;
    };
    $("lt-add-cancel").onclick = function () {
      $("lt-add").hidden = true;
    };
    $("lt-add-form").onsubmit = function (event) {
      event.preventDefault();
      if (loadedHorizon === "long") return;
      var data = new FormData(event.target);
      var qty = numberOf(data.get("qty"));
      state.holdings.push({
        id: "h" + Date.now(),
        name: String(data.get("name") || "").trim(),
        ticker: String(data.get("ticker") || "").trim(),
        market: String(data.get("market") || "").trim() || "한국",
        sector: String(data.get("sector") || "").trim(),
        currency: data.get("currency") === "USD" ? "USD" : "KRW",
        price: numberOf(data.get("price")),
        avg: numberOf(data.get("avg")),
        qty: qty,
        maxQty: qty,
        maxDate: new Date().toISOString().slice(0, 10),
        targetQty: numberOf(data.get("targetQty")),
        years: numberOf(data.get("years")),
        memos: []
      });
      event.target.reset();
      $("lt-add").hidden = true;
      persist();
      render();
    };
    $("lt-focus-price").onclick = function () {
      if (loadedHorizon === "long") return;
      var input = root.querySelector("[data-field='price']");
      if (input) {
        input.focus();
        input.select();
      }
    };

    function showPanel(name) {
      Array.prototype.forEach.call(document.querySelectorAll(".lt-tab"), function (tab) {
        tab.setAttribute("aria-selected", String(tab.getAttribute("data-panel") === name));
      });
      Array.prototype.forEach.call(document.querySelectorAll(".lt-panel"), function (panel) {
        panel.hidden = panel.getAttribute("data-panel") !== name;
      });
    }

    root.addEventListener("click", function (event) {
      var tab = event.target.closest(".lt-tab");
      if (tab) {
        showPanel(tab.getAttribute("data-panel"));
      }
    });

    var plan = $("lt-open-goal");
    if (plan) {
      plan.onclick = function () {
        if (!horizonKey()) {
          location.hash = "long";
        }
        showPanel("goal");
      };
    }

    function syncPortfolioMode(isLong) {
      root.classList.toggle("lt-linked", isLong);
      root.querySelectorAll(".lt-linked-only").forEach(function (el) { el.hidden = !isLong; });
      $("lt-action-col").textContent = isLong ? "목표 저장" : "";
      $("lt-add-open").textContent = isLong ? "전체에서 관리" : "+ 종목 추가";
      $("lt-max-title").textContent = isLong ? "기록된 최대 보유 수량" : "종목별 최대 보유 수량 기록";
      $("lt-max-hint").textContent = isLong ? "장기 보유 내역과 저장된 스냅샷 기준입니다. 평가금액(행별 환율로 원화 환산) 상위 5개 종목의 최대·현재 보유 수량을 표시합니다." : "각 종목의 역사적 최대 보유 수량과 시점을 기록합니다.";
      $("lt-sells-title").textContent = isLong ? "실제계좌 매도 이력" : "주요 매도 이력";
      $("lt-sells-hint").textContent = isLong ? "전체 탭에 기록한 매도 내역을 확인합니다." : "큰 비중의 매도(부분/전량) 내역을 기록합니다.";
      $("lt-trades-lead").textContent = isLong ? "실제계좌 기록은 전체 탭에서 관리합니다." : "많이 청산한 구간은 매도 이유와 다시 모아갈 계획을 함께 남깁니다.";
      if (isLong) {
        $("lt-holdings-lead").textContent = "전체 탭에 저장한 실제계좌 중 장기 종목입니다. 같은 종목·통화는 합산하고 평균단가는 수량 가중평균으로 표시합니다.";
        $("lt-add").hidden = true;
        $("lt-sell").hidden = true;
      }
      $("lt-cash-label").textContent = isLong ? "보유현금(남은 계획금액)" : "보유 현금";
      $("lt-principal-label").textContent = isLong ? "총 투자원금(계획금액)" : "총 투자 원금";
      $("lt-cash").readOnly = isLong;
      $("lt-principal").readOnly = isLong;
      $("lt-cash").setAttribute("aria-label", $("lt-cash-label").textContent);
      $("lt-principal").setAttribute("aria-label", $("lt-principal-label").textContent);
      $("lt-stock-label").textContent = isLong ? "구매금액" : "투자 금액";
      $("lt-avoided-label").textContent = isLong ? "현금 유지 시 예상 손실 회피액 (가정)" : "현금으로 피한 예상 손실";
      $("lt-avoided-hint").textContent = isLong ? "남은 계획금액에 가정 하락률을 적용한 참고값이며 실제 수익이 아닙니다." : "하락장에서 현금은 줄지 않습니다. 피한 손실을 수익처럼 기록합니다.";
      if (!isLong) {
        $("lt-return-title").textContent = "누적 수익률 (전체)";
        $("lt-donut").classList.remove("is-unknown");
        $("lt-donut").removeAttribute("aria-label");
        $("lt-spark").hidden = false;
        $("lt-spark").setAttribute("aria-hidden", "true");
        $("lt-spark").removeAttribute("aria-label");
      }
    }

    function syncView() {
      var key = horizonKey();
      var on = !!key;
      document.documentElement.classList.toggle("lt-boot", on);
      journal.hidden = on;
      root.hidden = !on;
      root.classList.toggle("on", on);
      if (plan) {
        plan.hidden = !on;
      }
      if (on) {
        if (key !== loadedHorizon) {
          loadState(key);
        }
      }
      syncPortfolioMode(key === "long");
      if (key === "long" && !linkedActive) {
        linkedActive = true;
        portfolio.activate(state.drawdown);
        linkedHoldings.activate();
      } else if (key !== "long" && linkedActive) {
        linkedActive = false;
        portfolio.deactivate();
        linkedHoldings.deactivate();
      }
      if (on) {
        render();
      }
      var heading = document.querySelector(".title h1");
      var sub = document.querySelector(".title p");
      if (heading && sub) {
        heading.textContent = on ? profile.title : journalTitle;
        sub.textContent = on ? profile.sub : journalSub;
      }
      ["long", "mid", "short"].forEach(function (name) {
        var link = $("nav-" + name);
        if (link) {
          link.classList.toggle("active", name === key);
        }
      });
    }

    window.addEventListener("hashchange", syncView);
    syncView();
  }
};

QuietAlpha.LongInvestment.init();

window.QuietAlpha = window.QuietAlpha || {};

QuietAlpha.InvestmentPlan = {
  init: function () {
    var root = document.getElementById("plan-studio");
    if (!root) {
      return;
    }

    var q = function (selector) {
      return root.querySelector(selector);
    };

    var sectors = {
      robot: {
        name: "로봇",
        title: "로봇의 확산, 부품과 자동화에서 찾기",
        thesis: "로봇 도입이 확대되면 핵심 부품과 산업 자동화 기업의 수요가 함께 성장할 것이다.",
        support: "양산 계약 · 실제 출하량 · 고객사 확대",
        risk: "도입 지연 또는 양산 계약 취소가 반복되는 경우",
        mid: "실증 사업이 양산과 반복 매출로 이어지는지 확인한다.",
        parts: ["감속기·구동계", "센서·제어", "산업 자동화"],
        positive: "제조업체의 로봇 도입 확대 계획 발표",
        negative: "로봇 실증 프로젝트의 양산 전환 지연",
        check: "발표된 도입 계획과 확정 발주를 구분",
        metric: "양산 계약과 출하량",
        question: "기술 시연이 실제 주문으로 이어질까요?"
      },
      semi: {
        name: "반도체",
        title: "AI 반도체 성장, 공급망에서 찾기",
        thesis: "AI 연산 수요가 확대되면 메모리와 첨단 패키징 등 관련 공급망 투자가 이어질 것이다.",
        support: "고객 주문 · 설비 가동률 · 이익률",
        risk: "주문 감소 또는 공급 과잉이 반복 확인되는 경우",
        mid: "주문 증가가 출하량과 이익률 개선으로 이어지는지 확인한다.",
        parts: ["메모리", "첨단 패키징", "장비·소재"],
        positive: "AI 반도체 공급망 증설 계획 발표",
        negative: "일부 고객사의 주문 일정 조정",
        check: "증설 계획과 실제 고객 수요를 대조",
        metric: "출하량과 이익률",
        question: "수요 확대가 수익성으로 이어질까요?"
      },
      power: {
        name: "전력 인프라",
        title: "AI 성장, 전력 인프라에서 찾기",
        thesis: "데이터센터의 전력 수요가 늘면 전력망과 전력 설비 투자가 장기적으로 확대될 것이다.",
        support: "실제 수주 · 설비 투자 집행 · 이익 전환",
        risk: "주요 투자 취소 또는 수요 둔화가 반복되는 경우",
        mid: "수주가 매출과 이익으로 이어지는지 확인한다.",
        parts: ["전력 설비", "전력 공급", "냉각 설비"],
        positive: "데이터센터 전력 설비 투자 확대 발표",
        negative: "대형 데이터센터 프로젝트 일정 지연",
        check: "발표 규모와 실제 발주 규모의 차이를 확인",
        metric: "수주와 매출 전환",
        question: "수주가 실제 실적으로 이어질까요?"
      }
    };

    var sector = "robot";
    var plan = "short";
    var tab = "roadmap";
    var STORAGE_KEY = "quietalpha-planner-v1";
    var states = {};
    var storageError = "";

    try {
      var saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
      Object.keys(sectors).forEach(function (sid) {
        ["short", "mid", "long"].forEach(function (period) {
          var key = sid + "-" + period;
          var item = saved && saved[key];
          if (item && typeof item.note === "string") {
            states[key] = {
              note: item.note,
              draft: item.note,
              applied: item.applied === true,
              savedAt: typeof item.savedAt === "string" ? item.savedAt : ""
            };
          }
        });
      });
    } catch (error) {
      storageError = "브라우저 저장소를 읽을 수 없습니다. 이 창에서만 유지됩니다.";
    }

    function persist() {
      try {
        var payload = {};
        Object.keys(states).forEach(function (key) {
          var item = states[key];
          payload[key] = {
            note: item.note,
            applied: item.applied,
            savedAt: item.savedAt
          };
        });
        localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
        storageError = "";
        return true;
      } catch (error) {
        storageError = "저장 실패: 브라우저 저장소를 사용할 수 없습니다. 이 창에서만 유지됩니다.";
        return false;
      }
    }

    function reviewItem() {
      if (plan === "short") {
        return "진입 근거·청산 기준·보유 기한 사전 확인";
      }
      return "종목별 " + sectors[sector].metric + " 정기 점검";
    }

    function state() {
      var key = sector + "-" + plan;
      if (!states[key]) {
        states[key] = { applied: false, note: "", draft: "", savedAt: "" };
      }
      return states[key];
    }

    var memoPrompts = {
      short: {
        title: "단기 전략 메모",
        hint: "진입 이유, 관심 가격대, 청산 조건, 보유 기한을 기록하세요.",
        placeholder: "진입 이유: \n진입·청산 조건: \n보유 기한: \n다음 확인: "
      },
      mid: {
        title: "중기 전략 메모",
        hint: "예상하는 실적 변화와 확인할 이벤트, 비중 조절 조건을 기록하세요.",
        placeholder: "기대하는 변화: \n확인할 실적·이벤트: \n비중 조절 조건: \n다음 확인: "
      },
      long: {
        title: "장기 전략 메모",
        hint: "투자 가설, 장기 성장 근거, 생각을 바꿀 조건을 기록하세요.",
        placeholder: "장기 투자 가설: \n성장 근거: \n가설이 무너지는 조건: \n다음 확인: "
      }
    };

    function memoStatus() {
      var st = state();
      if (storageError) {
        q("#ps-memo-status").textContent = storageError;
        return;
      }
      if (st.draft !== st.note) {
        q("#ps-memo-status").textContent = "저장하지 않은 변경 · 화면 전환 시 초안 유지";
        return;
      }
      q("#ps-memo-status").textContent = st.savedAt
        ? "저장됨 · " + st.savedAt
        : "아직 작성한 메모가 없습니다.";
    }

    function renderMemo() {
      var st = state();
      var prompt = memoPrompts[plan];
      var periodLabel = plan === "short" ? "단기" : plan === "mid" ? "중기" : "장기";
      q("#ps-memo-title").textContent = prompt.title;
      q("#ps-memo-scope").textContent = sectors[sector].name + " · " + periodLabel;
      q("#ps-memo-hint").textContent = prompt.hint;
      q("#ps-memo").placeholder = prompt.placeholder;
      q("#ps-memo").value = st.draft;
      memoStatus();
    }

    function periodLabel() {
      if (plan === "long") {
        return "장기 · 3–5년";
      }
      if (plan === "mid") {
        return "중기 · 6–12개월";
      }
      return "단기 · 수일–4주";
    }

    function renderNews(s) {
      var items = [
        [s.positive, "가설 지지", ""],
        [s.negative, "반대 근거 · 검토 필요", "warning"]
      ];
      q("#ps-body").innerHTML = "<h3>" + s.name + " · 내 계획과 연결된 뉴스</h3>" + items.map(function (item, index) {
        var extra = index === 0 ? s.check : "개별 사례인지 산업 전체의 변화인지 확인";
        return '<article class="evidence"><span class="tag ' + item[2] + '">' + item[1] +
          '</span><span class="label">　가상 뉴스 · 예시 0' + (index + 1) + "</span><h4>" + item[0] +
          "</h4><p>연결된 가설: " + s.thesis + '</p><div class="label">추가 확인 · ' + extra + "</div></article>";
      }).join("");
    }

    function renderStocks(s) {
      var letters = ["A", "B", "C"];
      q("#ps-body").innerHTML = "<h3>" + s.name + " · 세부 분야별 종목 후보</h3>" + s.parts.map(function (part, index) {
        return '<button type="button" class="stock" data-stock="' + index + '">종목 ' + letters[index] + " · " + part +
          "<span>" + s.name + " / " + part + " · 관련 사업과 실적 확인 중</span></button>";
      }).join("") + '<div class="stock-detail" id="ps-stock-detail">종목을 선택하면 이 섹터에 포함한 이유와 확인할 근거가 표시됩니다.</div>';

      root.querySelectorAll("[data-stock]").forEach(function (button) {
        button.onclick = function () {
          var part = s.parts[Number(button.dataset.stock)];
          q("#ps-stock-detail").textContent = part + " 분야 후보 · 연결 이유: " + s.name +
            " 산업 확대와 연관된 사업을 검토합니다. 확인할 근거: 관련 매출 비중, " + s.metric +
            ". 보류 조건: 사업 연관성이 낮거나 가격 부담이 큰 경우.";
        };
      });
    }

    function renderRoadmap(s, st) {
      var extra = st.applied
        ? '<div class="step"><span class="eyebrow">추가된 검토 항목</span><p>' + reviewItem() + "</p></div>"
        : "";
      q("#ps-body").innerHTML = "<h3>" + s.name + " · 큰 방향을 실행 단계로</h3>" +
        '<div class="step"><span class="eyebrow">장기 · 3–5년</span><p>' + s.thesis + "</p></div>" +
        '<div class="step"><span class="eyebrow">중기 · 6–12개월</span><p>' + s.mid + "</p></div>" +
        '<div class="step"><span class="eyebrow">다음 검토</span><p>' + s.metric +
        ' 관련 근거 수집</p><span class="muted">지지 근거와 반대 근거를 함께 기록</span></div>' + extra;
    }

    function renderShortRoadmap(s, st) {
      var extra = st.applied
        ? '<div class="stock-detail">추가된 검토 항목 · ' + reviewItem() + "</div>"
        : "";
      q("#ps-body").innerHTML = "<h3>" + s.name + " · 단기 실행 체크리스트</h3>" +
        '<div class="step"><span class="eyebrow">상위 계획과 연결</span><p>' + s.thesis +
        '</p><span class="muted">단기 거래도 같은 투자 가설 안에서 검토</span></div>' +
        '<div class="step"><span class="eyebrow">01 · 이벤트 확인</span><p>' + s.metric +
        ' 관련 발표와 일정을 확인합니다.</p><span class="muted">이벤트 일시 미등록 · 발표 전후 변동성 확인</span></div>' +
        '<div class="step"><span class="eyebrow">02 · 진입 조건</span><p>관심 가격대 도달 후 가격·거래량 조건을 함께 확인합니다.</p><span class="muted">진입 가격 · 거래량 기준 · 투입 한도 설정 필요</span></div>' +
        '<div class="step"><span class="eyebrow">03 · 청산 조건</span><p>진입 근거가 무너지거나 사전에 정한 손실·목표 기준에 도달하면 청산을 검토합니다.</p><span class="muted">손실 한도 · 목표 가격 · 분할 청산 기준 설정 필요</span></div>' +
        '<div class="step"><span class="eyebrow">04 · 시간 제한</span><p>보유 기한까지 기대한 흐름이 없으면 종료 여부를 검토합니다.</p><span class="muted">보유 기한 설정 필요 · 손실을 이유로 장기 계획으로 자동 전환하지 않음</span></div>' +
        extra;
    }

    function render() {
      var s = sectors[sector];
      var st = state();
      q("#ps-period").textContent = s.name + " / " + periodLabel();
      q("#ps-title").textContent = plan === "long"
        ? s.title
        : plan === "mid"
          ? s.name + ", 기대를 실적으로 확인하기"
          : s.name + ", 조건이 맞을 때 실행하기";
      q("#ps-desc").textContent = "섹터 → 투자 계획 → 종목 → 뉴스와 근거";
      q("#ps-thesis").textContent = plan === "long"
        ? s.thesis
        : plan === "mid"
          ? s.mid
          : "상위 투자 가설에 연결된 후보 중, 이벤트와 가격·거래량 조건이 함께 확인되는 경우에만 진입을 검토한다.";
      q("#ps-support").textContent = plan === "short"
        ? "이벤트 원문 · 가격 흐름 · 거래량 · 시장 방향"
        : s.support;
      q("#ps-break").textContent = plan === "short"
        ? "진입 근거 무효화 · 사전 청산 기준 도달 · 보유 기한 만료"
        : s.risk;
      q("#ps-status").textContent = st.applied ? "v2 · 수정 반영" : "v1 · 합의된 계획";

      root.querySelectorAll("[data-sector]").forEach(function (button) {
        button.setAttribute("aria-pressed", String(button.dataset.sector === sector));
      });

      root.querySelectorAll("[data-plan]").forEach(function (button) {
        button.setAttribute("aria-pressed", String(button.dataset.plan === plan));
        if (button.dataset.plan === "long") {
          button.innerHTML = "장기 · " + s.name + "<small>3–5년 · 큰 방향과 가설</small>";
        } else if (button.dataset.plan === "mid") {
          button.innerHTML = "중기 · 실적 확인<small>6–12개월 · 실행과 검증</small>";
        } else {
          button.innerHTML = "단기 · 진입과 청산<small>수일–4주 · 조건과 이벤트</small>";
        }
      });

      root.querySelectorAll("[data-tab]").forEach(function (button) {
        button.setAttribute("aria-pressed", String(button.dataset.tab === tab));
      });

      q(".ai h3").textContent = plan === "short" ? "진입 전에 청산 조건부터 정할까요?" : s.question;
      q(".ai p").textContent = plan === "short"
        ? "섹터의 장기 전망과 별개로, 이번 거래의 진입 근거와 종료 조건을 확인합니다."
        : "산업의 성장 기대와 개별 기업의 성과를 함께 확인해 보세요.";
      q(".ai-note").innerHTML = "<strong>계획 수정 제안</strong><br>종목별 " + s.metric + "을 정기 검토 항목에 추가합니다.";
      q("#ps-review").textContent = st.applied ? "반영된 수정안 보기" : "수정안 비교하기";
      q(".overview h3").textContent = plan === "short" ? "이번 단기 전략의 원칙" : "우리가 세운 투자 가설";
      renderMemo();

      if (tab === "news") {
        renderNews(s);
      }
      if (tab === "stocks") {
        renderStocks(s);
      }
      if (tab === "roadmap") {
        renderRoadmap(s, st);
      }

      if (plan === "short") {
        q(".ai-note").innerHTML = "<strong>계획 수정 제안</strong><br>" + reviewItem() + " 항목을 추가합니다.";
        if (tab === "roadmap") {
          renderShortRoadmap(s, st);
        }
        if (tab === "stocks") {
          var note = document.createElement("p");
          note.className = "muted";
          note.textContent = "단기 후보 · 진입 조건 미설정 · 매수 신호 아님";
          q("#ps-body h3").after(note);
        }
      }
    }

    root.querySelectorAll("[data-sector]").forEach(function (button) {
      button.onclick = function () {
        sector = button.dataset.sector;
        q("#ps-dialog").hidden = true;
        render();
      };
    });

    root.querySelectorAll("[data-plan]").forEach(function (button) {
      button.onclick = function () {
        plan = button.dataset.plan;
        q("#ps-dialog").hidden = true;
        render();
      };
    });

    root.querySelectorAll("[data-tab]").forEach(function (button) {
      button.onclick = function () {
        tab = button.dataset.tab;
        render();
      };
    });

    q("#ps-review").onclick = function () {
      var dialog = q("#ps-dialog");
      var s = sectors[sector];
      var st = state();
      var planName = plan === "long" ? "장기" : plan === "mid" ? "중기" : "단기";
      dialog.hidden = false;
      dialog.innerHTML = "<h3>" + s.name + " · " + planName + " 수정안</h3>" +
        '<div class="rules"><div><strong>현재</strong>투자 가설 정기 점검</div><div><strong>' +
        (st.applied ? "반영된 항목" : "추가 제안") + "</strong>" + reviewItem() + "</div></div>" +
        (st.applied
          ? '<p class="muted">사용자 확인 후 반영됨 · v2</p>'
          : '<p class="muted ps-note">선택한 섹터의 계획에만 반영됩니다.</p><button type="button" class="primary" id="ps-apply">검토 항목에 추가</button>');
      if (!st.applied) {
        q("#ps-apply").onclick = function () {
          st.applied = true;
          persist();
          render();
          dialog.innerHTML = "<h3>계획에 반영했습니다</h3><p>" + s.name + " · " + reviewItem() +
            '</p><span class="muted">v2 · 현재 브라우저에서 적용</span>';
        };
      }
    };

    q("#ps-talk").onclick = function () {
      q("#ps-memo").focus();
    };

    q("#ps-memo").oninput = function () {
      state().draft = q("#ps-memo").value;
      memoStatus();
    };

    q("#ps-memo-save").onclick = function () {
      var st = state();
      st.draft = q("#ps-memo").value;
      st.note = st.draft;
      st.savedAt = new Date().toLocaleString("ko-KR", {
        hour: "2-digit",
        minute: "2-digit",
        timeZone: "Asia/Seoul"
      }) + " (한국 시간)";
      persist();
      memoStatus();
    };

    render();
  }
};

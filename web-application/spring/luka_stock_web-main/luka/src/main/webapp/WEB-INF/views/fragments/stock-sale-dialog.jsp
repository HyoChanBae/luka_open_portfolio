<%@ page pageEncoding="UTF-8" %>
<dialog class="aa-history-dialog aa-sale-dialog" id="aa-sale-dialog" aria-labelledby="aa-sale-title"
        data-api-url="<c:url value='/api/stock-accounts/sales'/>" data-account-div="${accountDiv}">
    <div class="aa-history-head"><h3 id="aa-sale-title">보유 종목 매도</h3><button type="button" class="aa-btn" id="aa-sale-close">닫기</button></div>
    <p class="aa-history-note">가장 최근에 등록한 보유 내역부터 차감합니다. 잔량이 0이 된 행은 아래 보유 내역 표에서 삭제됩니다.</p>
    <form id="aa-sale-form">
        <div class="aa-sale-fields">
            <label id="aa-sale-division-label" hidden>계좌 구분<select id="aa-sale-division"><option value="REAL">실제 계좌</option><option value="SCENARIO">가상 계좌</option></select></label>
            <label class="aa-sale-wide">매도할 종목<select id="aa-sale-stock" required><option value="">종목 선택</option></select></label>
            <div class="aa-sale-available"><span>매도 가능 수량</span><strong id="aa-sale-available">—</strong></div>
        </div>
        <p class="aa-sale-status" id="aa-sale-load-status" role="status" hidden></p>
        <p class="aa-sale-validation" id="aa-sale-context-note" hidden></p>
        <div class="aa-sale-fields">
            <label>매도 수량<div class="aa-sale-quantity"><input id="aa-sale-quantity" type="number" min="0.00000001" step="any" inputmode="decimal" required><button type="button" class="aa-btn" id="aa-sale-all">전량</button></div></label>
            <label>주당 매도가 <span class="aa-sale-currency">USD</span><input id="aa-sale-price" type="number" min="0" step="any" inputmode="decimal" required></label>
            <label>매도 시점 환율 · 원/통화<input id="aa-sale-fx" type="number" min="0.00000001" step="any" inputmode="decimal" placeholder="실제 매도 시점 환율" required></label>
            <label>매도일시 · 한국시간<input id="aa-sale-executed" type="datetime-local" step="1" required></label>
        </div>
        <p class="aa-sale-validation" id="aa-sale-validation" aria-live="polite"></p>
        <p class="aa-sale-estimate" id="aa-sale-estimate">종목과 매도 수량을 선택해 주세요.</p>
        <div class="aa-sale-preview-head"><h4>보유 수량 차감 미리보기</h4><span>최근 등록순</span></div>
        <div class="aa-sale-scroll" tabindex="0" role="region" aria-label="최근 등록 내역부터 매도 수량 차감 미리보기">
            <table class="aa-sale-table"><thead><tr><th>등록일시 · 한국시간</th><th>증권사</th><th>보유 수량</th><th>차감 수량</th><th>남은 수량</th><th>처리</th></tr></thead><tbody id="aa-sale-preview"><tr><td colspan="6" class="aa-sale-empty">종목을 선택해 주세요.</td></tr></tbody></table>
        </div>
        <p class="aa-sale-status" id="aa-sale-status" role="status" aria-live="polite" hidden></p>
        <div class="aa-sale-actions"><span>보유 내역에 매도를 기록하고 수량을 반영합니다.</span><button type="submit" class="aa-btn primary" id="aa-sale-submit">매도 실행</button></div>
    </form>
    <details class="aa-sale-history" id="aa-sale-history-details"><summary>매도 기록</summary><p class="aa-history-note">매도한 내역과 실현손익은 보유 행이 삭제되어도 기록에 남습니다.</p><p id="aa-sale-history-status" class="aa-sale-status" role="status" hidden></p><div class="aa-sale-scroll"><table class="aa-sale-table"><thead><tr><th>매도일시 · 한국시간</th><th>종목</th><th>수량</th><th>매도가</th><th>실현손익 · USD</th><th>환산손익 · KRW</th></tr></thead><tbody id="aa-sale-history"></tbody></table></div></details>
</dialog>

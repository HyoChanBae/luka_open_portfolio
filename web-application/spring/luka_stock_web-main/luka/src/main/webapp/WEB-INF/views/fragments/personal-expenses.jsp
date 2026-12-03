<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<div id="personal-expense-modal" class="modal" data-api="<c:url value='/api/personal-expenses'/>">
    <section class="modalbox expense-dialog" role="dialog" aria-modal="true" aria-labelledby="expense-title">
        <button type="button" class="close" id="expense-close" aria-label="개인지출 닫기">×</button>
        <h2 id="expense-title">개인지출</h2>
        <p class="small">지출 내역과 금액, 날짜를 기록하세요.</p>
        <form id="expense-form" class="expense-form">
            <label>개인지출내역<input id="expense-description" required maxlength="500" placeholder="예: 식비, 교통비" autocomplete="off"></label>
            <div class="expense-fields">
                <label>개인지출금액 (원)<input id="expense-amount" type="number" required min="1" max="999999999999" step="1" inputmode="numeric" placeholder="예: 15000"></label>
                <label>날짜<input id="expense-date" type="date" required min="1900-01-01" max="9999-12-31"></label>
            </div>
            <button type="submit" class="btn primary" id="expense-save">저장</button>
        </form>
        <p id="expense-message" role="status" aria-live="polite"></p>
        <div class="expense-list-heading"><h3>개인지출내역</h3><strong id="expense-total"></strong></div>
        <div id="expense-list" class="expense-list" aria-live="polite"></div>
    </section>
</div>

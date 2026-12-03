<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fn" uri="jakarta.tags.functions" %>
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1"/>
    <title>Luka — 회원가입</title>
    <link rel="stylesheet" href="<c:url value='/resources/css/base.css'/>"/>
    <link rel="stylesheet" href="<c:url value='/resources/css/auth.css'/>"/>
</head>
<body class="auth-body">
<main class="auth-card">
    <p class="auth-brand">Luka</p>
    <h1>회원가입</h1>
    <p class="auth-lead">아이디와 비밀번호만 있으면 가입할 수 있습니다. 이메일은 선택입니다.</p>
    <c:if test="${not empty error}">
        <p class="auth-error"><c:out value="${error}"/></p>
    </c:if>
    <form method="post" action="<c:url value='/signup'/>" autocomplete="off">
        <label>
            아이디
            <input name="userId" value="${fn:escapeXml(userId)}" autocomplete="off" required>
        </label>
        <label>
            비밀번호
            <input type="password" name="password" autocomplete="new-password" required>
        </label>
        <label>
            비밀번호 확인
            <input type="password" name="passwordConfirm" autocomplete="new-password" required>
        </label>
        <label>
            이름
            <input name="displayName" value="${fn:escapeXml(displayName)}" autocomplete="off">
        </label>
        <label>
            이메일
            <input type="email" name="email" value="${fn:escapeXml(email)}" autocomplete="off">
        </label>
        <button type="submit">가입하고 시작하기</button>
    </form>
    <p class="auth-switch">이미 계정이 있나요? <a href="<c:url value='/login'/>">로그인</a></p>
</main>
</body>
</html>

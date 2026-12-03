<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fn" uri="jakarta.tags.functions" %>
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8"/>
    <meta name="viewport" content="width=device-width, initial-scale=1"/>
    <title>Luka — 로그인</title>
    <link rel="stylesheet" href="<c:url value='/resources/css/base.css'/>"/>
    <link rel="stylesheet" href="<c:url value='/resources/css/auth.css'/>"/>
</head>
<body class="auth-body">
<main class="auth-card">
    <p class="auth-brand">Luka</p>
    <h1>로그인</h1>
    <c:if test="${not empty error}">
        <p class="auth-error"><c:out value="${error}"/></p>
    </c:if>
    <form method="post" action="<c:url value='/login'/>">
        <label>
            아이디
            <input name="userId" value="${fn:escapeXml(userId)}" autocomplete="username" required>
        </label>
        <label>
            비밀번호
            <input type="password" name="password" autocomplete="current-password" required>
        </label>
        <button type="submit">로그인</button>
    </form>
    <p class="auth-switch">계정이 없나요? <a href="<c:url value='/signup'/>">회원가입</a></p>
</main>
</body>
</html>

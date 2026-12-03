package com.example.auth;

import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

public final class LoginSession {
    public static final String USER_ID = "loginUserId";
    public static final String USER_KEY = "loginUserKey";
    public static final String DISPLAY_NAME = "loginDisplayName";

    private LoginSession() {
    }

    public static void save(HttpServletRequest request, UserAccount account) {
        HttpSession previous = request.getSession(false);
        if (previous != null) {
            previous.invalidate();
        }
        HttpSession session = request.getSession(true);
        session.setAttribute(USER_ID, account.userId());
        session.setAttribute(USER_KEY, account.userKey());
        session.setAttribute(DISPLAY_NAME, account.displayName() == null ? account.userId() : account.displayName());
    }

    public static void clear(HttpServletRequest request) {
        HttpSession session = request.getSession(false);
        if (session != null) {
            session.invalidate();
        }
    }

    public static boolean isLoggedIn() {
        return userId() != null;
    }

    public static String userId() {
        HttpSession session = session(false);
        if (session == null) {
            return null;
        }
        Object value = session.getAttribute(USER_ID);
        return value == null ? null : value.toString();
    }

    public static long userKey() {
        HttpSession session = session(false);
        if (session == null) {
            return 0L;
        }
        Object value = session.getAttribute(USER_KEY);
        return value instanceof Number number ? number.longValue() : 0L;
    }

    private static HttpSession session(boolean create) {
        ServletRequestAttributes attributes = (ServletRequestAttributes) RequestContextHolder.getRequestAttributes();
        if (attributes == null) {
            return null;
        }
        return attributes.getRequest().getSession(create);
    }
}

package com.example.repository;

import com.example.auth.UserAccount;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public class UserRepository {
    private final JdbcTemplate jdbcTemplate;

    public UserRepository(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public UserAccount findByUserId(String userId) {
        List<UserAccount> rows = jdbcTemplate.query("""
                SELECT USER_KEY, USER_ID, PASSWORD_HASH, DISPLAY_NAME, STATUS
                FROM LUKA_USER
                WHERE UPPER(USER_ID) = UPPER(?)
                ORDER BY USER_KEY
                LIMIT 1
                """, (rs, rowNum) -> new UserAccount(
                rs.getLong("USER_KEY"),
                rs.getString("USER_ID"),
                rs.getString("PASSWORD_HASH"),
                rs.getString("DISPLAY_NAME"),
                rs.getString("STATUS")
        ), userId);
        return rows.isEmpty() ? null : rows.get(0);
    }

    public void insert(String userId, String passwordHash, String displayName, String email) {
        Long userKey = jdbcTemplate.queryForObject(
                "SELECT LUKA_USER_KEY_SEQ.NEXTVAL", Long.class);
        if (userKey == null) throw new IllegalStateException("회원 번호를 생성하지 못했습니다.");
        jdbcTemplate.update("""
                INSERT INTO LUKA_USER
                    (USER_KEY, USER_ID, PASSWORD_HASH, DISPLAY_NAME, EMAIL, STATUS, CREATED_AT, UPDATED_AT)
                VALUES (?, ?, ?, ?, ?, 'ACTIVE', CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP())
                """, userKey, userId, passwordHash, displayName, email);
    }

    public void touchLogin(long userKey) {
        jdbcTemplate.update("""
                UPDATE LUKA_USER
                SET LAST_LOGIN_AT = CURRENT_TIMESTAMP()
                WHERE USER_KEY = ?
                """, userKey);
    }
}

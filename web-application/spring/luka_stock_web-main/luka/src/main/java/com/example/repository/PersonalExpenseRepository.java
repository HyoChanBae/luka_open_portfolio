package com.example.repository;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import java.math.BigDecimal;
import java.sql.Date;
import java.time.LocalDate;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Repository
public class PersonalExpenseRepository {
    private final JdbcTemplate jdbc;
    public PersonalExpenseRepository(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    public List<Map<String, Object>> findAll(String owner) {
        return jdbc.query("""
                SELECT EXPENSE_ID, DESCRIPTION, AMOUNT_KRW, EXPENSE_DATE
                FROM PERSONAL_EXPENSES
                WHERE USER_ID = ? ORDER BY EXPENSE_DATE DESC, CREATED_AT DESC, EXPENSE_ID
                """, (rs, n) -> {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("id", rs.getString("EXPENSE_ID"));
            row.put("description", rs.getString("DESCRIPTION"));
            row.put("amountKrw", rs.getBigDecimal("AMOUNT_KRW"));
            row.put("expenseDate", rs.getDate("EXPENSE_DATE").toLocalDate().toString());
            return row;
        }, owner);
    }

    public void insert(String owner, String id, String description, BigDecimal amount, LocalDate date) {
        jdbc.update("""
                INSERT INTO PERSONAL_EXPENSES
                    (EXPENSE_ID, USER_ID, DESCRIPTION, AMOUNT_KRW, EXPENSE_DATE)
                SELECT ?, ?, ?, ?, ?
                WHERE NOT EXISTS (SELECT 1 FROM PERSONAL_EXPENSES
                                  WHERE EXPENSE_ID = ? AND USER_ID = ?)
                """, id, owner, description, amount, Date.valueOf(date), id, owner);
    }
}

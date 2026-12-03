package com.example.repository;

import com.example.auth.LoginSession;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

import java.math.BigDecimal;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** User-specific goals for REAL account holdings classified as LONG. No runtime DDL. */
@Repository
public class LongInvestmentRepository {
    private final JdbcTemplate jdbc;

    public LongInvestmentRepository(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public record Goal(String stockKey, BigDecimal targetQuantity, Integer targetYears,
                       String sector, String memo, String updatedAt) {}

    public record PortfolioGoal(BigDecimal targetQuantity, Integer targetYears, String updatedAt) {}

    public record SnapshotQuantity(long snapshotId, String snapshotAt, String marketScope,
                                   String shortCode, String stockName, String currencyCode,
                                   BigDecimal quantity) {}

    /** Rechecked so manually applying the DDL takes effect without an application restart. */
    public boolean goalsReady() {
        owner();
        Integer count = jdbc.queryForObject("""
                SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = CURRENT_SCHEMA() AND (
                    (TABLE_NAME = 'LONG_INVESTMENT_STOCK_GOALS'
                     AND COLUMN_NAME IN ('USER_ID', 'STOCK_KEY', 'TARGET_QUANTITY', 'TARGET_YEARS',
                                         'SECTOR', 'MEMO', 'UPDATED_AT'))
                    OR (TABLE_NAME = 'LONG_INVESTMENT_PORTFOLIO_GOALS'
                        AND COLUMN_NAME IN ('USER_ID', 'TARGET_QUANTITY', 'TARGET_YEARS', 'UPDATED_AT')))
                """, Integer.class);
        return Integer.valueOf(11).equals(count);
    }

    public Map<String, Goal> stockGoals() {
        String owner = owner();
        List<Goal> goals = jdbc.query("""
                SELECT STOCK_KEY, TARGET_QUANTITY, TARGET_YEARS, SECTOR, MEMO,
                       TO_VARCHAR(UPDATED_AT, 'YYYY-MM-DD HH24:MI:SS.FF9') AS UPDATED_AT_KST
                FROM LONG_INVESTMENT_STOCK_GOALS
                WHERE USER_ID = ?
                QUALIFY ROW_NUMBER() OVER (
                    PARTITION BY USER_ID, STOCK_KEY
                    ORDER BY UPDATED_AT DESC NULLS LAST, TARGET_QUANTITY DESC NULLS LAST,
                             TARGET_YEARS DESC NULLS LAST, SECTOR DESC NULLS LAST, MEMO DESC NULLS LAST) = 1
                ORDER BY STOCK_KEY
                """, (rs, row) -> {
            BigDecimal years = rs.getBigDecimal("TARGET_YEARS");
            return new Goal(rs.getString("STOCK_KEY"), rs.getBigDecimal("TARGET_QUANTITY"),
                    years == null ? null : years.intValueExact(), rs.getString("SECTOR"),
                    rs.getString("MEMO"), rs.getString("UPDATED_AT_KST"));
        }, owner);
        Map<String, Goal> result = new LinkedHashMap<>();
        for (Goal goal : goals) result.put(goal.stockKey(), goal);
        return Collections.unmodifiableMap(result);
    }

    public PortfolioGoal portfolioGoal() {
        String owner = owner();
        List<PortfolioGoal> goals = jdbc.query("""
                SELECT TARGET_QUANTITY, TARGET_YEARS,
                       TO_VARCHAR(UPDATED_AT, 'YYYY-MM-DD HH24:MI:SS.FF9') AS UPDATED_AT_KST
                FROM LONG_INVESTMENT_PORTFOLIO_GOALS
                WHERE USER_ID = ?
                QUALIFY ROW_NUMBER() OVER (
                    PARTITION BY USER_ID
                    ORDER BY UPDATED_AT DESC NULLS LAST, TARGET_QUANTITY DESC NULLS LAST,
                             TARGET_YEARS DESC NULLS LAST) = 1
                """, (rs, row) -> {
            BigDecimal years = rs.getBigDecimal("TARGET_YEARS");
            return new PortfolioGoal(rs.getBigDecimal("TARGET_QUANTITY"),
                    years == null ? null : years.intValueExact(), rs.getString("UPDATED_AT_KST"));
        }, owner);
        return goals.isEmpty() ? null : goals.get(0);
    }

    public void saveStockGoal(String stockKey, BigDecimal targetQuantity, Integer targetYears,
                              String sector, String memo) {
        String owner = owner();
        jdbc.update("""
                MERGE INTO LONG_INVESTMENT_STOCK_GOALS T
                USING (SELECT CAST(? AS VARCHAR(100)) AS USER_ID, CAST(? AS VARCHAR(64)) AS STOCK_KEY,
                              CAST(? AS NUMBER(28,8)) AS TARGET_QUANTITY,
                              CAST(? AS NUMBER(4,0)) AS TARGET_YEARS,
                              CAST(? AS VARCHAR(100)) AS SECTOR, CAST(? AS VARCHAR(2000)) AS MEMO) S
                ON T.USER_ID = S.USER_ID AND T.STOCK_KEY = S.STOCK_KEY
                WHEN MATCHED THEN UPDATE SET TARGET_QUANTITY = S.TARGET_QUANTITY,
                    TARGET_YEARS = S.TARGET_YEARS, SECTOR = S.SECTOR, MEMO = S.MEMO,
                    UPDATED_AT = CONVERT_TIMEZONE('Asia/Seoul', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ
                WHEN NOT MATCHED THEN INSERT
                    (USER_ID, STOCK_KEY, TARGET_QUANTITY, TARGET_YEARS, SECTOR, MEMO, UPDATED_AT)
                VALUES (S.USER_ID, S.STOCK_KEY, S.TARGET_QUANTITY, S.TARGET_YEARS, S.SECTOR, S.MEMO,
                        CONVERT_TIMEZONE('Asia/Seoul', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ)
                """, owner, stockKey, targetQuantity, targetYears, sector, memo);
    }

    public void savePortfolioGoal(BigDecimal targetQuantity, Integer targetYears) {
        String owner = owner();
        jdbc.update("""
                MERGE INTO LONG_INVESTMENT_PORTFOLIO_GOALS T
                USING (SELECT CAST(? AS VARCHAR(100)) AS USER_ID,
                              CAST(? AS NUMBER(28,8)) AS TARGET_QUANTITY,
                              CAST(? AS NUMBER(4,0)) AS TARGET_YEARS) S
                ON T.USER_ID = S.USER_ID
                WHEN MATCHED THEN UPDATE SET TARGET_QUANTITY = S.TARGET_QUANTITY,
                    TARGET_YEARS = S.TARGET_YEARS,
                    UPDATED_AT = CONVERT_TIMEZONE('Asia/Seoul', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ
                WHEN NOT MATCHED THEN INSERT (USER_ID, TARGET_QUANTITY, TARGET_YEARS, UPDATED_AT)
                VALUES (S.USER_ID, S.TARGET_QUANTITY, S.TARGET_YEARS,
                        CONVERT_TIMEZONE('Asia/Seoul', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ)
                """, owner, targetQuantity, targetYears);
    }

    /** One bulk read; the service sums lots per snapshot and stock before finding a maximum. */
    public List<SnapshotQuantity> snapshotQuantities() {
        String owner = owner();
        return jdbc.query("""
                SELECT H.SNAPSHOT_ID,
                       TO_VARCHAR(CONVERT_TIMEZONE('America/Los_Angeles', 'Asia/Seoul', H.SNAPSHOT_AT),
                                  'YYYY-MM-DD HH24:MI') AS SNAPSHOT_AT_KST,
                       L.MARKET_SCOPE, L.SHORT_CODE, L.STOCK_NAME, L.CURRENCY_CODE, L.QUANTITY
                FROM PORTFOLIO_SNAPSHOT_LINE L
                JOIN PORTFOLIO_SNAPSHOT H ON H.SNAPSHOT_ID = L.SNAPSHOT_ID
                WHERE H.USER_ID = ? AND H.ACCOUNT_DIV = 'REAL' AND L.INVESTMENT_TERM = 'LONG'
                ORDER BY H.SNAPSHOT_AT, H.SNAPSHOT_ID
                """, (rs, row) -> new SnapshotQuantity(rs.getLong("SNAPSHOT_ID"),
                rs.getString("SNAPSHOT_AT_KST"), rs.getString("MARKET_SCOPE"),
                rs.getString("SHORT_CODE"), rs.getString("STOCK_NAME"),
                rs.getString("CURRENCY_CODE"), rs.getBigDecimal("QUANTITY")), owner);
    }

    private String owner() {
        String owner = LoginSession.userId();
        if (owner == null || owner.isBlank()) throw new IllegalStateException("로그인이 필요합니다.");
        return owner;
    }
}

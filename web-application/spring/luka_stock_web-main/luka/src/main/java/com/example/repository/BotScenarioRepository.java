package com.example.repository;

import com.example.model.BotRank;
import com.example.model.BotTrade;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

import java.sql.Date;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.List;

@Repository
public class BotScenarioRepository {

    private static final DateTimeFormatter BUY_AT_FORMAT =
            DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");

    private final JdbcTemplate jdbcTemplate;

    public BotScenarioRepository(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public List<BotRank> findLeague() {
        return jdbcTemplate.query(
                """
                SELECT
                    ROW_NUMBER() OVER (ORDER BY CUM_RETURN DESC NULLS LAST) AS RANK_NO,
                    BOT_ID,
                    BOT_CODE,
                    BOT_NAME,
                    DESCRIPTION,
                    MODEL_TYPE,
                    DAILY_RETURN,
                    CUM_RETURN,
                    TRADE_START_DATE,
                    TRADE_END_DATE,
                    TRADE_DAYS,
                    VIRTUAL_CASH,
                    VIRTUAL_START_AMOUNT,
                    TOTAL_BUY_AMOUNT,
                    MARKET_VALUE,
                    VIRTUAL_VALUE
                FROM (
                    SELECT
                        inner_league.*,
                        CASE
                            WHEN VIRTUAL_START_AMOUNT IS NULL OR VIRTUAL_START_AMOUNT = 0 THEN NULL
                            ELSE (VIRTUAL_VALUE / VIRTUAL_START_AMOUNT - 1) * 100
                        END AS CUM_RETURN
                    FROM (
                    SELECT
                        b.BOT_ID,
                        b.BOT_CODE,
                        b.BOT_NAME,
                        b.DESCRIPTION,
                        b.MODEL_TYPE,
                        p.DAILY_RETURN,
                        a.TRADE_START_DATE,
                        a.TRADE_END_DATE,
                        COALESCE(
                            a.TRADE_DAYS,
                            DATEDIFF('day', a.TRADE_START_DATE, COALESCE(a.TRADE_END_DATE, CURRENT_DATE())) + 1
                        ) AS TRADE_DAYS,
                        CASE
                            WHEN a.VIRTUAL_START_AMOUNT IS NULL THEN NULL
                            ELSE a.VIRTUAL_START_AMOUNT - COALESCE(trades.TOTAL_BUY_AMOUNT, 0)
                        END AS VIRTUAL_CASH,
                        a.VIRTUAL_START_AMOUNT,
                        COALESCE(trades.TOTAL_BUY_AMOUNT, 0) AS TOTAL_BUY_AMOUNT,
                        COALESCE(trades.MARKET_VALUE, 0) AS MARKET_VALUE,
                        CASE
                            WHEN a.VIRTUAL_START_AMOUNT IS NULL THEN NULL
                            ELSE a.VIRTUAL_START_AMOUNT
                                - COALESCE(trades.TOTAL_BUY_AMOUNT, 0)
                                + COALESCE(trades.MARKET_VALUE, 0)
                        END AS VIRTUAL_VALUE
                    FROM BOT_SENARIO b
                    JOIN BOT_PERF_DAILY_SENARIO p
                        ON p.BOT_ID = b.BOT_ID
                    LEFT JOIN BOT_SENARIO_ACCOUNT a
                        ON a.BOT_ID = b.BOT_ID
                    LEFT JOIN (
                        SELECT
                            BOT_ID,
                            SUM(BUY_PRICE * BUY_QTY) AS TOTAL_BUY_AMOUNT,
                            SUM(CURRENT_PRICE * BUY_QTY) AS MARKET_VALUE
                        FROM (
                            SELECT
                                t.BOT_ID,
                                t.TRADE_ID,
                                t.BUY_PRICE,
                                t.BUY_QTY,
                                q.CURRENT_PRICE
                            FROM BOT_TRADE_SENARIO t
                            LEFT JOIN (
                                SELECT SYMBOL, CURRENT_PRICE
                                FROM BOT_TRADE_CURRENT_INFO
                                QUALIFY ROW_NUMBER() OVER (
                                    PARTITION BY TRIM(TO_VARCHAR(SYMBOL))
                                    ORDER BY UPDATE_DT DESC NULLS LAST, CREATE_DT DESC NULLS LAST
                                ) = 1
                            ) q
                                ON (
                                    TRIM(TO_VARCHAR(q.SYMBOL)) = TRIM(TO_VARCHAR(t.SYMBOL))
                                    OR SPLIT_PART(TRIM(TO_VARCHAR(q.SYMBOL)), '.', 1) = TRIM(TO_VARCHAR(t.SYMBOL))
                                    OR TRIM(TO_VARCHAR(q.SYMBOL)) = SPLIT_PART(TRIM(TO_VARCHAR(t.SYMBOL)), '.', 1)
                                )
                            QUALIFY ROW_NUMBER() OVER (
                                PARTITION BY t.TRADE_ID
                                ORDER BY q.CURRENT_PRICE DESC NULLS LAST
                            ) = 1
                        ) trade_rows
                        GROUP BY BOT_ID
                    ) trades
                        ON trades.BOT_ID = b.BOT_ID
                    WHERE b.IS_ACTIVE = 'Y'
                    QUALIFY ROW_NUMBER() OVER (
                        PARTITION BY b.BOT_CODE
                        ORDER BY p.PERF_DATE DESC, b.BOT_ID
                    ) = 1
                    ) inner_league
                ) league
                ORDER BY RANK_NO
                """,
                (rs, i) -> new BotRank(
                        rs.getLong("BOT_ID"),
                        rs.getInt("RANK_NO"),
                        rs.getString("BOT_CODE"),
                        rs.getString("BOT_NAME"),
                        rs.getString("DESCRIPTION"),
                        rs.getString("MODEL_TYPE"),
                        toDouble(rs.getObject("DAILY_RETURN")),
                        toDouble(rs.getObject("CUM_RETURN")),
                        toLocalDate(rs.getDate("TRADE_START_DATE")),
                        toLocalDate(rs.getDate("TRADE_END_DATE")),
                        toInteger(rs.getObject("TRADE_DAYS")),
                        toDouble(rs.getObject("VIRTUAL_CASH")),
                        toDouble(rs.getObject("VIRTUAL_START_AMOUNT")),
                        toDouble(rs.getObject("TOTAL_BUY_AMOUNT")),
                        toDouble(rs.getObject("MARKET_VALUE")),
                        toDouble(rs.getObject("VIRTUAL_VALUE"))
                )
        );
    }

    public List<BotTrade> findTrades(long botId) {
        return jdbcTemplate.query(
                """
                SELECT
                    t.TRADE_ID,
                    t.BOT_ID,
                    t.SYMBOL,
                    COALESCE(t.SYMBOL_NAME, q.SYMBOL_NAME) AS SYMBOL_NAME,
                    t.SELECT_REASON,
                    t.BUY_PRICE,
                    t.BUY_QTY,
                    TO_VARCHAR(t.BUY_AT) AS BUY_AT,
                    q.CURRENT_PRICE
                FROM BOT_TRADE_SENARIO t
                LEFT JOIN (
                    SELECT SYMBOL, SYMBOL_NAME, CURRENT_PRICE
                    FROM BOT_TRADE_CURRENT_INFO
                    QUALIFY ROW_NUMBER() OVER (
                        PARTITION BY TRIM(TO_VARCHAR(SYMBOL))
                        ORDER BY UPDATE_DT DESC NULLS LAST, CREATE_DT DESC NULLS LAST
                    ) = 1
                ) q
                    ON (
                        TRIM(TO_VARCHAR(q.SYMBOL)) = TRIM(TO_VARCHAR(t.SYMBOL))
                        OR SPLIT_PART(TRIM(TO_VARCHAR(q.SYMBOL)), '.', 1) = TRIM(TO_VARCHAR(t.SYMBOL))
                        OR TRIM(TO_VARCHAR(q.SYMBOL)) = SPLIT_PART(TRIM(TO_VARCHAR(t.SYMBOL)), '.', 1)
                    )
                WHERE t.BOT_ID = ?
                QUALIFY ROW_NUMBER() OVER (
                    PARTITION BY t.TRADE_ID
                    ORDER BY q.CURRENT_PRICE DESC NULLS LAST
                ) = 1
                ORDER BY t.BUY_AT DESC
                """,
                (rs, i) -> new BotTrade(
                        rs.getLong("TRADE_ID"),
                        rs.getLong("BOT_ID"),
                        rs.getString("SYMBOL"),
                        rs.getString("SYMBOL_NAME"),
                        rs.getString("SELECT_REASON"),
                        toDouble(rs.getObject("BUY_PRICE")),
                        parseBuyAt(rs.getString("BUY_AT")),
                        toDouble(rs.getObject("CURRENT_PRICE")),
                        toDouble(rs.getObject("BUY_QTY"))
                ),
                botId
        );
    }

    public LocalDateTime findLatestCurrentPriceUpdateDt() {
        List<LocalDateTime> rows = jdbcTemplate.query(
                """
                SELECT UPDATE_DT
                FROM BOT_TRADE_CURRENT_INFO
                ORDER BY UPDATE_DT DESC
                LIMIT 1
                """,
                (rs, i) -> {
                    Timestamp updatedAt = rs.getTimestamp("UPDATE_DT");
                    return updatedAt == null ? null : updatedAt.toLocalDateTime();
                }
        );
        return rows.isEmpty() ? null : rows.get(0);
    }

    private static Double toDouble(Object value) {
        if (value == null) {
            return null;
        }
        if (value instanceof Number number) {
            return number.doubleValue();
        }
        return Double.valueOf(value.toString());
    }

    private static Integer toInteger(Object value) {
        if (value == null) {
            return null;
        }
        if (value instanceof Number number) {
            return number.intValue();
        }
        return Integer.valueOf(value.toString());
    }

    private static java.time.LocalDate toLocalDate(Date value) {
        return value == null ? null : value.toLocalDate();
    }

    private static LocalDateTime parseBuyAt(String value) {
        if (value == null || value.isBlank()) {
            return null;
        }
        String text = value.trim().replace('T', ' ');
        int yearEnd = text.indexOf('-');
        if (yearEnd != 4) {
            return null;
        }
        int year = Integer.parseInt(text.substring(0, yearEnd));
        if (year < 1970 || year > 2100 || text.length() < 19) {
            return null;
        }
        try {
            return LocalDateTime.parse(text.substring(0, 19), BUY_AT_FORMAT);
        } catch (DateTimeParseException ex) {
            return null;
        }
    }
}

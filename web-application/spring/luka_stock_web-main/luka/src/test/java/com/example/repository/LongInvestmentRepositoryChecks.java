package com.example.repository;

import com.example.auth.LoginSession;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.dao.DataAccessResourceFailureException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import java.lang.reflect.Proxy;
import java.math.BigDecimal;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/** No database connection: checks owner boundaries, optional schema rollout, and nullable goals. */
public class LongInvestmentRepositoryChecks {
    private static final String OWNER = "owner' with a quote";
    private static final String STOCK_KEY = "a".repeat(64);

    private static class FixtureJdbc extends JdbcTemplate {
        int availableColumns, metadataReads, calls;
        String lastSql;
        Object[] lastArgs;
        boolean failMetadata;

        @Override public <T> T queryForObject(String sql, Class<T> type) {
            calls++;
            require(sql.contains("INFORMATION_SCHEMA.COLUMNS"), "readiness uses metadata only");
            metadataReads++;
            if (failMetadata) throw new DataAccessResourceFailureException("fixture metadata outage");
            return type.cast(availableColumns);
        }

        @Override public <T> List<T> query(String sql, RowMapper<T> mapper, Object... args) {
            capture(sql, args);
            require(args.length == 1 && Objects.equals(args[0], OWNER), "reads bind session owner only");
            if (sql.contains("LONG_INVESTMENT_STOCK_GOALS")) {
                require(sql.contains("WHERE USER_ID = ?") && sql.contains("PARTITION BY USER_ID, STOCK_KEY")
                        && sql.contains("QUALIFY ROW_NUMBER()") && sql.contains("UPDATED_AT DESC"),
                        "stock reads are scoped and choose latest physical row");
                return mapped(List.of(row("STOCK_KEY", STOCK_KEY, "TARGET_QUANTITY", new BigDecimal("123.45678901"),
                        "TARGET_YEARS", null, "SECTOR", null, "MEMO", "메모", "UPDATED_AT_KST", "2026-11-11 12:34:56")), mapper);
            }
            if (sql.contains("LONG_INVESTMENT_PORTFOLIO_GOALS")) {
                require(sql.contains("WHERE USER_ID = ?") && sql.contains("PARTITION BY USER_ID")
                        && sql.contains("QUALIFY ROW_NUMBER()"), "portfolio reads scoped and deduplicated");
                return List.of();
            }
            require(sql.contains("H.USER_ID = ?") && sql.contains("H.ACCOUNT_DIV = 'REAL'")
                    && sql.contains("L.INVESTMENT_TERM = 'LONG'"), "snapshot history scopes owner, account, and term");
            require(sql.contains("CONVERT_TIMEZONE('America/Los_Angeles', 'Asia/Seoul', H.SNAPSHOT_AT)"),
                    "snapshot timestamps use established storage timezone");
            return mapped(List.of(row("SNAPSHOT_ID", 42L, "SNAPSHOT_AT_KST", "2026-11-11 03:00",
                    "MARKET_SCOPE", "OVERSEAS", "SHORT_CODE", "IONQ", "STOCK_NAME", "아이온큐",
                    "CURRENCY_CODE", "USD", "QUANTITY", new BigDecimal("0.125"))), mapper);
        }

        @Override public int update(String sql, Object... args) {
            capture(sql, args);
            require(sql.startsWith("MERGE INTO ") && sql.contains("ON T.USER_ID = S.USER_ID"),
                    "writes upsert within authenticated owner");
            require(Objects.equals(args[0], OWNER), "write owner comes from session");
            require(sql.contains("CONVERT_TIMEZONE('Asia/Seoul', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ"),
                    "goal timestamps written in explicit Korean timezone");
            return 1;
        }

        @Override public void execute(String sql) {
            throw new AssertionError("Repository must not execute runtime DDL: " + sql);
        }

        private void capture(String sql, Object[] args) {
            calls++;
            lastSql = sql;
            lastArgs = args;
            require(!sql.contains(OWNER), "owner never interpolated into SQL");
        }
    }

    public static void main(String[] args) {
        FixtureJdbc jdbc = new FixtureJdbc();
        LongInvestmentRepository repository = new LongInvestmentRepository(jdbc);
        try {
            for (String missingOwner : new String[]{null, " "}) {
                bindSession(missingOwner);
                for (Runnable operation : List.<Runnable>of(repository::goalsReady, repository::stockGoals,
                        repository::portfolioGoal, repository::snapshotQuantities,
                        () -> repository.saveStockGoal(STOCK_KEY, null, null, null, null),
                        () -> repository.savePortfolioGoal(null, null))) {
                    boolean rejected = false;
                    try { operation.run(); } catch (IllegalStateException expected) { rejected = true; }
                    require(rejected, "every repository operation requires a logged-in owner");
                }
            }
            require(jdbc.calls == 0, "unauthenticated requests never query database");
            bindSession(OWNER);
            require(!repository.goalsReady(), "missing tables are not ready");
            jdbc.availableColumns = 10;
            require(!repository.goalsReady(), "partial migration is not ready");
            jdbc.availableColumns = 11;
            require(repository.goalsReady() && jdbc.metadataReads == 3, "manual DDL recognized without restarting");
            jdbc.failMetadata = true;
            boolean failureSurfaced = false;
            try { repository.goalsReady(); } catch (DataAccessResourceFailureException expected) { failureSurfaced = true; }
            require(failureSurfaced, "metadata outages are not misreported as missing schema");
            jdbc.failMetadata = false;

            var goal = repository.stockGoals().get(STOCK_KEY);
            require(goal.targetQuantity().equals(new BigDecimal("123.45678901")) && goal.targetYears() == null,
                    "fractional share goals and unset years preserved");
            require(repository.portfolioGoal() == null, "no stored portfolio goal is returned as unset");
            var snapshot = repository.snapshotQuantities().get(0);
            require(snapshot.snapshotId() == 42 && snapshot.quantity().equals(new BigDecimal("0.125")),
                    "fractional snapshot quantity preserved for service aggregation");

            String memo = "사용자 메모 '); DROP TABLE TEST; --";
            repository.saveStockGoal(STOCK_KEY, new BigDecimal("12.50000001"), 10, "반도체", memo);
            require(jdbc.lastSql.contains("AND T.STOCK_KEY = S.STOCK_KEY") && jdbc.lastArgs.length == 6
                    && Objects.equals(jdbc.lastArgs[1], STOCK_KEY) && Objects.equals(jdbc.lastArgs[5], memo)
                    && !jdbc.lastSql.contains(memo), "stock key and free text use bound values");
            repository.saveStockGoal(STOCK_KEY, null, null, null, null);
            require(jdbc.lastArgs[2] == null && jdbc.lastArgs[3] == null && jdbc.lastArgs[4] == null
                    && jdbc.lastArgs[5] == null, "clearing goals persists null instead of sample defaults");
            repository.savePortfolioGoal(new BigDecimal("500.125"), null);
            require(jdbc.lastArgs.length == 3 && jdbc.lastArgs[1].equals(new BigDecimal("500.125"))
                    && jdbc.lastArgs[2] == null, "portfolio uses separate scoped fractional target");
            System.out.println("LongInvestmentRepositoryChecks passed");
        } finally {
            RequestContextHolder.resetRequestAttributes();
        }
    }

    private static void bindSession(String owner) {
        HttpSession session = (HttpSession) Proxy.newProxyInstance(HttpSession.class.getClassLoader(),
                new Class<?>[]{HttpSession.class}, (proxy, method, args) ->
                        method.getName().equals("getAttribute") && LoginSession.USER_ID.equals(args[0]) ? owner : null);
        HttpServletRequest request = (HttpServletRequest) Proxy.newProxyInstance(HttpServletRequest.class.getClassLoader(),
                new Class<?>[]{HttpServletRequest.class}, (proxy, method, args) -> method.getName().equals("getSession") ? session : null);
        RequestContextHolder.setRequestAttributes(new ServletRequestAttributes(request));
    }

    private static Map<String, Object> row(Object... values) {
        Map<String, Object> row = new LinkedHashMap<>();
        for (int i = 0; i < values.length; i += 2) row.put(values[i].toString(), values[i + 1]);
        return row;
    }

    private static <T> List<T> mapped(List<Map<String, Object>> rows, RowMapper<T> mapper) {
        List<T> results = new ArrayList<>();
        for (Map<String, Object> row : rows) {
            ResultSet rs = (ResultSet) Proxy.newProxyInstance(ResultSet.class.getClassLoader(), new Class<?>[]{ResultSet.class},
                    (proxy, method, args) -> {
                        Object value = args == null ? null : row.get(args[0]);
                        return switch (method.getName()) {
                            case "getString" -> value == null ? null : value.toString();
                            case "getBigDecimal" -> value;
                            case "getLong" -> value == null ? 0L : ((Number) value).longValue();
                            default -> null;
                        };
                    });
            try { results.add(mapper.mapRow(rs, results.size())); }
            catch (SQLException ex) { throw new AssertionError(ex); }
        }
        return results;
    }

    private static void require(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
}

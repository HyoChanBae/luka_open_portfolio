package com.example.repository;

import com.example.api.StockHoldingRequest;
import com.example.auth.LoginSession;
import com.example.model.StockAccountHolding;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

import java.math.BigDecimal;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Timestamp;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

@Repository
public class StockAccountRepository {
    private final JdbcTemplate jdbcTemplate;
    @org.springframework.beans.factory.annotation.Autowired(required = false)
    private StockSaleRepository sales;

    public StockAccountRepository(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public void ensureOptionalStockCodeSchema() {
        Integer stockNameColumns = jdbcTemplate.queryForObject("""
                SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA=CURRENT_SCHEMA() AND TABLE_NAME='STOCK_ACCOUNT_HOLDINGS'
                  AND COLUMN_NAME='STOCK_NAME'
                """, Integer.class);
        if (stockNameColumns == null || stockNameColumns == 0) {
            jdbcTemplate.execute("ALTER TABLE STOCK_ACCOUNT_HOLDINGS ADD COLUMN STOCK_NAME VARCHAR(200)");
        }
        String nullable = jdbcTemplate.queryForObject("""
                SELECT IS_NULLABLE FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA=CURRENT_SCHEMA() AND TABLE_NAME='STOCK_ACCOUNT_HOLDINGS'
                  AND COLUMN_NAME='SHORT_CODE'
                """, String.class);
        if ("NO".equalsIgnoreCase(nullable)) {
            jdbcTemplate.execute("ALTER TABLE STOCK_ACCOUNT_HOLDINGS ALTER COLUMN SHORT_CODE DROP NOT NULL");
        }
    }

    public void ensureAccountDivSchema() {
        ensureAccountDiv("STOCK_ACCOUNTS");
        try {
            ensureAccountDiv("PORTFOLIO_SNAPSHOT");
            snapshotDivReady = true;
        } catch (RuntimeException ex) {
            snapshotDivReady = snapshotDivColumnExists();
            if (!snapshotDivReady) {
                throw ex;
            }
        }
    }

    public boolean snapshotDivReady() {
        if (snapshotDivReady == null) {
            snapshotDivReady = snapshotDivColumnExists();
        }
        return snapshotDivReady;
    }

    private boolean snapshotDivColumnExists() {
        Integer columns = jdbcTemplate.queryForObject("""
                SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA=CURRENT_SCHEMA() AND TABLE_NAME='PORTFOLIO_SNAPSHOT'
                  AND COLUMN_NAME='ACCOUNT_DIV'
                """, Integer.class);
        return columns != null && columns > 0;
    }

    private void ensureAccountDiv(String table) {
        Integer columns = jdbcTemplate.queryForObject("""
                SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA=CURRENT_SCHEMA() AND TABLE_NAME=? AND COLUMN_NAME='ACCOUNT_DIV'
                """, Integer.class, table);
        if (columns == null || columns == 0) {
            jdbcTemplate.execute("ALTER TABLE " + table + " ADD COLUMN ACCOUNT_DIV VARCHAR(20)");
        }
        jdbcTemplate.update("UPDATE " + table + " SET ACCOUNT_DIV='REAL' WHERE ACCOUNT_DIV IS NULL");
        String nullable = jdbcTemplate.queryForObject("""
                SELECT IS_NULLABLE FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA=CURRENT_SCHEMA() AND TABLE_NAME=? AND COLUMN_NAME='ACCOUNT_DIV'
                """, String.class, table);
        if ("YES".equalsIgnoreCase(nullable)) {
            jdbcTemplate.execute("ALTER TABLE " + table + " ALTER COLUMN ACCOUNT_DIV SET NOT NULL");
        }
        columnCache.remove(table);
    }

    public void ensureAccountPrincipalSchema() {
        Integer columns = jdbcTemplate.queryForObject("""
                SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA=CURRENT_SCHEMA() AND TABLE_NAME='STOCK_ACCOUNTS' AND COLUMN_NAME='PRINCIPAL_KRW'
                """, Integer.class);
        if (columns != null && columns > 0) return;
        jdbcTemplate.execute("ALTER TABLE STOCK_ACCOUNTS ADD COLUMN IF NOT EXISTS PRINCIPAL_KRW NUMBER(18, 2)");
        columnCache.remove("STOCK_ACCOUNTS");
        // A portfolio total can be assigned without guessing only when there is one active account.
        // Run this once when adding the column, so clearing an account's principal stays cleared.
        jdbcTemplate.update("""
                UPDATE STOCK_ACCOUNTS A
                SET PRINCIPAL_KRW = P.PRINCIPAL_KRW
                FROM PORTFOLIO_PRINCIPAL P
                JOIN (
                    SELECT USER_ID, ACCOUNT_DIV, MIN(ACCOUNT_ID) AS ACCOUNT_ID
                    FROM STOCK_ACCOUNTS
                    WHERE IS_ACTIVE = TRUE
                    GROUP BY USER_ID, ACCOUNT_DIV HAVING COUNT(*) = 1
                ) ONLY_ACCOUNT ON ONLY_ACCOUNT.USER_ID = P.USER_ID AND ONLY_ACCOUNT.ACCOUNT_DIV = P.ACCOUNT_DIV
                WHERE A.ACCOUNT_ID = ONLY_ACCOUNT.ACCOUNT_ID
                  AND A.USER_ID = P.USER_ID AND A.ACCOUNT_DIV = P.ACCOUNT_DIV
                  AND A.PRINCIPAL_KRW IS NULL
                """);
    }

    public void ensureSnapshotPrincipalSchema() {
        snapshotPrincipalReady = null;
        try {
            if (!snapshotPrincipalTableExists()) {
                // A separate owned table avoids changing the existing snapshot table or its history.
                jdbcTemplate.execute("""
                        CREATE TABLE IF NOT EXISTS PORTFOLIO_SNAPSHOT_PRINCIPAL (
                            SNAPSHOT_ID NUMBER(38, 0) NOT NULL,
                            USER_ID VARCHAR(100) NOT NULL,
                            ACCOUNT_DIV VARCHAR(20) NOT NULL,
                            PRINCIPAL_KRW NUMBER(38, 2),
                            CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
                        )
                        """);
            }
            snapshotPrincipalReady = snapshotPrincipalTableExists();
            if (!snapshotPrincipalReady) throw new IllegalStateException("스냅샷 원금 기록 테이블을 확인할 수 없습니다.");
        } catch (RuntimeException ex) {
            snapshotPrincipalReady = false;
            throw ex;
        }
    }

    public boolean snapshotPrincipalReady() {
        if (snapshotPrincipalReady == null) snapshotPrincipalReady = snapshotPrincipalTableExists();
        return snapshotPrincipalReady;
    }

    private boolean snapshotPrincipalTableExists() {
        Integer tables = jdbcTemplate.queryForObject("""
                SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_SCHEMA=CURRENT_SCHEMA() AND TABLE_NAME='PORTFOLIO_SNAPSHOT_PRINCIPAL'
                """, Integer.class);
        return tables != null && tables > 0;
    }

    private String registeredAccountRows(String accountDiv) {
        // Older imports can contain several physical rows with the same account ID.
        // Count the latest logical account once, while retaining distinct internal accounts.
        return """
                (SELECT A.*, ROW_NUMBER() OVER (
                    PARTITION BY USER_ID, ACCOUNT_DIV, TRIM(BROKER_NAME), ACCOUNT_ID
                    ORDER BY COALESCE(UPDATED_AT, CREATED_AT) DESC NULLS LAST, CREATED_AT DESC NULLS LAST
                 ) AS ACCOUNT_ROW
                 FROM STOCK_ACCOUNTS A
                 WHERE IS_ACTIVE = TRUE AND USER_ID = ?
                """ + (accountDiv == null ? "" : " AND ACCOUNT_DIV = ?") + ") REGISTERED_ACCOUNTS";
    }

    public BigDecimal findRegisteredPrincipal(String accountDiv) {
        return jdbcTemplate.queryForObject("""
                SELECT CASE WHEN COUNT(*) > 0 AND COUNT(PRINCIPAL_KRW) = COUNT(*)
                            THEN SUM(PRINCIPAL_KRW) ELSE NULL END AS PRINCIPAL_KRW
                FROM
                """ + registeredAccountRows(accountDiv) + " WHERE ACCOUNT_ROW = 1", BigDecimal.class, ownerId(), accountDiv);
    }

    public List<Map<String, Object>> findAccounts(String accountDiv) {
        String sql = """
                SELECT MIN(ACCOUNT_ID) AS ACCOUNT_ID, TRIM(BROKER_NAME) AS BROKER_NAME, ACCOUNT_DIV,
                       CASE WHEN COUNT(PRINCIPAL_KRW) = COUNT(*) THEN SUM(PRINCIPAL_KRW)
                            ELSE NULL END AS PRINCIPAL_KRW,
                       MAX(COALESCE(UPDATED_AT, CREATED_AT)) AS REGISTERED_AT
                FROM
                """ + registeredAccountRows(accountDiv) + " WHERE ACCOUNT_ROW = 1";
        sql += " GROUP BY TRIM(BROKER_NAME), ACCOUNT_DIV ORDER BY BROKER_NAME, ACCOUNT_DIV";
        org.springframework.jdbc.core.RowMapper<Map<String, Object>> mapper = (rs, rowNum) -> {
            Map<String, Object> account = new LinkedHashMap<>();
            account.put("accountId", rs.getLong("ACCOUNT_ID"));
            account.put("brokerName", rs.getString("BROKER_NAME"));
            account.put("accountDiv", rs.getString("ACCOUNT_DIV"));
            account.put("principalKrw", rs.getBigDecimal("PRINCIPAL_KRW"));
            Timestamp registeredAt = rs.getTimestamp("REGISTERED_AT");
            account.put("registeredAt", registeredAt == null ? null : registeredAt.toInstant()
                    .atZone(java.time.ZoneId.of("Asia/Seoul")).format(REGISTERED_TIME));
            return account;
        };
        return accountDiv == null ? jdbcTemplate.query(sql, mapper, ownerId())
                : jdbcTemplate.query(sql, mapper, ownerId(), accountDiv);
    }

    public long saveRegisteredAccount(StockHoldingRequest row, BigDecimal principal, boolean updatePrincipal) {
        String userId = ownerId();
        List<Long> ids = jdbcTemplate.query("""
                SELECT ACCOUNT_ID FROM STOCK_ACCOUNTS
                WHERE TRIM(BROKER_NAME) = ? AND ACCOUNT_DIV = ? AND USER_ID = ?
                ORDER BY ACCOUNT_ID
                """, (rs, n) -> rs.getLong("ACCOUNT_ID"), row.getBrokerName(), row.getAccountDiv(), userId);
        long accountId = ids.isEmpty() ? upsertAccount(row) : ids.get(0);
        if (updatePrincipal) {
            jdbcTemplate.update("""
                    UPDATE STOCK_ACCOUNTS
                    SET PRINCIPAL_KRW = CASE WHEN ACCOUNT_ID = ? THEN ? ELSE 0 END,
                        IS_ACTIVE = TRUE, UPDATED_AT = CURRENT_TIMESTAMP()
                    WHERE TRIM(BROKER_NAME) = ? AND ACCOUNT_DIV = ? AND USER_ID = ?
                    """, accountId, principal, row.getBrokerName(), row.getAccountDiv(), userId);
        } else {
            jdbcTemplate.update("""
                    UPDATE STOCK_ACCOUNTS
                    SET IS_ACTIVE = TRUE, UPDATED_AT = CURRENT_TIMESTAMP()
                    WHERE TRIM(BROKER_NAME) = ? AND ACCOUNT_DIV = ? AND USER_ID = ?
                    """, row.getBrokerName(), row.getAccountDiv(), userId);
        }
        return accountId;
    }

    public boolean deactivateAccount(long accountId, String accountDiv) {
        String userId = ownerId();
        List<String> brokers = jdbcTemplate.query("""
                SELECT TRIM(BROKER_NAME) AS BROKER_NAME FROM STOCK_ACCOUNTS
                WHERE ACCOUNT_ID = ? AND USER_ID = ? AND ACCOUNT_DIV = ? AND IS_ACTIVE = TRUE
                """, (rs, n) -> rs.getString("BROKER_NAME"), accountId, userId, accountDiv);
        if (brokers.isEmpty()) return false;
        return jdbcTemplate.update("""
                UPDATE STOCK_ACCOUNTS
                SET IS_ACTIVE = FALSE, UPDATED_AT = CURRENT_TIMESTAMP()
                WHERE TRIM(BROKER_NAME) = ? AND USER_ID = ? AND ACCOUNT_DIV = ? AND IS_ACTIVE = TRUE
                """, brokers.get(0), userId, accountDiv) > 0;
    }

    public List<StockAccountHolding> findAll(String accountDiv) {
        String sql = """
                SELECT H.HOLDING_ID, H.ACCOUNT_ID, A.BROKER_NAME, A.ACCOUNT_NAME,
                       A.ACCOUNT_TYPE, A.ACCOUNT_DIV, H.MARKET_SCOPE, H.INVESTMENT_TERM,
                       H.SHORT_CODE, COALESCE(S.STOCK_NAME, H.STOCK_NAME) AS STOCK_NAME,
                       S.MARKET_NAME, H.CURRENCY_CODE,
                       H.QUANTITY, H.AVG_BUY_PRICE, H.CURRENT_PRICE,
                       H.EXCHANGE_RATE, H.MEMO, H.CREATED_AT
                FROM STOCK_ACCOUNT_HOLDINGS H
                JOIN STOCK_ACCOUNTS A ON A.ACCOUNT_ID = H.ACCOUNT_ID
                LEFT JOIN STOCK_MASTER S ON S.SHORT_CODE = H.SHORT_CODE
                WHERE A.IS_ACTIVE = TRUE
                  AND A.USER_ID = ?
                  AND (H.USER_ID = A.USER_ID OR H.USER_ID IS NULL)
                """;
        if (accountDiv != null) {
            sql += " AND A.ACCOUNT_DIV = ?";
        }
        // A legacy duplicate account ID or duplicate master quote must not multiply a holding.
        sql += """
                 QUALIFY ROW_NUMBER() OVER (
                     PARTITION BY H.HOLDING_ID
                     ORDER BY A.UPDATED_AT DESC NULLS LAST, A.CREATED_AT DESC NULLS LAST,
                              A.BROKER_NAME, A.ACCOUNT_NAME, S.STOCK_NAME, S.MARKET_NAME
                 ) = 1
                 ORDER BY A.BROKER_NAME, A.ACCOUNT_NAME, H.HOLDING_ID
                """;
        return accountDiv == null
                ? jdbcTemplate.query(sql, this::mapHolding, ownerId())
                : jdbcTemplate.query(sql, this::mapHolding, ownerId(), accountDiv);
    }

    private StockAccountHolding mapHolding(ResultSet rs, int rowNum) throws SQLException {
        return new StockAccountHolding(
                rs.getLong("HOLDING_ID"), rs.getLong("ACCOUNT_ID"),
                rs.getString("BROKER_NAME"), rs.getString("ACCOUNT_NAME"),
                rs.getString("ACCOUNT_TYPE"), rs.getString("ACCOUNT_DIV"),
                rs.getString("MARKET_SCOPE"),
                rs.getString("INVESTMENT_TERM"), rs.getString("SHORT_CODE"),
                rs.getString("STOCK_NAME"), rs.getString("MARKET_NAME"),
                rs.getString("CURRENCY_CODE"), rs.getBigDecimal("QUANTITY"),
                rs.getBigDecimal("AVG_BUY_PRICE"), rs.getBigDecimal("CURRENT_PRICE"),
                rs.getBigDecimal("EXCHANGE_RATE"), rs.getString("MEMO"), holdingRegisteredDate(rs)
        );
    }

    private String holdingRegisteredDate(ResultSet rs) throws SQLException {
        Timestamp createdAt = rs.getTimestamp("CREATED_AT");
        return createdAt == null ? null : createdAt.toInstant()
                .atZone(java.time.ZoneId.of("Asia/Seoul"))
                .format(DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss"));
    }

    public String findHoldingRegisteredDate(long holdingId) {
        List<String> dates = jdbcTemplate.query("""
                SELECT H.CREATED_AT FROM STOCK_ACCOUNT_HOLDINGS H
                WHERE H.HOLDING_ID = ? AND (H.USER_ID = ? OR H.USER_ID IS NULL)
                  AND EXISTS (
                      SELECT 1 FROM STOCK_ACCOUNTS A
                      WHERE A.ACCOUNT_ID = H.ACCOUNT_ID AND A.USER_ID = ? AND A.IS_ACTIVE = TRUE
                  )
                """, (rs, n) -> holdingRegisteredDate(rs), holdingId, ownerId(), ownerId());
        return dates.isEmpty() ? null : dates.get(0);
    }

    public boolean stockExists(String shortCode) {
        Integer count = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM STOCK_MASTER WHERE SHORT_CODE = ?",
                Integer.class, shortCode);
        return count != null && count > 0;
    }

    public String findStockName(String shortCode) {
        List<String> names = jdbcTemplate.query(
                "SELECT STOCK_NAME FROM STOCK_MASTER WHERE SHORT_CODE=? LIMIT 1",
                (rs, n) -> rs.getString("STOCK_NAME"), shortCode);
        return names.isEmpty() ? null : names.get(0);
    }

    public long upsertAccount(StockHoldingRequest row) {
        String userId = ownerId();
        if (row.getHoldingId() != null) {
            List<HoldingLocation> existing = jdbcTemplate.query("""
                    SELECT H.HOLDING_ID, H.ACCOUNT_ID, H.SHORT_CODE,
                           TRIM(A.BROKER_NAME) AS BROKER_NAME, A.ACCOUNT_DIV
                    FROM STOCK_ACCOUNT_HOLDINGS H
                    JOIN STOCK_ACCOUNTS A ON A.ACCOUNT_ID = H.ACCOUNT_ID
                    WHERE H.HOLDING_ID = ? AND A.USER_ID = ? AND A.IS_ACTIVE = TRUE
                    """, this::mapHoldingLocation, row.getHoldingId(), userId);
            if (existing.isEmpty()) {
                throw new IllegalArgumentException("저장할 종목이 없거나 삭제된 증권사에 속해 있습니다. 목록을 새로고침해 주세요.");
            }
            HoldingLocation holding = existing.get(0);
            if (holding.brokerName().equals(row.getBrokerName()) && holding.accountDiv().equals(row.getAccountDiv())) {
                return touchAccount(holding.accountId(), row, userId);
            }
        } else {
            // Distinct purchase prices are separate lots; only match a unique lot at the same price/currency.
            List<HoldingLocation> matches = jdbcTemplate.query("""
                    SELECT H.HOLDING_ID, H.ACCOUNT_ID, H.SHORT_CODE,
                           TRIM(A.BROKER_NAME) AS BROKER_NAME, A.ACCOUNT_DIV
                    FROM STOCK_ACCOUNT_HOLDINGS H
                    JOIN STOCK_ACCOUNTS A ON A.ACCOUNT_ID = H.ACCOUNT_ID
                    WHERE TRIM(A.BROKER_NAME) = ? AND A.ACCOUNT_DIV = ? AND A.USER_ID = ?
                      AND A.IS_ACTIVE = TRUE AND H.INVESTMENT_TERM = ? AND H.MARKET_SCOPE = ?
                      AND (H.SHORT_CODE = ? OR ((H.SHORT_CODE IS NULL OR ? IS NULL) AND H.STOCK_NAME = ?))
                      AND H.AVG_BUY_PRICE = ? AND H.CURRENCY_CODE = ?
                    ORDER BY H.HOLDING_ID
                    """, this::mapHoldingLocation, row.getBrokerName(), row.getAccountDiv(), userId,
                    row.getInvestmentTerm(), row.getMarketScope(), nullableCode(row.getShortCode()),
                    nullableCode(row.getShortCode()), row.getStockName(), row.getAvgBuyPrice(), row.getCurrencyCode());
            if (matches.size() > 1) {
                throw new IllegalArgumentException("이 증권사에 같은 종목이 여러 건 등록되어 있습니다. 기존 종목을 선택해 수정해 주세요.");
            }
            if (!matches.isEmpty()) {
                HoldingLocation holding = matches.get(0);
                row.setHoldingId(holding.holdingId());
                if (nullableCode(row.getShortCode()) == null && holding.shortCode() != null) {
                    row.setShortCode(holding.shortCode());
                }
                return touchAccount(holding.accountId(), row, userId);
            }
        }
        List<Long> ids = jdbcTemplate.query("""
                SELECT ACCOUNT_ID FROM STOCK_ACCOUNTS
                WHERE TRIM(BROKER_NAME) = ? AND ACCOUNT_DIV = ? AND USER_ID = ?
                ORDER BY IS_ACTIVE DESC, ACCOUNT_ID LIMIT 1
                """, (rs, n) -> rs.getLong(1), row.getBrokerName(), row.getAccountDiv(), userId);
        if (!ids.isEmpty()) {
            return touchAccount(ids.get(0), row, userId);
        }
        long nextId = nextId("STOCK_ACCOUNTS", "ACCOUNT_ID");
        Map<String, Object> values = new LinkedHashMap<>();
        values.put("ACCOUNT_ID", nextId);
        values.put("BROKER_NAME", row.getBrokerName());
        values.put("ACCOUNT_NAME", "기본");
        values.put("ACCOUNT_TYPE", row.getAccountType());
        values.put("ACCOUNT_DIV", row.getAccountDiv());
        values.put("USER_ID", ownerId());
        values.put("USER_KEY", ownerKey());
        values.put("MARKET_SCOPE", row.getMarketScope());
        values.put("BASE_CURRENCY", row.getCurrencyCode());
        values.put("IS_ACTIVE", Boolean.TRUE);
        values.put("CREATED_AT", timestamp());
        values.put("UPDATED_AT", timestamp());
        insertRow("STOCK_ACCOUNTS", values);
        return nextId;
    }

    private HoldingLocation mapHoldingLocation(ResultSet rs, int rowNum) throws SQLException {
        return new HoldingLocation(rs.getLong("HOLDING_ID"), rs.getLong("ACCOUNT_ID"),
                rs.getString("SHORT_CODE"), rs.getString("BROKER_NAME"), rs.getString("ACCOUNT_DIV"));
    }

    private record HoldingLocation(long holdingId, long accountId, String shortCode,
                                   String brokerName, String accountDiv) {}

    private long touchAccount(long accountId, StockHoldingRequest row, String userId) {
        int changed = jdbcTemplate.update("""
                UPDATE STOCK_ACCOUNTS
                SET ACCOUNT_TYPE = ?,
                    MARKET_SCOPE = CASE
                        WHEN MARKET_SCOPE = ? THEN MARKET_SCOPE ELSE 'BOTH' END,
                    BASE_CURRENCY = ?,
                    UPDATED_AT = CURRENT_TIMESTAMP()
                WHERE ACCOUNT_ID = ? AND USER_ID = ? AND IS_ACTIVE = TRUE
                """, row.getAccountType(), row.getMarketScope(), row.getCurrencyCode(), accountId, userId);
        if (changed == 0) {
            throw new IllegalArgumentException("삭제된 증권사입니다. 증권사를 다시 등록한 뒤 저장해 주세요.");
        }
        return accountId;
    }

    public long upsertHolding(long accountId, StockHoldingRequest row) {
        if (row.getHoldingId() != null) {
            int changed = jdbcTemplate.update("""
                    UPDATE STOCK_ACCOUNT_HOLDINGS
                    SET ACCOUNT_ID=?, SHORT_CODE=?, STOCK_NAME=?, MARKET_SCOPE=?, INVESTMENT_TERM=?,
                        QUANTITY=?, AVG_BUY_PRICE=?, CURRENT_PRICE=?, CURRENCY_CODE=?,
                        EXCHANGE_RATE=?, MEMO=?, AS_OF_DATE=CURRENT_DATE(),
                        PRICE_UPDATED_AT=CURRENT_TIMESTAMP(), UPDATED_AT=CURRENT_TIMESTAMP()
                    WHERE HOLDING_ID=?
                      AND ACCOUNT_ID IN (
                          SELECT ACCOUNT_ID FROM STOCK_ACCOUNTS
                          WHERE USER_ID = ? AND IS_ACTIVE = TRUE
                      )
                    """, accountId, nullableCode(row.getShortCode()), row.getStockName(), row.getMarketScope(),
                    row.getInvestmentTerm(), row.getQuantity(), row.getAvgBuyPrice(),
                    row.getCurrentPrice(), row.getCurrencyCode(), row.getExchangeRate(),
                    row.getMemo(), row.getHoldingId(), ownerId());
            if (changed > 0) return row.getHoldingId();
            throw new IllegalArgumentException("저장할 종목이 없거나 삭제된 증권사에 속해 있습니다. 목록을 새로고침해 주세요.");
        }
        List<Long> ids = findHoldingIds(accountId, row);
        if (!ids.isEmpty()) {
            if (sales != null) sales.assertHoldingCurrent(ids.get(0), row.getExpectedQuantity());
            jdbcTemplate.update("""
                    UPDATE STOCK_ACCOUNT_HOLDINGS
                    SET STOCK_NAME=?, MARKET_SCOPE=?, QUANTITY=?, AVG_BUY_PRICE=?, CURRENT_PRICE=?,
                        CURRENCY_CODE=?, EXCHANGE_RATE=?, MEMO=?, AS_OF_DATE=CURRENT_DATE(),
                        PRICE_UPDATED_AT=CURRENT_TIMESTAMP(), UPDATED_AT=CURRENT_TIMESTAMP()
                    WHERE HOLDING_ID=?
                    """, row.getStockName(), row.getMarketScope(), row.getQuantity(), row.getAvgBuyPrice(),
                    row.getCurrentPrice(), row.getCurrencyCode(), row.getExchangeRate(), row.getMemo(), ids.get(0));
            return ids.get(0);
        }
        long nextId = sales == null ? nextId("STOCK_ACCOUNT_HOLDINGS", "HOLDING_ID") : sales.nextHoldingId();
        Map<String, Object> values = new LinkedHashMap<>();
        values.put("HOLDING_ID", nextId);
        values.put("ACCOUNT_ID", accountId);
        values.put("USER_ID", ownerId());
        values.put("USER_KEY", ownerKey());
        values.put("SHORT_CODE", nullableCode(row.getShortCode()));
        values.put("STOCK_NAME", row.getStockName());
        values.put("MARKET_SCOPE", row.getMarketScope());
        values.put("INVESTMENT_TERM", row.getInvestmentTerm());
        values.put("QUANTITY", row.getQuantity());
        values.put("AVG_BUY_PRICE", row.getAvgBuyPrice());
        values.put("CURRENT_PRICE", row.getCurrentPrice());
        values.put("CURRENCY_CODE", row.getCurrencyCode());
        values.put("EXCHANGE_RATE", row.getExchangeRate());
        values.put("MEMO", row.getMemo());
        values.put("AS_OF_DATE", new SqlToken("CURRENT_DATE()"));
        values.put("PRICE_UPDATED_AT", timestamp());
        values.put("CREATED_AT", timestamp());
        values.put("UPDATED_AT", timestamp());
        insertRow("STOCK_ACCOUNT_HOLDINGS", values);
        return nextId;
    }

    private List<Long> findHoldingIds(long accountId, StockHoldingRequest row) {
        return jdbcTemplate.query("""
                SELECT HOLDING_ID FROM STOCK_ACCOUNT_HOLDINGS
                WHERE ACCOUNT_ID=? AND INVESTMENT_TERM=? AND MARKET_SCOPE=?
                  AND (SHORT_CODE=? OR (SHORT_CODE IS NULL AND ? IS NULL AND STOCK_NAME=?))
                  AND AVG_BUY_PRICE=? AND CURRENCY_CODE=?
                ORDER BY HOLDING_ID LIMIT 1
                """, (rs, n) -> rs.getLong(1), accountId, row.getInvestmentTerm(), row.getMarketScope(), nullableCode(row.getShortCode()),
                nullableCode(row.getShortCode()), row.getStockName(), row.getAvgBuyPrice(), row.getCurrencyCode());
    }

    private final Map<String, List<ColumnMeta>> columnCache = new ConcurrentHashMap<>();
    private volatile Boolean snapshotDivReady;
    private volatile Boolean snapshotPrincipalReady;

    private void insertRow(String table, Map<String, Object> values) {
        StringBuilder names = new StringBuilder();
        StringBuilder marks = new StringBuilder();
        List<Object> args = new ArrayList<>();
        for (ColumnMeta column : tableColumns(table)) {
            boolean provided = values.containsKey(column.name);
            if (!provided && (column.nullable || column.hasDefault)) continue;
            Object value = provided ? values.get(column.name) : fallback(column);
            if (!names.isEmpty()) {
                names.append(", ");
                marks.append(", ");
            }
            names.append('"').append(column.name).append('"');
            if (value instanceof SqlToken token) {
                marks.append(token.sql);
            } else {
                marks.append('?');
                args.add(value);
            }
        }
        jdbcTemplate.update("INSERT INTO " + table + " (" + names + ") VALUES (" + marks + ")", args.toArray());
    }

    private List<ColumnMeta> tableColumns(String qualifiedTable) {
        String table = qualifiedTable.substring(qualifiedTable.lastIndexOf('.') + 1);
        return columnCache.computeIfAbsent(table, name -> jdbcTemplate.query("""
                SELECT COLUMN_NAME, IS_NULLABLE, COLUMN_DEFAULT, DATA_TYPE
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = CURRENT_SCHEMA() AND TABLE_NAME = ?
                ORDER BY ORDINAL_POSITION
                """, (rs, n) -> new ColumnMeta(
                rs.getString("COLUMN_NAME"),
                "YES".equalsIgnoreCase(rs.getString("IS_NULLABLE")),
                rs.getString("COLUMN_DEFAULT") != null,
                rs.getString("DATA_TYPE")), name));
    }

    private Object fallback(ColumnMeta column) {
        String type = column.dataType == null ? "" : column.dataType.toUpperCase();
        if (type.contains("TIMESTAMP") || type.equals("TIME")) return timestamp();
        if (type.equals("DATE")) return new SqlToken("CURRENT_DATE()");
        if (type.equals("BOOLEAN")) return Boolean.TRUE;
        if (type.contains("CHAR") || type.contains("TEXT") || type.contains("STRING")) return "";
        return 0;
    }

    private SqlToken timestamp() {
        return new SqlToken("CURRENT_TIMESTAMP()");
    }

    private record ColumnMeta(String name, boolean nullable, boolean hasDefault, String dataType) {}

    private record SqlToken(String sql) {}

    private long nextId(String table, String column) {
        Long next = jdbcTemplate.queryForObject(
                "SELECT COALESCE(MAX(" + column + "), 0) + 1 FROM " + table, Long.class);
        if (next == null) throw new IllegalStateException("저장 번호를 만들지 못했습니다.");
        return next;
    }

    public List<Map<String, Object>> findSnapshots(String accountDiv) {
        boolean withDiv = accountDiv != null && snapshotDivReady();
        String sql = snapshotSelect(withDiv, snapshotPrincipalReady())
                + " WHERE H.USER_ID = ?"
                + (withDiv ? " AND H.ACCOUNT_DIV = ?" : "")
                + " ORDER BY H.SNAPSHOT_AT DESC, H.SNAPSHOT_ID DESC";
        return withDiv
                ? jdbcTemplate.query(sql, (rs, n) -> snapshotHeader(rs, true), ownerId(), accountDiv)
                : jdbcTemplate.query(sql, (rs, n) -> snapshotHeader(rs, false), ownerId());
    }

    public Map<String, Object> findSnapshot(long snapshotId) {
        boolean withDiv = snapshotDivReady();
        String sql = snapshotSelect(withDiv, snapshotPrincipalReady()) + " WHERE H.SNAPSHOT_ID = ? AND H.USER_ID = ?";
        List<Map<String, Object>> rows = jdbcTemplate.query(sql, (rs, n) -> snapshotHeader(rs, withDiv), snapshotId, ownerId());
        return rows.isEmpty() ? null : rows.get(0);
    }

    private static String snapshotSelect(boolean withDiv, boolean withPrincipal) {
        return """
                SELECT H.SNAPSHOT_ID, H.SNAPSHOT_AT,
                       TO_VARCHAR(CONVERT_TIMEZONE('America/Los_Angeles', 'Asia/Seoul', H.SNAPSHOT_AT),
                                  'YYYY-MM-DD HH24:MI') AS SNAPSHOT_AT_KST,
                       H.NOTE, H.HOLDING_COUNT,
                       H.TOTAL_VALUE_KRW, H.TOTAL_COST_KRW, H.PROFIT_KRW, H.PROFIT_RATE,
                       H.DOMESTIC_VALUE_KRW, H.OVERSEAS_VALUE_KRW,
                       (SELECT COUNT(*) FROM PORTFOLIO_SNAPSHOT_LINE L WHERE L.SNAPSHOT_ID=H.SNAPSHOT_ID AND L.CURRENT_PRICE IS NULL) AS UNPRICED_COUNT,
                       (SELECT COUNT(*) FROM PORTFOLIO_SNAPSHOT_LINE L WHERE L.SNAPSHOT_ID=H.SNAPSHOT_ID AND L.CURRENT_PRICE IS NULL AND L.MARKET_VALUE_KRW IS NOT NULL) AS COST_FALLBACK_COUNT,
                       (SELECT COUNT(*) FROM PORTFOLIO_SNAPSHOT_LINE L WHERE L.SNAPSHOT_ID=H.SNAPSHOT_ID AND L.CURRENT_PRICE IS NULL AND L.MARKET_VALUE_KRW IS NULL) AS UNVALUED_COUNT,
                       (SELECT COUNT(*) FROM PORTFOLIO_SNAPSHOT_LINE L WHERE L.SNAPSHOT_ID=H.SNAPSHOT_ID AND L.CURRENT_PRICE IS NULL AND L.MARKET_VALUE_KRW IS NULL AND L.MARKET_SCOPE='DOMESTIC') AS DOMESTIC_UNPRICED_COUNT,
                       (SELECT COUNT(*) FROM PORTFOLIO_SNAPSHOT_LINE L WHERE L.SNAPSHOT_ID=H.SNAPSHOT_ID AND L.CURRENT_PRICE IS NULL AND L.MARKET_VALUE_KRW IS NULL AND L.MARKET_SCOPE='OVERSEAS') AS OVERSEAS_UNPRICED_COUNT"""
                + (withDiv ? ", H.ACCOUNT_DIV" : "")
                + (withPrincipal ? ", P.PRINCIPAL_KRW" : ", CAST(NULL AS NUMBER(38, 2)) AS PRINCIPAL_KRW")
                + " FROM PORTFOLIO_SNAPSHOT H"
                + (withPrincipal ? " LEFT JOIN PORTFOLIO_SNAPSHOT_PRINCIPAL P"
                    + " ON P.SNAPSHOT_ID = H.SNAPSHOT_ID AND P.USER_ID = H.USER_ID" : "");
    }

    public List<Map<String, Object>> findSnapshotLines(long snapshotId) {
        return jdbcTemplate.query("""
                SELECT BROKER_NAME, ACCOUNT_NAME, MARKET_SCOPE, INVESTMENT_TERM,
                       SHORT_CODE, STOCK_NAME, CURRENCY_CODE, QUANTITY,
                       AVG_BUY_PRICE, CURRENT_PRICE, EXCHANGE_RATE,
                       MARKET_VALUE_KRW, COST_KRW, PROFIT_KRW, MEMO
                FROM PORTFOLIO_SNAPSHOT_LINE
                WHERE SNAPSHOT_ID = ?
                  AND SNAPSHOT_ID IN (
                      SELECT SNAPSHOT_ID FROM PORTFOLIO_SNAPSHOT
                      WHERE SNAPSHOT_ID = ? AND USER_ID = ?
                  )
                ORDER BY BROKER_NAME, ACCOUNT_NAME, STOCK_NAME, SNAPSHOT_LINE_ID
                """, (rs, n) -> {
            Map<String, Object> line = new LinkedHashMap<>();
            line.put("brokerName", rs.getString("BROKER_NAME"));
            line.put("accountName", rs.getString("ACCOUNT_NAME"));
            line.put("marketScope", rs.getString("MARKET_SCOPE"));
            line.put("investmentTerm", rs.getString("INVESTMENT_TERM"));
            line.put("shortCode", rs.getString("SHORT_CODE"));
            line.put("stockName", rs.getString("STOCK_NAME"));
            line.put("currencyCode", rs.getString("CURRENCY_CODE"));
            line.put("quantity", rs.getBigDecimal("QUANTITY"));
            line.put("avgBuyPrice", rs.getBigDecimal("AVG_BUY_PRICE"));
            line.put("currentPrice", rs.getBigDecimal("CURRENT_PRICE"));
            line.put("exchangeRate", rs.getBigDecimal("EXCHANGE_RATE"));
            line.put("marketValueKrw", rs.getBigDecimal("MARKET_VALUE_KRW"));
            line.put("costKrw", rs.getBigDecimal("COST_KRW"));
            line.put("profitKrw", rs.getBigDecimal("PROFIT_KRW"));
            line.put("costFallback", rs.getBigDecimal("CURRENT_PRICE") == null && rs.getBigDecimal("MARKET_VALUE_KRW") != null);
            line.put("memo", rs.getString("MEMO"));
            return line;
        }, snapshotId, snapshotId, ownerId());
    }

    private Map<String, Object> snapshotHeader(ResultSet rs) throws SQLException {
        Map<String, Object> row = new LinkedHashMap<>();
        row.put("snapshotId", rs.getLong("SNAPSHOT_ID"));
        // Legacy SNAPSHOT_AT is TIMESTAMP_NTZ written in the Snowflake session's LA timezone.
        // Format in SQL so JDBC and the server's default timezone cannot shift the result.
        String at = rs.getString("SNAPSHOT_AT_KST");
        row.put("snapshotAt", at == null ? "" : at);
        row.put("note", rs.getString("NOTE"));
        row.put("holdingCount", rs.getInt("HOLDING_COUNT"));
        row.put("totalValueKrw", rs.getBigDecimal("TOTAL_VALUE_KRW"));
        row.put("totalCostKrw", rs.getBigDecimal("TOTAL_COST_KRW"));
        row.put("profitKrw", rs.getBigDecimal("PROFIT_KRW"));
        row.put("profitRate", rs.getBigDecimal("PROFIT_RATE"));
        row.put("domesticValueKrw", rs.getBigDecimal("DOMESTIC_VALUE_KRW"));
        row.put("overseasValueKrw", rs.getBigDecimal("OVERSEAS_VALUE_KRW"));
        row.put("principalKrw", rs.getBigDecimal("PRINCIPAL_KRW"));
        int unpriced = rs.getInt("UNPRICED_COUNT");
        row.put("unpricedCount", unpriced);
        row.put("costFallbackCount", rs.getInt("COST_FALLBACK_COUNT"));
        if (rs.getInt("UNVALUED_COUNT") > 0) {
            row.put("totalValueKrw", null);
            row.put("profitKrw", null);
            row.put("profitRate", null);
        }
        if (rs.getInt("DOMESTIC_UNPRICED_COUNT") > 0) row.put("domesticValueKrw", null);
        if (rs.getInt("OVERSEAS_UNPRICED_COUNT") > 0) row.put("overseasValueKrw", null);
        return row;
    }

    private Map<String, Object> snapshotHeader(ResultSet rs, boolean includeDiv) throws SQLException {
        Map<String, Object> row = snapshotHeader(rs);
        if (includeDiv) {
            row.put("accountDiv", rs.getString("ACCOUNT_DIV"));
        }
        return row;
    }

    private static final DateTimeFormatter REGISTERED_TIME = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");

    public long insertSnapshot(String accountDiv, String note, int holdingCount,
                               BigDecimal totalValueKrw, BigDecimal totalCostKrw, BigDecimal profitKrw,
                               BigDecimal profitRate, BigDecimal domesticValueKrw, BigDecimal overseasValueKrw,
                               BigDecimal principalKrw) {
        if (!snapshotPrincipalReady()) throw new IllegalStateException("스냅샷 원금 저장 스키마가 준비되지 않았습니다.");
        long snapshotId = nextId("PORTFOLIO_SNAPSHOT", "SNAPSHOT_ID");
        Map<String, Object> values = new LinkedHashMap<>();
        values.put("SNAPSHOT_ID", snapshotId);
        values.put("ACCOUNT_DIV", accountDiv);
        values.put("USER_ID", ownerId());
        values.put("USER_KEY", ownerKey());
        values.put("SNAPSHOT_AT", new SqlToken("CONVERT_TIMEZONE('America/Los_Angeles', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ"));
        if (note != null && !note.isBlank()) {
            values.put("NOTE", note);
        }
        values.put("HOLDING_COUNT", holdingCount);
        values.put("TOTAL_VALUE_KRW", totalValueKrw);
        values.put("TOTAL_COST_KRW", totalCostKrw);
        values.put("PROFIT_KRW", profitKrw);
        if (profitRate != null) {
            values.put("PROFIT_RATE", profitRate);
        }
        values.put("DOMESTIC_VALUE_KRW", domesticValueKrw);
        values.put("OVERSEAS_VALUE_KRW", overseasValueKrw);
        insertRow("PORTFOLIO_SNAPSHOT", values);
        try {
            jdbcTemplate.update("""
                    INSERT INTO PORTFOLIO_SNAPSHOT_PRINCIPAL
                        (SNAPSHOT_ID, USER_ID, ACCOUNT_DIV, PRINCIPAL_KRW, CREATED_AT)
                    VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP())
                    """, snapshotId, ownerId(), accountDiv, principalKrw);
        } catch (RuntimeException ex) {
            try { deleteSnapshot(snapshotId); } catch (RuntimeException cleanupFailure) { ex.addSuppressed(cleanupFailure); }
            throw ex;
        }
        return snapshotId;
    }

    public void insertSnapshotLine(long snapshotId, StockAccountHolding holding,
                                   BigDecimal marketValue, BigDecimal marketValueKrw,
                                   BigDecimal costKrw, BigDecimal profitKrw) {
        Map<String, Object> values = new LinkedHashMap<>();
        values.put("SNAPSHOT_ID", snapshotId);
        values.put("USER_ID", ownerId());
        values.put("USER_KEY", ownerKey());
        values.put("BROKER_NAME", holding.brokerName());
        values.put("ACCOUNT_NAME", holding.accountName());
        values.put("MARKET_SCOPE", holding.marketScope());
        values.put("INVESTMENT_TERM", holding.investmentTerm());
        if (holding.shortCode() != null && !holding.shortCode().isBlank()) {
            values.put("SHORT_CODE", holding.shortCode());
        }
        if (holding.stockName() != null && !holding.stockName().isBlank()) {
            values.put("STOCK_NAME", holding.stockName());
        }
        values.put("CURRENCY_CODE", holding.currencyCode() == null || holding.currencyCode().isBlank()
                ? "KRW" : holding.currencyCode());
        values.put("QUANTITY", holding.quantity() == null ? BigDecimal.ZERO : holding.quantity());
        values.put("AVG_BUY_PRICE", holding.avgBuyPrice() == null ? BigDecimal.ZERO : holding.avgBuyPrice());
        values.put("CURRENT_PRICE", holding.currentPrice());
        BigDecimal rate = holding.exchangeRate();
        if (rate == null || rate.signum() <= 0) {
            rate = "KRW".equalsIgnoreCase(holding.currencyCode()) ? BigDecimal.ONE : new BigDecimal("1300");
        }
        values.put("EXCHANGE_RATE", rate);
        values.put("MARKET_VALUE", marketValue);
        values.put("MARKET_VALUE_KRW", marketValueKrw);
        values.put("COST_KRW", costKrw);
        values.put("PROFIT_KRW", profitKrw);
        if (holding.memo() != null && !holding.memo().isBlank()) {
            values.put("MEMO", holding.memo());
        }
        insertRow("PORTFOLIO_SNAPSHOT_LINE", values);
    }

    public void deleteSnapshot(long snapshotId) {
        String userId = ownerId();
        jdbcTemplate.update("""
                DELETE FROM PORTFOLIO_SNAPSHOT_LINE
                WHERE SNAPSHOT_ID IN (
                    SELECT SNAPSHOT_ID FROM PORTFOLIO_SNAPSHOT
                    WHERE SNAPSHOT_ID = ? AND USER_ID = ?
                )
                """, snapshotId, userId);
        if (snapshotPrincipalReady()) {
            jdbcTemplate.update("""
                    DELETE FROM PORTFOLIO_SNAPSHOT_PRINCIPAL
                    WHERE SNAPSHOT_ID = ? AND USER_ID = ?
                    """, snapshotId, userId);
        }
        jdbcTemplate.update(
                "DELETE FROM PORTFOLIO_SNAPSHOT WHERE SNAPSHOT_ID = ? AND USER_ID = ?",
                snapshotId, userId);
    }

    public void deleteHolding(long holdingId) {
        jdbcTemplate.update("""
                DELETE FROM STOCK_ACCOUNT_HOLDINGS
                WHERE HOLDING_ID = ?
                  AND ACCOUNT_ID IN (
                      SELECT ACCOUNT_ID FROM STOCK_ACCOUNTS WHERE USER_ID = ?
                  )
                """, holdingId, ownerId());
    }

    public void deleteAllHoldings() {
        jdbcTemplate.update("""
                DELETE FROM STOCK_ACCOUNT_HOLDINGS
                WHERE ACCOUNT_ID IN (
                    SELECT ACCOUNT_ID FROM STOCK_ACCOUNTS WHERE USER_ID = ?
                )
                """, ownerId());
    }

    public BigDecimal findPrincipal(String accountDiv) {
        List<BigDecimal> rows = jdbcTemplate.query(
                "SELECT PRINCIPAL_KRW FROM PORTFOLIO_PRINCIPAL WHERE ACCOUNT_DIV = ? AND USER_ID = ?",
                (rs, n) -> rs.getBigDecimal("PRINCIPAL_KRW"), accountDiv, ownerId());
        return rows.isEmpty() ? null : rows.get(0);
    }

    public void savePrincipal(String accountDiv, BigDecimal principal) {
        String userId = ownerId();
        int updated = jdbcTemplate.update("""
                UPDATE PORTFOLIO_PRINCIPAL
                SET PRINCIPAL_KRW = ?, UPDATED_AT = CURRENT_TIMESTAMP()
                WHERE ACCOUNT_DIV = ? AND USER_ID = ?
                """, principal, accountDiv, userId);
        if (updated == 0) {
            jdbcTemplate.update("""
                    INSERT INTO PORTFOLIO_PRINCIPAL
                        (ACCOUNT_DIV, PRINCIPAL_KRW, USER_ID, USER_KEY)
                    VALUES (?, ?, ?, ?)
                    """, accountDiv, principal, userId, ownerKey());
        }
    }

    public void deletePrincipal(String accountDiv) {
        jdbcTemplate.update(
                "DELETE FROM PORTFOLIO_PRINCIPAL WHERE ACCOUNT_DIV = ? AND USER_ID = ?",
                accountDiv, ownerId());
    }

    public void deleteHoldingsByDiv(String accountDiv) {
        jdbcTemplate.update("""
                DELETE FROM STOCK_ACCOUNT_HOLDINGS
                WHERE ACCOUNT_ID IN (
                    SELECT ACCOUNT_ID FROM STOCK_ACCOUNTS
                    WHERE ACCOUNT_DIV = ? AND USER_ID = ?
                )
                """, accountDiv, ownerId());
    }

    private String ownerId() {
        String userId = LoginSession.userId();
        if (userId == null || userId.isBlank()) {
            throw new IllegalStateException("로그인이 필요합니다.");
        }
        return userId;
    }

    private long ownerKey() {
        long userKey = LoginSession.userKey();
        if (userKey <= 0) {
            throw new IllegalStateException("로그인이 필요합니다.");
        }
        return userKey;
    }

    private String nullableCode(String shortCode) {
        return shortCode == null || shortCode.isBlank() ? null : shortCode;
    }
}

package com.example.service;

import com.example.config.SnowflakeDataSourceFactory;
import com.example.repository.StockSaleRepository;
import com.zaxxer.hikari.HikariDataSource;
import org.springframework.jdbc.core.JdbcTemplate;

import java.sql.Connection;
import java.sql.SQLException;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Opt-in Snowflake grammar/idempotency checks; uses only uniquely named session temporary tables. */
public class StockSaleSchemaChecks {
    private static final String LOCK = "STOCK_SALE_MUTATION_LOCK";
    private static final String LEDGER = "STOCK_SALE_LEDGER";

    public static void main(String[] args) throws Exception {
        if (args.length != 1 || !"--snowflake".equals(args[0])) {
            System.out.println("Pass --snowflake to check the schema using session temporary tables.");
            return;
        }
        try (HikariDataSource dataSource = (HikariDataSource) new SnowflakeDataSourceFactory().create(
                System.getenv().getOrDefault("SNOWFLAKE_DRIVER", "net.snowflake.client.jdbc.SnowflakeDriver"),
                System.getenv("SNOWFLAKE_URL"),
                System.getenv("SNOWFLAKE_USER"),
                System.getenv("SNOWFLAKE_PRIVATE_KEY_FILE"),
                System.getenv("SNOWFLAKE_PRIVATE_KEY_PASSWORD"));
             Connection connection = dataSource.getConnection()) {
            checkScenario(connection, "fresh");
            checkScenario(connection, "legacy");
            checkScenario(connection, "existing");
        }
        System.out.println("StockSaleSchemaChecks passed: fresh, legacy, existing and repeated initialization");
    }

    private static void checkScenario(Connection connection, String scenario) throws Exception {
        String prefix = "LUKA_SALE_SCHEMA_CHECK_"
                + UUID.randomUUID().toString().replace("-", "").toUpperCase();
        String lock = prefix + "_LOCK", ledger = prefix + "_LEDGER";
        if (!"fresh".equals(scenario)) {
            execute(connection, "CREATE TEMPORARY TABLE " + lock
                    + " AS SELECT 1 AS LOCK_ID, 9::NUMBER(38,0) AS VERSION"
                    + ("existing".equals(scenario) ? ", 73::NUMBER(38,0) AS MAX_HOLDING_ID" : ""));
        }
        StockSaleRepository repository = new StockSaleRepository(new JdbcTemplate() {
            @Override public <T> T queryForObject(String sql, Class<T> type) {
                if (!sql.contains("INFORMATION_SCHEMA.COLUMNS"))
                    throw new AssertionError("Expected schema metadata query only");
                String isolated = sql.replace("'STOCK_SALE_MUTATION_LOCK'", "'" + lock + "'")
                        .replace("'STOCK_SALE_LEDGER'", "'" + ledger + "'");
                if (isolated.equals(sql) || isolated.contains("'STOCK_SALE_MUTATION_LOCK'") || isolated.contains("'STOCK_SALE_LEDGER'"))
                    throw new AssertionError("Schema check must inspect only temporary tables");
                try { return type.cast(Integer.valueOf(scalar(connection, isolated))); }
                catch (SQLException exception) { throw new IllegalStateException(exception); }
            }
            @Override public void execute(String sql) {
                String isolated = sql.replace(LOCK, lock).replace(LEDGER, ledger)
                        .replace("CREATE TABLE IF NOT EXISTS", "CREATE TEMPORARY TABLE IF NOT EXISTS");
                if (isolated.equals(sql) || isolated.contains(LOCK) || isolated.contains(LEDGER))
                    throw new AssertionError("Schema check must never reference application tables");
                try { StockSaleSchemaChecks.execute(connection, isolated); }
                catch (SQLException exception) { throw new IllegalStateException(exception); }
            }
            @Override public List<Map<String, Object>> queryForList(String sql) {
                String isolated = sql.replace(LOCK, lock).replace(LEDGER, ledger);
                if (isolated.equals(sql) || isolated.contains(LOCK) || isolated.contains(LEDGER)
                        || !isolated.startsWith("SELECT ") || !isolated.endsWith("WHERE 1=0"))
                    throw new AssertionError("Read check must only query temporary tables without rows");
                try (var statement = connection.createStatement()) {
                    statement.setQueryTimeout(20);
                    try (var rows = statement.executeQuery(isolated)) {
                        require(!rows.next(), "Read check must return no data");
                    }
                    return List.of();
                } catch (SQLException exception) { throw new IllegalStateException(exception); }
            }
        });
        repository.ensureSchema();
        String expected = "legacy".equals(scenario) ? null : "existing".equals(scenario) ? "73" : "0";
        require(java.util.Objects.equals(scalar(connection, "SELECT MAX_HOLDING_ID FROM " + lock), expected),
                scenario + ": watermark must be initialized or preserved");
        execute(connection, "INSERT INTO " + ledger
                + " (SALE_ID,USER_ID,ACCOUNT_DIV,REQUEST_ID,REQUEST_FINGERPRINT,RECORDED_AT,SALE_JSON)"
                + " VALUES ('schema-check','schema-check','REAL','schema-check','schema-check',CURRENT_TIMESTAMP(),'{}')");
        execute(connection, "UPDATE " + lock + " SET VERSION=10,MAX_HOLDING_ID=91");
        repository.ensureSchema();
        repository.ensureSchema();
        require("91".equals(scalar(connection, "SELECT MAX_HOLDING_ID FROM " + lock)),
                scenario + ": restart must preserve the watermark");
        require("10".equals(scalar(connection, "SELECT VERSION FROM " + lock)),
                scenario + ": restart must preserve the lock version");
        require("1".equals(scalar(connection, "SELECT COUNT(*) FROM " + lock)),
                scenario + ": restart must not add lock rows");
        require("1".equals(scalar(connection, "SELECT COUNT(*) FROM " + ledger)),
                scenario + ": restart must preserve sale history");
    }

    private static void execute(Connection connection, String sql) throws SQLException {
        try (var statement = connection.createStatement()) {
            statement.setQueryTimeout(20);
            statement.execute(sql);
        }
    }
    private static String scalar(Connection connection, String sql) throws SQLException {
        try (var statement = connection.createStatement()) {
            statement.setQueryTimeout(20);
            try (var rows = statement.executeQuery(sql)) {
                if (!rows.next()) throw new AssertionError("Expected a result row");
                return rows.getString(1);
            }
        }
    }
    private static void require(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
}

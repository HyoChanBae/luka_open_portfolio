package com.example.service;

import com.example.api.BotConnectionRequest;
import com.example.auth.LoginSession;
import com.example.controller.BotConnectionApiController;
import com.example.repository.BotConnectionRepository;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.aop.framework.ProxyFactory;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.annotation.AnnotationTransactionAttributeSource;
import org.springframework.transaction.interceptor.TransactionInterceptor;
import org.springframework.transaction.support.AbstractPlatformTransactionManager;
import org.springframework.transaction.support.DefaultTransactionStatus;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import java.lang.reflect.Proxy;
import java.math.BigDecimal;
import java.sql.ResultSet;
import java.sql.Timestamp;
import java.util.*;
import java.util.regex.Pattern;

/** Checks the deployed schema's missing identity/defaults without modifying any live accounts. */
public class BotConnectionChecks {
    private static final String OWNER = "bot-test-user";
    private static final String ACCOUNTS = "PAPER_TRADING_ACCOUNTS", CASH = "ACCOUNT_CASH_BALANCES";
    private static final String INSTANCES = "USER_BOT_INSTANCES", BOT_CASH = "BOT_INSTANCE_CASH_BALANCES";
    private static final Timestamp NOW = Timestamp.valueOf("2026-11-05 03:00:00");

    private static class FixtureJdbc extends JdbcTemplate {
        Map<String, List<Map<String, Object>>> tables = new LinkedHashMap<>();
        final Map<String, Long> sequences = new HashMap<>();
        boolean transaction;
        String failTable;
        FixtureJdbc() {
            sequences.put("LUKA_USER_KEY_SEQ", 42L);
            for (String name : List.of(ACCOUNTS, CASH, INSTANCES, BOT_CASH)) tables.put(name, new ArrayList<>());
            tables.get(ACCOUNTS).add(row("ACCOUNT_ID", 42L, "USER_ID", "someone-else", "ACCOUNT_NAME", "다른 계좌", "STATUS", "ACTIVE"));
            tables.get(CASH).add(row("ACCOUNT_ID", 42L, "CURRENCY", "KRW", "BALANCE", new BigDecimal("9999")));
            tables.get(INSTANCES).add(row("INSTANCE_ID", 900L, "USER_ID", "someone-else", "ACCOUNT_ID", 42L, "BOT_ID", 1L, "STATUS", "ACTIVE"));
            tables.get(INSTANCES).add(row("INSTANCE_ID", 44L, "USER_ID", "someone-else", "ACCOUNT_ID", 42L, "BOT_ID", 2L, "STATUS", "ACTIVE"));
        }
        @Override public void execute(String sql) {
            require(!transaction, "Schema DDL must never commit a partially completed connection");
            if (sql.startsWith("ALTER TABLE") && sql.contains("IF NOT EXISTS") && sql.contains("DEFAULT")) {
                throw new org.springframework.jdbc.BadSqlGrammarException("schema initialization", sql,
                        new java.sql.SQLException("Snowflake ADD COLUMN IF NOT EXISTS cannot specify DEFAULT"));
            }
            require(!sql.contains("SEQUENCE"), "Runtime role has no sequence DDL permission; use the provisioned sequence");
            require(sql.startsWith("CREATE TABLE IF NOT EXISTS") || sql.startsWith("ALTER TABLE"), "Unexpected schema mutation");
        }
        @Override public <T> T queryForObject(String sql, Class<T> type) { return queryForObject(sql, type, new Object[0]); }
        @Override public <T> T queryForObject(String sql, Class<T> type, Object... args) {
            if (sql.endsWith(".NEXTVAL")) {
                String key = sql.substring(7, sql.length() - 8);
                Long id = sequences.get(key); require(id != null, "Sequence must be provisioned before connecting");
                sequences.put(key, id + 1); return type.cast(id);
            }
            var occupied = Pattern.compile("SELECT COUNT\\(\\*\\) FROM (\\w+) WHERE (\\w+)=\\?").matcher(sql);
            if (occupied.matches()) return type.cast((int)tables.get(occupied.group(1)).stream()
                    .filter(r -> Objects.equals(r.get(occupied.group(2)), args[0])).count());
            if (sql.contains("BOT_SENARIO")) return type.cast((Long)args[0] <= 3 ? 1 : 0);
            if (sql.contains("COUNT(*)") && sql.contains(INSTANCES)) return type.cast((int)tables.get(INSTANCES).stream()
                    .filter(r -> Objects.equals(r.get("ACCOUNT_ID"), args[0]) && Objects.equals(r.get("BOT_ID"), args[1])
                            && Objects.equals(r.get("USER_ID"), args[2]) && !"DISCONNECTED".equals(r.get("STATUS"))).count());
            throw new AssertionError("Unexpected query: " + sql);
        }
        @Override public int update(String sql, Object... args) {
            if (sql.stripLeading().startsWith("UPDATE")) {
                int changed = 0;
                for (var item : tables.get(INSTANCES)) {
                    if (Objects.equals(item.get("INSTANCE_ID"), args[0]) && Objects.equals(item.get("USER_ID"), args[1])
                            && !"DISCONNECTED".equals(item.get("STATUS"))) {
                        item.put("STATUS", "DISCONNECTED"); changed++;
                    }
                }
                return changed;
            }
            var insert = Pattern.compile("INSERT INTO (\\w+)\\s*\\((.*?)\\)\\s*VALUES\\s*\\((.*)\\)", Pattern.DOTALL).matcher(sql.trim());
            require(insert.matches(), "Unexpected insert: " + sql);
            String table = insert.group(1);
            if (table.equals(failTable)) throw new DataIntegrityViolationException("fixture cash insert failed");
            String[] columns = insert.group(2).split(","), values = insert.group(3).split(",");
            require(columns.length == values.length, "Insert column count must match values");
            var item = new LinkedHashMap<String, Object>(); int index = 0;
            for (int i = 0; i < columns.length; i++) {
                String value = values[i].trim();
                Object actual = value.equals("?") ? args[index++] : value.equals("CURRENT_TIMESTAMP()") ? NOW
                        : value.startsWith("'") ? value.substring(1, value.length() - 1) : new BigDecimal(value);
                item.put(columns[i].trim(), actual);
            }
            // The actual legacy tables have no generated IDs, ACTIVE status or timestamp defaults.
            for (String required : switch (table) {
                case ACCOUNTS -> List.of("ACCOUNT_ID", "ACCOUNT_KEY", "USER_KEY", "USER_ID", "ACCOUNT_NAME", "STATUS", "CREATED_AT", "UPDATED_AT");
                case CASH -> List.of("ACCOUNT_ID", "CURRENCY", "BALANCE", "UPDATED_AT");
                case INSTANCES -> List.of("INSTANCE_ID", "USER_KEY", "USER_ID", "BOT_ID", "STRATEGY_SOURCE", "ACCOUNT_ID", "STATUS", "CONNECTED_AT", "CREATED_AT", "UPDATED_AT");
                case BOT_CASH -> List.of("INSTANCE_ID", "ACCOUNT_ID", "CURRENCY", "BALANCE", "RESERVED", "UPDATED_AT");
                default -> throw new AssertionError("Unknown table");
            }) if (item.get(required) == null) throw new DataIntegrityViolationException("Missing required " + table + "." + required);
            tables.get(table).add(item); return 1;
        }
        @Override public <T> List<T> query(String sql, RowMapper<T> mapper, Object... args) {
            require(sql.contains("SELECT a.ACCOUNT_ID"), "Unexpected account query");
            var result = new ArrayList<T>();
            for (var account : tables.get(ACCOUNTS)) {
                if (!Objects.equals(account.get("USER_ID"), args[0]) || !"ACTIVE".equals(account.get("STATUS"))) continue;
                for (var cash : tables.get(CASH)) {
                    if (!Objects.equals(cash.get("ACCOUNT_ID"), account.get("ACCOUNT_ID"))) continue;
                    if (sql.contains("c.CURRENCY='KRW'") && !"KRW".equals(cash.get("CURRENCY"))) continue;
                    BigDecimal allocated = BigDecimal.ZERO;
                    for (var instance : tables.get(INSTANCES)) {
                        if (!Objects.equals(instance.get("ACCOUNT_ID"), account.get("ACCOUNT_ID")) || "DISCONNECTED".equals(instance.get("STATUS"))) continue;
                        for (var balance : tables.get(BOT_CASH)) if (Objects.equals(balance.get("INSTANCE_ID"), instance.get("INSTANCE_ID"))) allocated = allocated.add((BigDecimal)balance.get("BALANCE"));
                    }
                    var accountView = new LinkedHashMap<>(account);
                    accountView.putAll(row("BALANCE", cash.get("BALANCE"), "RESERVED", BigDecimal.ZERO, "ALLOCATED", allocated));
                    ResultSet rs = (ResultSet)Proxy.newProxyInstance(ResultSet.class.getClassLoader(), new Class<?>[]{ResultSet.class}, (proxy, method, values) -> {
                        Object value = accountView.get(values[0]);
                        return method.getName().equals("getLong") ? ((Number)value).longValue() : value;
                    });
                    try { result.add(mapper.mapRow(rs, result.size())); } catch (Exception ex) { throw new AssertionError(ex); }
                }
            }
            return result;
        }
        Map<String, List<Map<String, Object>>> copy() {
            var copy = new LinkedHashMap<String, List<Map<String, Object>>>();
            tables.forEach((name, rows) -> { var list = new ArrayList<Map<String, Object>>(); rows.forEach(r -> list.add(new LinkedHashMap<>(r))); copy.put(name, list); });
            return copy;
        }
    }

    private static class FixtureTransactions extends AbstractPlatformTransactionManager {
        final FixtureJdbc jdbc;
        Map<String, List<Map<String, Object>>> before;
        FixtureTransactions(FixtureJdbc jdbc) { this.jdbc = jdbc; }
        @Override protected Object doGetTransaction() { return new Object(); }
        @Override protected void doBegin(Object transaction, TransactionDefinition definition) { before = jdbc.copy(); jdbc.transaction = true; }
        @Override protected void doCommit(DefaultTransactionStatus status) { jdbc.transaction = false; }
        @Override protected void doRollback(DefaultTransactionStatus status) { jdbc.tables = before; jdbc.transaction = false; }
    }

    public static void main(String[] args) {
        bindSession();
        try {
            var jdbc = new FixtureJdbc(); var repository = new BotConnectionRepository(jdbc); repository.ensureSchema();
            var proxy = new ProxyFactory(new BotConnectionService(repository));
            proxy.addAdvice(new TransactionInterceptor(new FixtureTransactions(jdbc), new AnnotationTransactionAttributeSource()));
            var service = (BotConnectionService)proxy.getProxy();
            long instanceId = service.connect(request(null, 1L, "10000000"));
            require(instanceId == 45, "Instance ID skips an occupied legacy ID using the provisioned sequence");
            var account = service.accounts().get(0);
            require(account.accountId() == 43 && account.balance().intValueExact() == 10000000, "New account gets an explicit ID and cash");
            require(account.availableToAllocate().signum() == 0, "Allocation is deducted exactly once");
            var instance = jdbc.tables.get(INSTANCES).get(2);
            require("PAPER".equals(instance.get("EXECUTION_MODE")), "Missing mode defaults to paper");
            require(OWNER.equals(instance.get("USER_ID")), "Connection stays with the signed-in owner");
            require(Objects.equals(instance.get("USER_KEY"), 7L), "Generated instance ID cannot replace the owner's member key");
            reject(() -> service.connect(request(43L, 1L, "100")), "이미 연결");
            reject(() -> service.connect(request(43L, 2L, "100")), "초과");
            reject(() -> service.connect(request(42L, 2L, "100")), "본인의");
            reject(() -> service.connect(request(null, 99L, "100")), "사용할 수 없는");
            var live = request(null, 2L, "100"); live.setExecutionMode("LIVE");
            reject(() -> service.connect(live), "모의 투자만");

            service.disconnect(instanceId);
            var existing = request(43L, 2L, "5000000"); existing.setExecutionMode("  ");
            long second = service.connect(existing);
            require(second == 46 && jdbc.tables.get(ACCOUNTS).size() == 2 && jdbc.tables.get(CASH).size() == 2,
                    "Reusing an account does not create or duplicate its cash");
            require(service.accounts().get(0).availableToAllocate().intValueExact() == 5000000, "Reused account keeps remaining allocation");
            jdbc.tables.get(CASH).add(row("ACCOUNT_ID", 43L, "CURRENCY", "USD", "BALANCE", new BigDecimal("999")));
            require(service.accounts().size() == 1 && service.accounts().get(0).balance().intValueExact() == 10000000,
                    "Foreign currency cash cannot appear as won allocation");

            var before = jdbc.copy(); jdbc.failTable = BOT_CASH;
            try { service.connect(request(null, 3L, "1000")); throw new AssertionError("Expected cash failure"); }
            catch (DataIntegrityViolationException expected) { }
            require(before.equals(jdbc.tables), "Failure rolls back account, cash and instance together");
            jdbc.failTable = null;
            repository.ensureSchema();
            require(service.connect(request(null, 3L, "1000")) == 50, "Restart never resets a sequence or reuses a failed ID");

            var logger = java.util.logging.Logger.getLogger(BotConnectionApiController.class.getName());
            var previousLevel = logger.getLevel(); logger.setLevel(java.util.logging.Level.OFF);
            try {
                var controller = new BotConnectionApiController(new BotConnectionService(repository) {
                    @Override public List<com.example.model.BotConnection> connections() { throw new DataIntegrityViolationException("PreparedStatementCallback; SQL INSERT INTO PRIVATE_TABLE"); }
                });
                var response = controller.list();
                require(response.getStatusCode().value() == 500 && !response.getBody().toString().contains("PRIVATE_TABLE"), "Storage errors do not expose SQL in the form");
            } finally { logger.setLevel(previousLevel); }
            System.out.println("BotConnectionChecks passed: generated IDs, legacy defaults, allocation, ownership, rollback and safe errors");
        } finally { RequestContextHolder.resetRequestAttributes(); }
    }
    private static BotConnectionRequest request(Long account, long bot, String amount) {
        var request = new BotConnectionRequest(); request.setAccountId(account); request.setAccountName("토스"); request.setBotId(bot); request.setAllocatedAmount(new BigDecimal(amount)); return request;
    }
    private static void bindSession() {
        HttpSession session = (HttpSession)Proxy.newProxyInstance(HttpSession.class.getClassLoader(), new Class<?>[]{HttpSession.class}, (proxy, method, args) ->
                method.getName().equals("getAttribute") ? LoginSession.USER_ID.equals(args[0]) ? OWNER : LoginSession.USER_KEY.equals(args[0]) ? 7L : null : null);
        HttpServletRequest request = (HttpServletRequest)Proxy.newProxyInstance(HttpServletRequest.class.getClassLoader(), new Class<?>[]{HttpServletRequest.class}, (proxy, method, args) -> method.getName().equals("getSession") ? session : null);
        RequestContextHolder.setRequestAttributes(new ServletRequestAttributes(request));
    }
    private static Map<String, Object> row(Object... values) { var row = new LinkedHashMap<String, Object>(); for (int i = 0; i < values.length; i += 2) row.put((String)values[i], values[i + 1]); return row; }
    private static void reject(Runnable action, String message) { try { action.run(); throw new AssertionError("Expected validation rejection"); } catch (IllegalArgumentException ex) { require(ex.getMessage().contains(message), "Unexpected validation error"); } }
    private static void require(boolean value, String message) { if (!value) throw new AssertionError(message); }
}

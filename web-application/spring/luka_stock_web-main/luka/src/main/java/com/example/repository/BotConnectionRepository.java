package com.example.repository;

import com.example.auth.LoginSession;
import com.example.model.BotConnection;
import com.example.model.ConnectedBotTrade;
import com.example.model.PaperAccount;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

import java.math.BigDecimal;
import java.sql.Timestamp;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.UUID;

@Repository
public class BotConnectionRepository {
    private static final DateTimeFormatter DISPLAY_TIME = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");
    // This pre-provisioned application sequence is also used by signup (its name is historical).
    // Sharing it provides unique concurrent IDs without granting CREATE SEQUENCE to the runtime role.
    // Account/instance IDs are independent of the authenticated owner's USER_KEY.
    private static final String ID_SEQUENCE = "LUKA_USER_KEY_SEQ";
    private final JdbcTemplate jdbcTemplate;

    public BotConnectionRepository(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public void ensureSchema() {
        jdbcTemplate.execute("""
                CREATE TABLE IF NOT EXISTS PAPER_TRADING_ACCOUNTS (
                    ACCOUNT_ID NUMBER NOT NULL,
                    ACCOUNT_KEY VARCHAR(36) NOT NULL UNIQUE,
                    USER_KEY NUMBER NOT NULL,
                    USER_ID VARCHAR(100) NOT NULL,
                    ACCOUNT_NAME VARCHAR(200) NOT NULL,
                    BASE_CURRENCY VARCHAR(10) DEFAULT 'KRW',
                    STATUS VARCHAR(20) DEFAULT 'ACTIVE',
                    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
                    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
                )
                """);
        jdbcTemplate.execute("""
                CREATE TABLE IF NOT EXISTS ACCOUNT_CASH_BALANCES (
                    ACCOUNT_ID NUMBER NOT NULL,
                    CURRENCY VARCHAR(10) NOT NULL,
                    BALANCE NUMBER(18, 2) NOT NULL,
                    USER_KEY NUMBER,
                    USER_ID VARCHAR(100),
                    RESERVED NUMBER(18, 2) DEFAULT 0 NOT NULL,
                    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
                    PRIMARY KEY (ACCOUNT_ID, CURRENCY)
                )
                """);
        jdbcTemplate.execute("""
                CREATE TABLE IF NOT EXISTS USER_BOT_INSTANCES (
                    INSTANCE_ID NUMBER NOT NULL,
                    INSTANCE_KEY VARCHAR(36) NOT NULL UNIQUE,
                    USER_KEY NUMBER NOT NULL,
                    USER_ID VARCHAR(100) NOT NULL,
                    ACCOUNT_ID NUMBER NOT NULL,
                    BOT_ID NUMBER NOT NULL,
                    STRATEGY_SOURCE VARCHAR(30) DEFAULT 'BOT_SENARIO' NOT NULL,
                    EXECUTION_MODE VARCHAR(20) DEFAULT 'PAPER' NOT NULL,
                    ALLOCATED_AMOUNT NUMBER(18, 2) NOT NULL,
                    STATUS VARCHAR(20) DEFAULT 'ACTIVE' NOT NULL,
                    CONNECTED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
                    DISCONNECTED_AT TIMESTAMP_NTZ,
                    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
                    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
                )
                """);
        // ALTER ADD IF NOT EXISTS cannot include DEFAULT in Snowflake. Inserts supply these values.
        jdbcTemplate.execute("""
                ALTER TABLE USER_BOT_INSTANCES
                ADD COLUMN IF NOT EXISTS CONNECTED_AT TIMESTAMP_NTZ
                """);
        jdbcTemplate.execute("""
                ALTER TABLE USER_BOT_INSTANCES
                ADD COLUMN IF NOT EXISTS DISCONNECTED_AT TIMESTAMP_NTZ
                """);
        jdbcTemplate.execute("ALTER TABLE ACCOUNT_CASH_BALANCES ADD COLUMN IF NOT EXISTS USER_KEY NUMBER");
        jdbcTemplate.execute("ALTER TABLE ACCOUNT_CASH_BALANCES ADD COLUMN IF NOT EXISTS USER_ID VARCHAR(100)");
        jdbcTemplate.execute("ALTER TABLE USER_BOT_INSTANCES ADD COLUMN IF NOT EXISTS STRATEGY_SOURCE VARCHAR(30)");
        jdbcTemplate.execute("ALTER TABLE USER_BOT_INSTANCES ADD COLUMN IF NOT EXISTS INSTANCE_KEY VARCHAR(36)");
        jdbcTemplate.execute("ALTER TABLE USER_BOT_INSTANCES ADD COLUMN IF NOT EXISTS EXECUTION_MODE VARCHAR(20)");
        jdbcTemplate.execute("ALTER TABLE USER_BOT_INSTANCES ADD COLUMN IF NOT EXISTS ALLOCATED_AMOUNT NUMBER(18, 2)");
        jdbcTemplate.execute("""
                CREATE TABLE IF NOT EXISTS BOT_INSTANCE_CASH_BALANCES (
                    INSTANCE_ID NUMBER NOT NULL,
                    ACCOUNT_ID NUMBER NOT NULL,
                    CURRENCY VARCHAR(10) NOT NULL,
                    BALANCE NUMBER(18, 2) NOT NULL,
                    RESERVED NUMBER(18, 2) DEFAULT 0 NOT NULL,
                    UPDATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
                    PRIMARY KEY (INSTANCE_ID, CURRENCY)
                )
                """);
    }

    private long nextId(String table, String column) {
        // Older rows may use a separate numbering scheme. Never reuse another owner's existing ID.
        for (int attempt = 0; attempt < 1000; attempt++) {
            Long id = jdbcTemplate.queryForObject("SELECT " + ID_SEQUENCE + ".NEXTVAL", Long.class);
            if (id == null || id <= 0) throw new IllegalStateException("봇 연결 번호를 생성하지 못했습니다.");
            Integer existing = jdbcTemplate.queryForObject(
                    "SELECT COUNT(*) FROM " + table + " WHERE " + column + "=?", Integer.class, id);
            if (existing != null && existing == 0) return id;
        }
        throw new IllegalStateException("사용 가능한 봇 연결 번호를 생성하지 못했습니다.");
    }

    public List<PaperAccount> findAccounts() {
        return jdbcTemplate.query("""
                SELECT a.ACCOUNT_ID, a.ACCOUNT_NAME, a.BASE_CURRENCY,
                       c.BALANCE, 0 AS RESERVED,
                       COALESCE(SUM(CASE WHEN i.STATUS<>'DISCONNECTED' THEN ib.BALANCE ELSE 0 END), 0) AS ALLOCATED
                FROM PAPER_TRADING_ACCOUNTS a
                JOIN ACCOUNT_CASH_BALANCES c ON c.ACCOUNT_ID=a.ACCOUNT_ID AND c.CURRENCY='KRW'
                LEFT JOIN USER_BOT_INSTANCES i ON i.ACCOUNT_ID=a.ACCOUNT_ID
                LEFT JOIN BOT_INSTANCE_CASH_BALANCES ib
                  ON ib.INSTANCE_ID=i.INSTANCE_ID AND ib.CURRENCY='KRW'
                WHERE a.USER_ID=? AND a.STATUS='ACTIVE'
                GROUP BY a.ACCOUNT_ID, a.ACCOUNT_NAME, a.BASE_CURRENCY, c.BALANCE
                ORDER BY a.ACCOUNT_ID
                """, (rs, n) -> {
            BigDecimal balance = rs.getBigDecimal("BALANCE");
            BigDecimal reserved = rs.getBigDecimal("RESERVED");
            BigDecimal allocated = rs.getBigDecimal("ALLOCATED");
            return new PaperAccount(rs.getLong("ACCOUNT_ID"), rs.getString("ACCOUNT_NAME"),
                    rs.getString("BASE_CURRENCY"), balance, reserved, allocated,
                    balance.subtract(reserved).subtract(allocated));
        }, ownerId());
    }

    public long createAccount(String accountName, BigDecimal initialAmount) {
        long userKey = ownerKey();
        String userId = ownerId();
        long accountId = nextId("PAPER_TRADING_ACCOUNTS", "ACCOUNT_ID");
        String key = UUID.randomUUID().toString();
        jdbcTemplate.update("""
                INSERT INTO PAPER_TRADING_ACCOUNTS
                    (ACCOUNT_ID, ACCOUNT_KEY, USER_KEY, USER_ID, ACCOUNT_NAME, BASE_CURRENCY,
                     STATUS, CREATED_AT, UPDATED_AT)
                VALUES (?, ?, ?, ?, ?, 'KRW', 'ACTIVE', CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP())
                """, accountId, key, userKey, userId, accountName);
        jdbcTemplate.update("""
                INSERT INTO ACCOUNT_CASH_BALANCES
                    (ACCOUNT_ID, CURRENCY, BALANCE, USER_KEY, USER_ID, UPDATED_AT)
                VALUES (?, 'KRW', ?, ?, ?, CURRENT_TIMESTAMP())
                """, accountId, initialAmount, userKey, userId);
        return accountId;
    }

    public PaperAccount findOwnedAccount(long accountId) {
        return findAccounts().stream().filter(a -> a.accountId() == accountId).findFirst().orElse(null);
    }

    public boolean activeBotExists(long botId) {
        Integer count = jdbcTemplate.queryForObject(
                "SELECT COUNT(*) FROM BOT_SENARIO WHERE BOT_ID=? AND IS_ACTIVE='Y'",
                Integer.class, botId);
        return count != null && count > 0;
    }

    public boolean activeConnectionExists(long accountId, long botId) {
        Integer count = jdbcTemplate.queryForObject("""
                SELECT COUNT(*) FROM USER_BOT_INSTANCES
                WHERE ACCOUNT_ID=? AND BOT_ID=? AND USER_ID=? AND STATUS<>'DISCONNECTED'
                """, Integer.class, accountId, botId, ownerId());
        return count != null && count > 0;
    }

    public long createConnection(long accountId, long botId, String mode, BigDecimal amount) {
        long userKey = ownerKey();
        String userId = ownerId();
        long instanceId = nextId("USER_BOT_INSTANCES", "INSTANCE_ID");
        String key = UUID.randomUUID().toString();
        jdbcTemplate.update("""
                INSERT INTO USER_BOT_INSTANCES
                    (INSTANCE_ID, INSTANCE_KEY, USER_KEY, USER_ID, ACCOUNT_ID, BOT_ID, STRATEGY_SOURCE,
                     EXECUTION_MODE, ALLOCATED_AMOUNT, STATUS, CONNECTED_AT, CREATED_AT, UPDATED_AT)
                VALUES (?, ?, ?, ?, ?, ?, 'BOT_SENARIO', ?, ?, 'ACTIVE', CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP())
                """, instanceId, key, userKey, userId, accountId, botId, mode, amount);
        jdbcTemplate.update("""
                INSERT INTO BOT_INSTANCE_CASH_BALANCES
                    (INSTANCE_ID, ACCOUNT_ID, CURRENCY, BALANCE, RESERVED, UPDATED_AT)
                VALUES (?, ?, 'KRW', ?, 0, CURRENT_TIMESTAMP())
                """, instanceId, accountId, amount);
        return instanceId;
    }

    public List<BotConnection> findConnections() {
        return jdbcTemplate.query("""
                SELECT i.INSTANCE_ID, i.ACCOUNT_ID, a.ACCOUNT_NAME, i.BOT_ID,
                       b.BOT_CODE, b.BOT_NAME, b.MODEL_TYPE, i.EXECUTION_MODE,
                       i.ALLOCATED_AMOUNT, i.STATUS,
                       COALESCE(i.CONNECTED_AT, i.CREATED_AT) AS CONNECTED_AT
                FROM USER_BOT_INSTANCES i
                JOIN PAPER_TRADING_ACCOUNTS a ON a.ACCOUNT_ID=i.ACCOUNT_ID
                JOIN BOT_SENARIO b ON b.BOT_ID=i.BOT_ID
                WHERE i.USER_ID=? AND i.STATUS<>'DISCONNECTED'
                ORDER BY CONNECTED_AT DESC, i.INSTANCE_ID DESC
                """, (rs, n) -> {
            Timestamp connected = rs.getTimestamp("CONNECTED_AT");
            return new BotConnection(rs.getLong("INSTANCE_ID"), rs.getLong("ACCOUNT_ID"),
                    rs.getString("ACCOUNT_NAME"), rs.getLong("BOT_ID"), rs.getString("BOT_CODE"),
                    rs.getString("BOT_NAME"), rs.getString("MODEL_TYPE"), rs.getString("EXECUTION_MODE"),
                    rs.getBigDecimal("ALLOCATED_AMOUNT"), rs.getString("STATUS"),
                    connected == null ? null : connected.toLocalDateTime().format(DISPLAY_TIME));
        }, ownerId());
    }

    public List<ConnectedBotTrade> findConnectedTrades() {
        return jdbcTemplate.query("""
                SELECT TO_VARCHAR(t.TRADE_ID) AS FILL_ID,
                       i.INSTANCE_ID, i.ACCOUNT_ID, a.ACCOUNT_NAME,
                       i.BOT_ID, b.BOT_NAME, t.SYMBOL,
                       COALESCE(t.SYMBOL_NAME, q.SYMBOL_NAME) AS SYMBOL_NAME,
                       t.SELECT_REASON, t.BUY_PRICE, t.BUY_QTY AS QUANTITY,
                       q.CURRENT_PRICE,
                       TRY_TO_TIMESTAMP_NTZ(TO_VARCHAR(t.BUY_AT)) AS BOUGHT_AT
                FROM USER_BOT_INSTANCES i
                JOIN PAPER_TRADING_ACCOUNTS a
                  ON a.ACCOUNT_ID=i.ACCOUNT_ID
                JOIN BOT_SENARIO b
                  ON b.BOT_ID=i.BOT_ID
                JOIN BOT_TRADE_SENARIO t
                  ON t.BOT_ID=i.BOT_ID
                 AND TRY_TO_TIMESTAMP_NTZ(TO_VARCHAR(t.BUY_AT)) >= COALESCE(i.CONNECTED_AT, i.CREATED_AT)
                LEFT JOIN (
                    SELECT SYMBOL, SYMBOL_NAME, CURRENT_PRICE
                    FROM BOT_TRADE_CURRENT_INFO
                    QUALIFY ROW_NUMBER() OVER (
                        PARTITION BY TRIM(TO_VARCHAR(SYMBOL))
                        ORDER BY UPDATE_DT DESC NULLS LAST, CREATE_DT DESC NULLS LAST
                    ) = 1
                ) q ON (
                    TRIM(TO_VARCHAR(q.SYMBOL))=TRIM(TO_VARCHAR(t.SYMBOL))
                    OR SPLIT_PART(TRIM(TO_VARCHAR(q.SYMBOL)), '.', 1)=TRIM(TO_VARCHAR(t.SYMBOL))
                    OR TRIM(TO_VARCHAR(q.SYMBOL))=SPLIT_PART(TRIM(TO_VARCHAR(t.SYMBOL)), '.', 1)
                )
                WHERE i.USER_ID=?
                QUALIFY ROW_NUMBER() OVER (
                    PARTITION BY i.INSTANCE_ID, t.TRADE_ID
                    ORDER BY q.CURRENT_PRICE DESC NULLS LAST
                ) = 1
                ORDER BY BOUGHT_AT DESC, t.TRADE_ID DESC
                """, (rs, n) -> {
            Timestamp boughtAt = rs.getTimestamp("BOUGHT_AT");
            return new ConnectedBotTrade(
                    rs.getString("FILL_ID"), rs.getLong("INSTANCE_ID"), rs.getLong("ACCOUNT_ID"),
                    rs.getString("ACCOUNT_NAME"), rs.getLong("BOT_ID"), rs.getString("BOT_NAME"),
                    rs.getString("SYMBOL"), rs.getString("SYMBOL_NAME"), rs.getString("SELECT_REASON"),
                    rs.getBigDecimal("BUY_PRICE"), rs.getBigDecimal("QUANTITY"),
                    rs.getBigDecimal("CURRENT_PRICE"),
                    boughtAt == null ? null : boughtAt.toLocalDateTime().format(DISPLAY_TIME));
        }, ownerId());
    }

    public LocalDateTime findLatestCurrentPriceUpdateDt() {
        List<LocalDateTime> rows = jdbcTemplate.query("""
                SELECT UPDATE_DT
                FROM BOT_TRADE_CURRENT_INFO
                ORDER BY UPDATE_DT DESC
                LIMIT 1
                """, (rs, i) -> {
            Timestamp updatedAt = rs.getTimestamp("UPDATE_DT");
            return updatedAt == null ? null : updatedAt.toLocalDateTime();
        });
        return rows.isEmpty() ? null : rows.get(0);
    }

    public int disconnect(long instanceId) {
        return jdbcTemplate.update("""
                UPDATE USER_BOT_INSTANCES
                SET STATUS='DISCONNECTED', DISCONNECTED_AT=CURRENT_TIMESTAMP(),
                    UPDATED_AT=CURRENT_TIMESTAMP()
                WHERE INSTANCE_ID=? AND USER_ID=? AND STATUS<>'DISCONNECTED'
                """, instanceId, ownerId());
    }

    private String ownerId() {
        String userId = LoginSession.userId();
        if (userId == null || userId.isBlank()) throw new IllegalStateException("로그인이 필요합니다.");
        return userId;
    }

    private long ownerKey() {
        long userKey = LoginSession.userKey();
        if (userKey <= 0) throw new IllegalStateException("로그인이 필요합니다.");
        return userKey;
    }
}

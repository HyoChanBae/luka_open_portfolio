package com.example.repository;

import com.example.auth.LoginSession;
import com.example.model.StockSale;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.core.io.ClassPathResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.sql.Timestamp;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.List;

@Repository
public class StockSaleRepository {
    private static final String LEDGER = "STOCK_SALE_LEDGER";
    private static final ZoneId KOREA = ZoneId.of("Asia/Seoul");
    private final JdbcTemplate jdbc;
    private final ObjectMapper json = new ObjectMapper();
    public StockSaleRepository(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    public record Lot(long holdingId, long accountId, String brokerName, String accountDiv,
            String stockName, String shortCode, String marketScope, String currencyCode,
            BigDecimal quantity, BigDecimal avgBuyPrice, BigDecimal exchangeRate, Instant createdAt) {
        public String registeredDate() {
            return createdAt == null ? null : createdAt.atZone(KOREA)
                    .format(DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss"));
        }
    }
    public record Saved(String fingerprint, StockSale sale) {}

    public String owner() {
        String owner = LoginSession.userId();
        if (owner == null || owner.isBlank()) throw new IllegalStateException("로그인이 필요합니다.");
        return owner;
    }
    public void ensureSchema() throws java.io.IOException {
        // Runtime roles need data privileges, not ownership of an already migrated table.
        Integer columns = jdbc.queryForObject("""
                SELECT COUNT(*) FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA=CURRENT_SCHEMA() AND (
                    (TABLE_NAME='STOCK_SALE_MUTATION_LOCK'
                     AND COLUMN_NAME IN ('LOCK_ID','VERSION','MAX_HOLDING_ID'))
                    OR (TABLE_NAME='STOCK_SALE_LEDGER'
                        AND COLUMN_NAME IN ('SALE_ID','USER_ID','ACCOUNT_DIV','REQUEST_ID',
                                            'REQUEST_FINGERPRINT','RECORDED_AT','SALE_JSON')))
                """, Integer.class);
        if (Integer.valueOf(10).equals(columns)) {
            verifySchemaReadable();
            return;
        }
        String sql;
        try (var input = new ClassPathResource("sql/stock_sale_ledger.sql").getInputStream()) {
            sql = new String(input.readAllBytes(), StandardCharsets.UTF_8).replaceAll("(?m)^--.*$", "");
        }
        for (String statement : sql.split(";")) if (!statement.isBlank()) jdbc.execute(statement.trim());
        verifySchemaReadable();
    }
    private void verifySchemaReadable() {
        // Metadata visibility alone does not guarantee SELECT access to these tables.
        jdbc.queryForList("SELECT LOCK_ID,VERSION,MAX_HOLDING_ID"
                + " FROM STOCK_SALE_MUTATION_LOCK WHERE 1=0");
        jdbc.queryForList("SELECT SALE_ID,USER_ID,ACCOUNT_DIV,REQUEST_ID,REQUEST_FINGERPRINT,RECORDED_AT,SALE_JSON"
                + " FROM " + LEDGER + " WHERE 1=0");
    }
    /** Call only inside the same Spring transaction as every following holding mutation. */
    public void lockMutations() {
        if (!TransactionSynchronizationManager.isActualTransactionActive())
            throw new IllegalStateException("매도 저장에는 데이터베이스 트랜잭션이 필요합니다.");
        if (jdbc.update("UPDATE STOCK_SALE_MUTATION_LOCK SET VERSION=VERSION+1,MAX_HOLDING_ID="
                + "GREATEST(COALESCE(MAX_HOLDING_ID,0),(SELECT COALESCE(MAX(HOLDING_ID),0)"
                + " FROM STOCK_ACCOUNT_HOLDINGS))") != 1)
            throw new IllegalStateException("매도 원장 초기화 상태를 확인해 주세요.");
    }

    /** The high-water mark prevents a fully sold last holding ID from being reused. */
    public long nextHoldingId() {
        if (!TransactionSynchronizationManager.isActualTransactionActive())
            throw new IllegalStateException("보유 번호 생성에는 데이터베이스 트랜잭션이 필요합니다.");
        if (jdbc.update("UPDATE STOCK_SALE_MUTATION_LOCK SET MAX_HOLDING_ID="
                + "GREATEST(COALESCE(MAX_HOLDING_ID,0),(SELECT COALESCE(MAX(HOLDING_ID),0)"
                + " FROM STOCK_ACCOUNT_HOLDINGS))+1") != 1)
            throw new IllegalStateException("보유 번호 생성 상태를 확인해 주세요.");
        Long next = jdbc.queryForObject("SELECT MAX_HOLDING_ID FROM STOCK_SALE_MUTATION_LOCK", Long.class);
        if (next == null || next <= 0 || next > 9007199254740991L)
            throw new IllegalStateException("보유 번호의 저장 범위를 초과했습니다.");
        return next;
    }

    /** Prevent a stale grid/import from restoring shares already consumed by a sale. */
    public void assertHoldingCurrent(Long id, BigDecimal expected) {
        if (id == null) return;
        var quantities = jdbc.query("SELECT H.QUANTITY FROM STOCK_ACCOUNT_HOLDINGS H"
                + " WHERE H.HOLDING_ID=? AND (H.USER_ID=? OR H.USER_ID IS NULL)"
                + " AND EXISTS (SELECT 1 FROM STOCK_ACCOUNTS A"
                + " WHERE A.ACCOUNT_ID=H.ACCOUNT_ID AND A.USER_ID=? AND A.IS_ACTIVE=TRUE)",
                (rs, n) -> rs.getBigDecimal(1), id, owner(), owner());
        if (quantities.size() != 1) throw new IllegalStateException("보유 내역이 삭제되거나 변경되었습니다. 새로고침해 주세요.");
        if (expected != null) {
            if (quantities.get(0) == null || quantities.get(0).compareTo(expected) != 0)
                throw new IllegalStateException("보유 수량이 변경되었습니다. 새로고침 후 다시 저장해 주세요.");
        } else {
            var sales = jdbc.query("SELECT L.SALE_ID FROM " + LEDGER
                    + " L,LATERAL FLATTEN(INPUT=>PARSE_JSON(L.SALE_JSON):allocations) A"
                    + " WHERE L.USER_ID=? AND A.VALUE:holdingId::NUMBER=? LIMIT 1",
                    (rs, n) -> rs.getString(1), owner(), id);
            if (!sales.isEmpty()) throw new IllegalStateException("매도한 보유 내역의 최신 수량을 확인해야 합니다. 새로고침 후 다시 저장해 주세요.");
        }
    }

    public List<Lot> lots(String div) {
        return jdbc.query("""
                SELECT H.HOLDING_ID,H.ACCOUNT_ID,A.BROKER_NAME,A.ACCOUNT_DIV,
                       COALESCE(S.STOCK_NAME,H.STOCK_NAME) AS STOCK_NAME,H.SHORT_CODE,
                       H.MARKET_SCOPE,H.CURRENCY_CODE,H.QUANTITY,H.AVG_BUY_PRICE,H.EXCHANGE_RATE,H.CREATED_AT
                FROM STOCK_ACCOUNT_HOLDINGS H
                JOIN STOCK_ACCOUNTS A ON A.ACCOUNT_ID=H.ACCOUNT_ID
                LEFT JOIN STOCK_MASTER S ON S.SHORT_CODE=H.SHORT_CODE
                WHERE A.USER_ID=? AND A.ACCOUNT_DIV=? AND A.IS_ACTIVE=TRUE
                  AND (H.USER_ID=A.USER_ID OR H.USER_ID IS NULL)
                QUALIFY ROW_NUMBER() OVER (PARTITION BY H.HOLDING_ID
                    ORDER BY A.UPDATED_AT DESC NULLS LAST,A.CREATED_AT DESC NULLS LAST,
                             A.BROKER_NAME,A.ACCOUNT_NAME,S.STOCK_NAME,S.MARKET_NAME)=1
                ORDER BY H.CREATED_AT DESC NULLS LAST,H.HOLDING_ID DESC
                """, (rs, n) -> {
            Timestamp at = rs.getTimestamp("CREATED_AT");
            return new Lot(rs.getLong("HOLDING_ID"), rs.getLong("ACCOUNT_ID"), rs.getString("BROKER_NAME"),
                    rs.getString("ACCOUNT_DIV"), rs.getString("STOCK_NAME"), rs.getString("SHORT_CODE"),
                    rs.getString("MARKET_SCOPE"), rs.getString("CURRENCY_CODE"), rs.getBigDecimal("QUANTITY"),
                    rs.getBigDecimal("AVG_BUY_PRICE"), rs.getBigDecimal("EXCHANGE_RATE"), at == null ? null : at.toInstant());
        }, owner(), div);
    }

    public Saved byRequest(String requestId) {
        var records = jdbc.query("SELECT REQUEST_FINGERPRINT,SALE_JSON FROM " + LEDGER
                + " WHERE USER_ID=? AND REQUEST_ID=?", (rs, n) -> new Saved(rs.getString(1), decode(rs.getString(2))), owner(), requestId);
        if (records.size() > 1) throw new IllegalStateException("중복된 매도 요청 기록을 확인해 주세요.");
        return records.isEmpty() ? null : records.get(0);
    }
    public List<StockSale> history(String div) {
        return jdbc.query("SELECT SALE_JSON FROM " + LEDGER
                + " WHERE USER_ID=? AND ACCOUNT_DIV=? ORDER BY RECORDED_AT DESC,SALE_ID DESC",
                (rs, n) -> decode(rs.getString(1)), owner(), div);
    }
    public void save(String fingerprint, StockSale sale) {
        String body;
        try { body = json.writeValueAsString(sale); }
        catch (JsonProcessingException e) { throw new IllegalStateException("매도 기록을 생성하지 못했습니다.", e); }
        if (jdbc.update("INSERT INTO " + LEDGER
                + " (SALE_ID,USER_ID,ACCOUNT_DIV,REQUEST_ID,REQUEST_FINGERPRINT,RECORDED_AT,SALE_JSON) VALUES (?,?,?,?,?,?,?)",
                sale.saleId(), owner(), sale.accountDiv(), sale.requestId(), fingerprint,
                Timestamp.valueOf(LocalDateTime.parse(sale.recordedAt())), body) != 1)
            throw new IllegalStateException("매도 기록이 저장되지 않았습니다. 거래를 취소했습니다.");
    }
    private StockSale decode(String body) {
        try { return json.readValue(body, StockSale.class); }
        catch (JsonProcessingException e) { throw new IllegalStateException("저장된 매도 기록을 읽지 못했습니다.", e); }
    }

    public void consume(Lot lot, BigDecimal remaining) {
        if (remaining == null || remaining.signum() < 0 || remaining.compareTo(lot.quantity()) >= 0)
            throw new IllegalArgumentException("차감할 보유 수량을 확인해 주세요.");
        String scope = " WHERE HOLDING_ID=? AND ACCOUNT_ID=? AND QUANTITY=? AND (USER_ID=? OR USER_ID IS NULL)"
                + " AND EXISTS (SELECT 1 FROM STOCK_ACCOUNTS A"
                + " WHERE A.ACCOUNT_ID=? AND A.USER_ID=? AND A.ACCOUNT_DIV=? AND A.IS_ACTIVE=TRUE)";
        int changed;
        if (remaining.signum() == 0) {
            changed = jdbc.update("DELETE FROM STOCK_ACCOUNT_HOLDINGS" + scope,
                    lot.holdingId(), lot.accountId(), lot.quantity(), owner(), lot.accountId(), owner(), lot.accountDiv());
        } else {
            changed = jdbc.update("UPDATE STOCK_ACCOUNT_HOLDINGS SET QUANTITY=?,UPDATED_AT=CURRENT_TIMESTAMP()" + scope,
                    remaining, lot.holdingId(), lot.accountId(), lot.quantity(), owner(), lot.accountId(), owner(), lot.accountDiv());
        }
        if (changed != 1) throw new IllegalStateException("보유 내역이 변경되었습니다. 새로고침 후 다시 매도해 주세요.");
        if (remaining.signum() > 0) {
            var quantities = jdbc.query("SELECT H.QUANTITY FROM STOCK_ACCOUNT_HOLDINGS H"
                    + " WHERE H.HOLDING_ID=? AND H.ACCOUNT_ID=? AND (H.USER_ID=? OR H.USER_ID IS NULL)"
                    + " AND EXISTS (SELECT 1 FROM STOCK_ACCOUNTS A"
                    + " WHERE A.ACCOUNT_ID=H.ACCOUNT_ID AND A.USER_ID=? AND A.ACCOUNT_DIV=? AND A.IS_ACTIVE=TRUE)",
                    (rs, n) -> rs.getBigDecimal(1), lot.holdingId(), lot.accountId(), owner(), owner(), lot.accountDiv());
            if (quantities.size() != 1 || quantities.get(0) == null || quantities.get(0).compareTo(remaining) != 0)
                throw new IllegalStateException("보유 수량을 정확히 저장하지 못해 매도를 취소했습니다. 수량 컬럼의 소수 정밀도를 확인해 주세요.");
        }
    }
}

package com.example.service;

import com.example.repository.StockSaleRepository;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.lang.reflect.Proxy;
import java.math.BigDecimal;
import java.sql.ResultSet;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;

/** Database-free regressions for stale edits, deleted-ID reuse, and conditional lot mutations. */
public class StockSaleMutationChecks {
    private static BigDecimal d(String value) { return new BigDecimal(value); }
    private static void check(boolean condition, String message) { if (!condition) throw new AssertionError(message); }
    private static void rejected(Runnable action, String text) {
        try { action.run(); throw new AssertionError("Expected rejection: " + text); }
        catch (IllegalStateException e) { check(e.getMessage().contains(text), e.getMessage()); }
    }
    private static class Jdbc extends JdbcTemplate {
        long highWater, liveMax;
        int affected = 1, mutations;
        boolean managed, missing, duplicate;
        BigDecimal quantity = d("3"), readback;
        String lastMutation = "";
        Object[] lastArgs = new Object[0];
        final List<String> reads = new ArrayList<>();

        @Override public int update(String sql) {
            mutations++;lastMutation = sql;
            check(sql.contains("GREATEST") && sql.contains("MAX(HOLDING_ID)"), "allocation retains both live IDs and the high-water mark");
            if (affected == 1) {
                highWater = Math.max(highWater, liveMax);
                if (!sql.contains("VERSION=VERSION+1")) highWater++;
            }
            return affected;
        }
        @Override public int update(String sql, Object... args) {
            mutations++;lastMutation = sql;lastArgs = args;
            check(sql.contains("ACCOUNT_ID=?") && sql.contains("QUANTITY=?"), "lot writes compare account and prior quantity");
            check(sql.contains("(USER_ID=? OR USER_ID IS NULL)") && sql.contains("A.USER_ID=?")
                    && sql.contains("A.ACCOUNT_DIV=?") && sql.contains("A.IS_ACTIVE=TRUE"), "lot writes retain owner, division, and active account scope");
            check(sql.startsWith("DELETE") || !sql.substring(0,sql.indexOf(" WHERE ")).contains("CREATED_AT"), "a partial sale never changes registration order");
            if (affected == 1 && sql.startsWith("UPDATE")) quantity = readback == null ? (BigDecimal)args[0] : readback;
            return affected;
        }
        @Override public <T> T queryForObject(String sql, Class<T> type) {
            check(sql.contains("SELECT MAX_HOLDING_ID"), "allocated ID comes from the durable watermark");
            return type.cast(highWater);
        }
        @Override public <T> List<T> query(String sql, RowMapper<T> mapper, Object... args) {
            reads.add(sql);
            Object value;
            if (sql.contains("LATERAL FLATTEN")) {
                check(args.length == 2 && "owner".equals(args[0]), "sale-history guard is restricted to the owner");
                if (!managed) return List.of();
                value = "recorded-sale";
            } else {
                check(sql.contains("SELECT H.QUANTITY") && sql.contains("A.USER_ID=?")
                        && sql.contains("H.USER_ID=?") && sql.contains("A.IS_ACTIVE=TRUE"), "current quantity is read only within the owner's active account");
                check(java.util.Arrays.stream(args).filter("owner"::equals).count() == 2, "both holding and account ownership are bound");
                if (missing) return List.of();
                value = quantity;
            }
            ResultSet row = (ResultSet)Proxy.newProxyInstance(getClass().getClassLoader(), new Class<?>[]{ResultSet.class},
                    (proxy, method, parameters) -> switch (method.getName()) {
                        case "getBigDecimal", "getString" -> value;
                        default -> null;
                    });
            try {
                T result = mapper.mapRow(row,0);
                if (duplicate) return java.util.Arrays.asList(result,result);
                return java.util.Collections.singletonList(result);
            } catch (Exception e) { throw new AssertionError(e); }
        }
    }
    private static StockSaleRepository repository(Jdbc jdbc) {
        return new StockSaleRepository(jdbc) { @Override public String owner() { return "owner"; } };
    }
    public static void main(String[] args) {
        Jdbc ids = new Jdbc();StockSaleRepository idRepo = repository(ids);
        rejected(idRepo::lockMutations,"트랜잭션");rejected(idRepo::nextHoldingId,"트랜잭션");
        check(ids.mutations == 0,"no unlocked allocation or mutation is issued");
        TransactionSynchronizationManager.setActualTransactionActive(true);
        try {
            ids.liveMax = 103;idRepo.lockMutations();
            check(ids.highWater == 103,"the maximum existing ID is remembered before a sale deletes it");
            ids.liveMax = 101;
            check(idRepo.nextHoldingId() == 104,"a deleted highest ID is never assigned to an unrelated new lot");
            ids.liveMax = 0;
            check(idRepo.nextHoldingId() == 105,"clearing current holdings does not reset identity history");
            ids.liveMax = 1000;
            check(idRepo.nextHoldingId() == 1001,"externally imported larger IDs advance the watermark");
            ids.affected = 0;rejected(idRepo::lockMutations,"초기화");rejected(idRepo::nextHoldingId,"생성 상태");
            ids.affected = 2;rejected(idRepo::lockMutations,"초기화");rejected(idRepo::nextHoldingId,"생성 상태");
            ids.affected = 1;ids.highWater = 9007199254740991L;
            rejected(idRepo::nextHoldingId,"저장 범위");
        } finally { TransactionSynchronizationManager.setActualTransactionActive(false); }

        Jdbc current = new Jdbc();StockSaleRepository guard = repository(current);
        guard.assertHoldingCurrent(null,null);check(current.reads.isEmpty(),"new unmatched rows do not query an invented ID");
        guard.assertHoldingCurrent(10L,null);
        current.managed = true;
        rejected(() -> guard.assertHoldingCurrent(10L,null),"최신 수량");
        rejected(() -> guard.assertHoldingCurrent(10L,d("5")),"보유 수량이 변경");
        guard.assertHoldingCurrent(10L,d("3.00000000"));
        check(current.mutations == 0,"stale checks never restore the pre-sale quantity");
        current.missing = true;rejected(() -> guard.assertHoldingCurrent(10L,d("3")),"삭제되거나 변경");
        current.missing = false;current.duplicate = true;rejected(() -> guard.assertHoldingCurrent(10L,d("3")),"삭제되거나 변경");

        var lot = new StockSaleRepository.Lot(10,20,"토스","REAL","아이온큐","IONQ","OVERSEAS","USD",
                d("3"),d("20"),d("1300"),Instant.parse("2026-11-01T03:00:00Z"));
        Jdbc writes = new Jdbc();StockSaleRepository writer = repository(writes);
        writer.consume(lot,d("1.5"));
        check(writes.quantity.compareTo(d("1.5")) == 0 && writes.lastMutation.startsWith("UPDATE"),"partial sale updates exact remainder");
        check(writes.lastArgs[3].equals(d("3")),"partial sale compares the original quantity");
        writes.readback = d("1.2346");rejected(() -> writer.consume(lot,d("1.23456789")),"정확히 저장");
        writes.affected = 0;rejected(() -> writer.consume(lot,d("1")),"보유 내역이 변경");
        writes.affected = 2;rejected(() -> writer.consume(lot,BigDecimal.ZERO),"보유 내역이 변경");
        writes.affected = 1;int priorReads = writes.reads.size();writer.consume(lot,BigDecimal.ZERO);
        check(writes.lastMutation.startsWith("DELETE") && writes.reads.size() == priorReads,"full sale deletes the row instead of retaining zero shares");
        check(writes.lastArgs[2].equals(d("3")),"full sale also compares original quantity");
        System.out.println("StockSaleMutationChecks passed: ID watermark, stale edits, owner scoping, exact partial updates and full deletions");
    }
}

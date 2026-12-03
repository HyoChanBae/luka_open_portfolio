package com.example.service;

import com.example.auth.LoginSession;
import com.example.config.StockAccountSchemaInitializer;
import com.example.model.StockAccountHolding;
import com.example.repository.StockAccountRepository;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import java.lang.reflect.Proxy;
import java.math.BigDecimal;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Timestamp;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Snapshot principal persistence checks using only in-memory JDBC fixtures. */
public class StockSnapshotPrincipalChecks {
    private static final String OWNER = "snapshot-test-user";

    static class SnapshotJdbc extends JdbcTemplate {
        final List<Map<String, Object>> accounts = new ArrayList<>(), snapshots = new ArrayList<>(), principals = new ArrayList<>();
        final List<Long> lines = new ArrayList<>();
        final List<String> deleteSequence = new ArrayList<>();
        boolean principalTable, failDdl, failPrincipalInsert;
        int ddlCount, inserts, principalReads;

        SnapshotJdbc() {
            accounts.add(account(OWNER, "REAL", "100", true));
            accounts.add(account(OWNER, "REAL", "200", true));
            accounts.add(account(OWNER, "REAL", "50", true));
            accounts.add(account(OWNER, "REAL", null, false));
            accounts.add(account(OWNER, "SCENARIO", "500", true));
            accounts.add(account("other-user", "REAL", "900", true));
            snapshots.add(header(5, OWNER, "REAL"));
            snapshots.add(header(6, "other-user", "REAL"));
            snapshots.add(header(7, OWNER, "SCENARIO"));
            principals.add(principal(5, "other-user", "REAL", "777"));
            principals.add(principal(6, "other-user", "REAL", "999"));
            principals.add(principal(6, OWNER, "REAL", "123"));
        }

        @Override public <T> T queryForObject(String sql, Class<T> type, Object... args) {
            if (sql.contains("TABLE_NAME='PORTFOLIO_SNAPSHOT_PRINCIPAL'")) return type.cast(principalTable ? 1 : 0);
            if (sql.contains("TABLE_NAME='PORTFOLIO_SNAPSHOT'")) return type.cast(1);
            if (sql.contains("MAX(SNAPSHOT_ID)")) return type.cast(snapshots.stream().mapToLong(s -> ((Number)s.get("SNAPSHOT_ID")).longValue()).max().orElse(0) + 1);
            if (sql.contains("FROM STOCK_ACCOUNTS")) {
                require(sql.replaceAll("\\s+", " ").contains("IS_ACTIVE = TRUE AND USER_ID = ? AND ACCOUNT_DIV = ?"), "principal capture scopes active owner/division");
                require(sql.contains("COUNT(*) > 0 AND COUNT(PRINCIPAL_KRW) = COUNT(*)"), "principal requires at least one account and all amounts known");
                principalReads++;int count = 0;BigDecimal total = BigDecimal.ZERO;
                for (Map<String, Object> a : accounts) {
                    if (!Boolean.TRUE.equals(a.get("IS_ACTIVE")) || !Objects.equals(a.get("USER_ID"), args[0]) || !Objects.equals(a.get("ACCOUNT_DIV"), args[1])) continue;
                    count++;BigDecimal amount = (BigDecimal)a.get("PRINCIPAL_KRW");
                    if (amount == null) return null;
                    total = total.add(amount);
                }
                return count == 0 ? null : type.cast(total);
            }
            throw new AssertionError("Unhandled fixture scalar query: " + sql);
        }
        @Override public <T> T queryForObject(String sql, Class<T> type) { return queryForObject(sql, type, new Object[0]); }
        @Override public void execute(String sql) {
            require(sql.contains("CREATE TABLE IF NOT EXISTS PORTFOLIO_SNAPSHOT_PRINCIPAL")
                    && sql.contains("PRINCIPAL_KRW NUMBER(38, 2),") && !sql.contains("ALTER TABLE") && !sql.contains("GRANT"), "startup creates its own history table without altering source snapshots or permissions");
            ddlCount++;if (failDdl) throw new IllegalStateException("fixture: no table creation permission");principalTable = true;
        }
        @Override public <T> List<T> query(String sql, RowMapper<T> mapper, Object... args) {
            List<Map<String, Object>> rows = new ArrayList<>();
            if (sql.contains("SELECT COLUMN_NAME")) {
                require(args[0].equals("PORTFOLIO_SNAPSHOT"), "only snapshot header metadata needed");
                List<String> names = new ArrayList<>(List.of("SNAPSHOT_ID", "ACCOUNT_DIV", "USER_ID", "USER_KEY", "SNAPSHOT_AT", "NOTE", "HOLDING_COUNT", "TOTAL_VALUE_KRW", "TOTAL_COST_KRW", "PROFIT_KRW", "PROFIT_RATE", "DOMESTIC_VALUE_KRW", "OVERSEAS_VALUE_KRW"));
                for (String name : names) rows.add(row("COLUMN_NAME", name, "IS_NULLABLE", "YES", "COLUMN_DEFAULT", null, "DATA_TYPE", "VARCHAR"));
            } else if (sql.contains("FROM PORTFOLIO_SNAPSHOT_LINE") && !sql.contains("FROM PORTFOLIO_SNAPSHOT H")) {
                return List.of();
            } else if (sql.contains("FROM PORTFOLIO_SNAPSHOT")) {
                if (!principalTable) require(sql.contains("CAST(NULL AS NUMBER(38, 2)) AS PRINCIPAL_KRW") && !sql.contains("LEFT JOIN"), "unavailable sidecar reads do not reference a missing table");
                else require(sql.contains("ON P.SNAPSHOT_ID = H.SNAPSHOT_ID AND P.USER_ID = H.USER_ID") && sql.contains("H.USER_ID = ?"), "principal join and header filters are scoped to the same owner with unambiguous aliases");
                for (Map<String, Object> saved : snapshots) {
                    boolean matches = sql.contains("WHERE H.SNAPSHOT_ID = ?")
                            ? Objects.equals(saved.get("SNAPSHOT_ID"), args[0]) && Objects.equals(saved.get("USER_ID"), args[1])
                            : Objects.equals(saved.get("USER_ID"), args[0]) && (args.length < 2 || Objects.equals(saved.get("ACCOUNT_DIV"), args[1]));
                    if (matches) {
                        Map<String, Object> result = new LinkedHashMap<>(saved);
                        require(sql.contains("CONVERT_TIMEZONE('America/Los_Angeles', 'Asia/Seoul', H.SNAPSHOT_AT)")
                                && sql.contains("AS SNAPSHOT_AT_KST"), "snapshot display converts the legacy storage timezone explicitly in SQL");
                        Timestamp at = (Timestamp)saved.get("SNAPSHOT_AT");
                        result.put("SNAPSHOT_AT_KST", at == null ? null : at.toLocalDateTime()
                                .atZone(java.time.ZoneId.of("America/Los_Angeles"))
                                .withZoneSameInstant(java.time.ZoneId.of("Asia/Seoul"))
                                .format(java.time.format.DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm")));
                        Object amount = principalTable ? principals.stream().filter(p -> Objects.equals(p.get("SNAPSHOT_ID"), saved.get("SNAPSHOT_ID")) && Objects.equals(p.get("USER_ID"), saved.get("USER_ID"))).findFirst().map(p -> p.get("PRINCIPAL_KRW")).orElse(null) : null;
                        result.put("PRINCIPAL_KRW", amount);rows.add(result);
                    }
                }
            } else throw new AssertionError("Unhandled fixture query: " + sql);
            return mapped(rows, mapper);
        }
        @Override public int update(String sql, Object... args) {
            if (sql.startsWith("INSERT INTO PORTFOLIO_SNAPSHOT_PRINCIPAL")) {
                require(principalTable && args.length == 4, "sidecar stores snapshot ID, owner, division and captured amount");
                if (failPrincipalInsert) throw new IllegalStateException("fixture: sidecar insert failed");
                principals.add(row("SNAPSHOT_ID", args[0], "USER_ID", args[1], "ACCOUNT_DIV", args[2], "PRINCIPAL_KRW", args[3]));return 1;
            }
            if (sql.contains("DELETE FROM PORTFOLIO_SNAPSHOT_LINE")) {
                require(sql.contains("WHERE SNAPSHOT_ID = ? AND USER_ID = ?"), "line cleanup verifies parent ownership");
                deleteSequence.add("lines");
                if (snapshots.stream().anyMatch(s -> Objects.equals(s.get("SNAPSHOT_ID"), args[0]) && Objects.equals(s.get("USER_ID"), args[1]))) lines.removeIf(id -> id.equals(args[0]));
                return 1;
            }
            if (sql.contains("DELETE FROM PORTFOLIO_SNAPSHOT_PRINCIPAL")) {
                require(sql.contains("WHERE SNAPSHOT_ID = ? AND USER_ID = ?"), "sidecar cleanup verifies owner");
                deleteSequence.add("principal");principals.removeIf(p -> Objects.equals(p.get("SNAPSHOT_ID"), args[0]) && Objects.equals(p.get("USER_ID"), args[1]));return 1;
            }
            if (sql.startsWith("DELETE FROM PORTFOLIO_SNAPSHOT WHERE")) {
                require(sql.contains("WHERE SNAPSHOT_ID = ? AND USER_ID = ?"), "header cleanup verifies owner");
                deleteSequence.add("header");snapshots.removeIf(s -> Objects.equals(s.get("SNAPSHOT_ID"), args[0]) && Objects.equals(s.get("USER_ID"), args[1]));return 1;
            }
            require(sql.startsWith("INSERT INTO PORTFOLIO_SNAPSHOT "), "saved snapshot history is immutable; no backfill/update occurs");
            require(!sql.contains("PRINCIPAL_KRW"), "existing snapshot header schema is left unchanged");
            require(sql.contains("CONVERT_TIMEZONE('America/Los_Angeles', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ"), "new snapshots use the explicit legacy storage timezone regardless of session timezone");
            sql = sql.replace("CONVERT_TIMEZONE('America/Los_Angeles', CURRENT_TIMESTAMP())::TIMESTAMP_NTZ", "CURRENT_TIMESTAMP()");
            Matcher columns = Pattern.compile("\"([^\"]+)\"").matcher(sql);
            String[] markers = sql.substring(sql.indexOf("VALUES (") + 8, sql.length() - 1).split(", ");
            Map<String, Object> saved = new LinkedHashMap<>();int argIndex = 0, columnIndex = 0;
            while (columns.find()) {
                saved.put(columns.group(1), markers[columnIndex++].equals("?") ? args[argIndex++] : Timestamp.valueOf("2026-11-03 10:20:30"));
            }
            snapshots.add(saved);inserts++;return 1;
        }
    }

    static class SnapshotRepository extends StockAccountRepository {
        int savedLines;
        boolean failLine;
        final SnapshotJdbc jdbc;
        boolean repeatHolding, mixedQuotes, foreignKrw;
        final List<StockAccountHolding> savedHoldings = new ArrayList<>();
        final List<BigDecimal> savedProfits = new ArrayList<>();
        SnapshotRepository(SnapshotJdbc jdbc) { super(jdbc);this.jdbc = jdbc; }
        @Override public void ensureOptionalStockCodeSchema() {}
        @Override public void ensureAccountDivSchema() {}
        @Override public void ensureAccountPrincipalSchema() {}
        @Override public List<StockAccountHolding> findAll(String div) {
            var holding = new StockAccountHolding(1, 11, "토스증권", "legacy", "GENERAL", div,
                    "DOMESTIC", "LONG", "005930", "삼성전자", "KOSPI", "KRW",
                    new BigDecimal("10"), new BigDecimal("2"), new BigDecimal("3"), BigDecimal.ONE, null, "2026-11-01");
            if(foreignKrw) return List.of(holding, new StockAccountHolding(2, 11, "토스증권", "legacy", "GENERAL", div, "OVERSEAS", "LONG", "IONQ", "아이온큐", "", "KRW", new BigDecimal("3"), new BigDecimal("13000"), new BigDecimal("999"), BigDecimal.ONE, null, "2026-11-01"));
            if(mixedQuotes) return List.of(holding, new StockAccountHolding(2, 11, "토스증권", "legacy", "GENERAL", div, "OVERSEAS", "LONG", "", "스페이스X", "", "USD", new BigDecimal("3"), new BigDecimal("134.17"), new BigDecimal("999"), new BigDecimal("1300"), null, "2026-11-01"));
            return repeatHolding ? List.of(holding, holding) : List.of(holding);
        }
        @Override public void insertSnapshotLine(long id, StockAccountHolding holding, BigDecimal market, BigDecimal marketKrw, BigDecimal cost, BigDecimal profit) {
            if(holding.currentPrice()==null){
                var header = jdbc.snapshots.stream().filter(h -> Objects.equals(h.get("SNAPSHOT_ID"), id)).findFirst().orElseThrow();
                header.put("UNPRICED_COUNT", ((Number)header.getOrDefault("UNPRICED_COUNT",0)).intValue()+1);
                if(marketKrw==null){
                    header.put("UNVALUED_COUNT", ((Number)header.getOrDefault("UNVALUED_COUNT",0)).intValue()+1);
                    String key = holding.marketScope().equals("OVERSEAS")?"OVERSEAS_UNPRICED_COUNT":"DOMESTIC_UNPRICED_COUNT";
                    header.put(key, ((Number)header.getOrDefault(key,0)).intValue()+1);
                }else header.put("COST_FALLBACK_COUNT", ((Number)header.getOrDefault("COST_FALLBACK_COUNT",0)).intValue()+1);
            }
            savedHoldings.add(holding);savedProfits.add(profit);savedLines++;jdbc.lines.add(id);if (failLine) throw new IllegalStateException("fixture: snapshot line insert failed");
        }
    }

    public static void main(String[] args) {
        bindSession();
        try {
            var defaultZone = java.util.TimeZone.getDefault();
            try {
                for (String zone : List.of("UTC", "Asia/Seoul", "America/Los_Angeles")) {
                    java.util.TimeZone.setDefault(java.util.TimeZone.getTimeZone(zone));
                    SnapshotJdbc timeJdbc = new SnapshotJdbc();
                    timeJdbc.snapshots.get(0).put("SNAPSHOT_AT", Timestamp.valueOf("2026-11-03 19:18:51"));
                    StockAccountService timeService = new StockAccountService(new SnapshotRepository(timeJdbc));
                    require("2026-11-04 12:18".equals(timeService.findSnapshot(5).get("snapshotAt")), "snapshot detail uses Korea time under JVM zone " + zone);
                    require("2026-11-04 12:18".equals(timeService.findSnapshots("REAL").get(0).get("snapshotAt")), "snapshot list uses the same Korea time");
                }
            } finally { java.util.TimeZone.setDefault(defaultZone); }
            SnapshotJdbc jdbc = new SnapshotJdbc();SnapshotRepository repository = new SnapshotRepository(jdbc);StockAccountService service = new StockAccountService(repository);
            require(service.findSnapshots("REAL").size() == 1 && service.findSnapshot(5).get("principalKrw") == null, "legacy schema snapshots are readable with unknown principal");
            require(!repository.snapshotPrincipalReady(), "unmigrated schema is not ready to write");
            int beforeUnreadySave = jdbc.inserts;reject(() -> service.createSnapshot("", "REAL"), "unready snapshot save fails explicitly");
            require(jdbc.inserts == beforeUnreadySave, "unready snapshot save performs no insert");
            StockAccountSchemaInitializer initializer = new StockAccountSchemaInitializer(repository);
            initializer.afterPropertiesSet();initializer.afterPropertiesSet();
            require(jdbc.ddlCount == 1 && repository.snapshotPrincipalReady(), "application startup migration is idempotent and refreshes readiness");
            require(service.findSnapshot(5).get("principalKrw") == null && service.findSnapshots("REAL").get(0).get("principalKrw") == null, "migration leaves historical principal unknown, never current principal or historical cost");

            Map<String, Object> saved = service.createSnapshot("원금 기록", "REAL");long id = ((Number)saved.get("snapshotId")).longValue();
            require(amount(saved.get("principalKrw"), "350") && repository.savedLines == 1, "creation response captures all active owner/division principals");
            Map<String, Object> detail = service.findSnapshot(id);
            require(amount(detail.get("principalKrw"), "350") && amount(detail.get("totalCostKrw"), "20"), "persisted snapshot principal is independent of holding acquisition cost");
            jdbc.accounts.get(0).put("PRINCIPAL_KRW", new BigDecimal("999"));
            int beforeReads = jdbc.principalReads;
            require(amount(service.findSnapshot(id).get("principalKrw"), "350") && service.findSnapshots("REAL").stream().anyMatch(s -> s.get("snapshotId").equals(id) && amount(s.get("principalKrw"), "350")), "later principal changes cannot rewrite snapshot detail or list history");
            require(jdbc.principalReads == beforeReads && service.findSnapshot(5).get("principalKrw") == null, "snapshot reads never replace stored values with live principal");

            jdbc.accounts.get(1).put("PRINCIPAL_KRW", null);
            Map<String, Object> unknown = service.createSnapshot("", "REAL");
            require(unknown.containsKey("principalKrw") && unknown.get("principalKrw") == null && service.findSnapshot(((Number)unknown.get("snapshotId")).longValue()).get("principalKrw") == null, "any missing active principal is persisted and returned as null");
            for (int i = 0; i < 3; i++) jdbc.accounts.get(i).put("PRINCIPAL_KRW", BigDecimal.ZERO);
            require(amount(service.createSnapshot("", "REAL").get("principalKrw"), "0"), "fully registered zero is a valid snapshot principal");
            for (int i = 0; i < 3; i++) jdbc.accounts.get(i).put("IS_ACTIVE", false);
            require(service.createSnapshot("", "REAL").get("principalKrw") == null, "no active accounts means unknown principal rather than zero");
            require(amount(service.createSnapshot("", "SCENARIO").get("principalKrw"), "500"), "scenario principal is captured independently of real/other-user accounts");
            require(service.findSnapshot(6) == null, "snapshot history retains owner isolation");

            int beforeFailureHeaders = jdbc.snapshots.size(), beforeFailurePrincipals = jdbc.principals.size(), beforeFailureLines = jdbc.lines.size();
            jdbc.failPrincipalInsert = true;reject(() -> service.createSnapshot("", "REAL"), "sidecar save failure is reported");jdbc.failPrincipalInsert = false;
            require(jdbc.snapshots.size() == beforeFailureHeaders && jdbc.principals.size() == beforeFailurePrincipals && jdbc.lines.size() == beforeFailureLines, "sidecar failure removes the newly inserted header without affecting history");
            require(jdbc.deleteSequence.subList(jdbc.deleteSequence.size() - 3, jdbc.deleteSequence.size()).equals(List.of("lines", "principal", "header")), "failure cleanup removes sidecar before its header");
            List<StockAccountService.SnapshotProgress> failedProgress = new ArrayList<>();
            repository.failLine = true;reject(() -> service.createSnapshot("", "REAL", failedProgress::add), "line save failure is reported");repository.failLine = false;
            require(jdbc.snapshots.size() == beforeFailureHeaders && jdbc.principals.size() == beforeFailurePrincipals && jdbc.lines.size() == beforeFailureLines, "line failure removes header, stored principal and partially written lines");
            requireProgress(failedProgress, 3, 1);
            jdbc.principals.add(principal(id, "other-user", "REAL", "456"));repository.deleteSnapshot(id);
            require(service.findSnapshot(id) == null && jdbc.principals.stream().anyMatch(p -> Objects.equals(p.get("SNAPSHOT_ID"), id) && Objects.equals(p.get("USER_ID"), "other-user")), "deletion removes only the current owner's snapshot principal");
            require(jdbc.snapshots.stream().anyMatch(s -> Objects.equals(s.get("SNAPSHOT_ID"), 6L)), "cleanup preserves another owner's snapshot header");

            SnapshotJdbc deletion = new SnapshotJdbc(); deletion.principalTable = true;
            SnapshotJdbc repeated = new SnapshotJdbc(); repeated.principalTable = true;
            SnapshotRepository repeatedRepository = new SnapshotRepository(repeated); repeatedRepository.repeatHolding = true;
            List<StockAccountService.SnapshotProgress> singleProgress = new ArrayList<>();
            var single = new StockAccountService(repeatedRepository).createSnapshot("duplicate join regression", "REAL", singleProgress::add);
            requireProgress(singleProgress, 3, 2);
            require(((Number)single.get("holdingCount")).intValue() == 1 && repeatedRepository.savedLines == 1,
                    "repeated source holding IDs produce one snapshot line and one holding count");
            var savedOnce = repeated.snapshots.stream().filter(s -> Objects.equals(s.get("SNAPSHOT_ID"), single.get("snapshotId"))).findFirst().orElseThrow();
            require(amount(savedOnce.get("TOTAL_VALUE_KRW"), "30") && amount(savedOnce.get("TOTAL_COST_KRW"), "20"),
                    "snapshot totals are not doubled by duplicate source rows");
            SnapshotRepository emptyRepository = new SnapshotRepository(repeated) {
                @Override public List<StockAccountHolding> findAll(String div) { return List.of(); }
            };
            List<StockAccountService.SnapshotProgress> emptyProgress = new ArrayList<>();
            var emptySnapshot = new StockAccountService(emptyRepository).createSnapshot("empty holdings", "REAL", emptyProgress::add);
            requireProgress(emptyProgress, 2, 1);
            require(((Number)emptySnapshot.get("holdingCount")).intValue() == 0 && emptyRepository.savedLines == 0, "empty portfolios progress without fabricated line or quote completions");
            for (int mode=0; mode<3; mode++) {
                final int failure = mode;
                SnapshotJdbc unavailable = new SnapshotJdbc();unavailable.principalTable = true;
                SnapshotRepository lots = new SnapshotRepository(unavailable);lots.mixedQuotes = true;
                StockAccountService tolerant = new StockAccountService(lots);
                try {
                    var field = StockAccountService.class.getDeclaredField("currentPrices");field.setAccessible(true);
                    field.set(tolerant, new StockCurrentPriceService(null) {
                        @Override public Quote latest(String code, String name, String market) {
                            if(name.equals("스페이스X")) {
                                if(failure==0)throw new IllegalArgumentException("종목을 정확히 식별하지 못했습니다.");
                                if(failure==1)throw new IllegalStateException("시세 제공처 연결 실패");
                                return new Quote("WRONG", BigDecimal.TEN, "KRW", "2026-11-04T00:00:00Z", "fixture");
                            }
                            return new Quote("005930.KS", new BigDecimal("3"), "KRW", "2026-11-04T00:00:00Z", "fixture");
                        }
                    });
                } catch(ReflectiveOperationException ex) { throw new AssertionError(ex); }
                var partial = tolerant.createSnapshot("unavailable quote", "REAL");
                require(lots.savedLines==2 && ((Number)partial.get("unpricedCount")).intValue()==1, "unavailable quote preserves every holding and reports unknown count");
                require(lots.savedHoldings.get(1).currentPrice()==null && amount(lots.savedProfits.get(1), "0"), "failed quote preserves null quote and values at purchase cost with zero profit");
                require(amount(lots.savedHoldings.get(1).avgBuyPrice(), "134.17") && amount(lots.savedHoldings.get(1).quantity(), "3"), "quantity and purchase price survive quote failure");
                var header = tolerant.findSnapshot(((Number)partial.get("snapshotId")).longValue());
                require(amount(header.get("totalValueKrw"), "523293") && amount(header.get("profitKrw"), "10") && amount(header.get("domesticValueKrw"), "30") && amount(header.get("overseasValueKrw"), "523263") && ((Number)header.get("costFallbackCount")).intValue()==1, "fallback includes quantity times purchase price times FX and preserves actual profit of known quotes");
            }
            for (int mode=0; mode<2; mode++) {
                final boolean unavailableFx = mode == 1;
                SnapshotJdbc convertedJdbc = new SnapshotJdbc();convertedJdbc.principalTable = true;
                SnapshotRepository lots = new SnapshotRepository(convertedJdbc);lots.foreignKrw = true;
                StockAccountService converted = new StockAccountService(lots);
                try {
                    var field = StockAccountService.class.getDeclaredField("currentPrices");field.setAccessible(true);
                    field.set(converted, new StockCurrentPriceService(null) {
                        @Override public Quote latest(String code, String name, String market) {
                            return market.equals("OVERSEAS")
                                    ? new Quote("IONQ", BigDecimal.TEN, "USD", "2026-11-04T00:00:00Z", "fixture")
                                    : new Quote("005930.KS", new BigDecimal("3"), "KRW", "2026-11-04T00:00:00Z", "fixture");
                        }
                        @Override public Quote usdKrw() {
                            if (unavailableFx) throw new IllegalStateException("fixture: FX unavailable");
                            return new Quote("USD/KRW", new BigDecimal("1400"), "KRW", "2026-11-04T01:00:00Z", "fixture");
                        }
                    });
                } catch (ReflectiveOperationException ex) { throw new AssertionError(ex); }
                List<StockAccountService.SnapshotProgress> progress = new ArrayList<>();
                var snapshot = converted.createSnapshot("overseas KRW holding", "REAL", progress::add);
                requireProgress(progress, 6, 5);
                require(progress.stream().anyMatch(p -> p.message().equals("현재가 조회 2 / 2개") && p.completed() == 2)
                        && progress.stream().anyMatch(p -> p.message().equals("보유 내역 저장 2 / 2개") && p.completed() == 5), "progress counts actual quote and persisted-line completions, including unavailable quotes");
                var savedForeign = lots.savedHoldings.get(1);
                require("KRW".equals(savedForeign.currencyCode()) && amount(savedForeign.avgBuyPrice(), "13000")
                        && amount(savedForeign.exchangeRate(), "1") && amount(savedForeign.quantity(), "3"), "conversion preserves entered cost, currency, FX and quantity in snapshot");
                require(unavailableFx ? savedForeign.currentPrice() == null : amount(savedForeign.currentPrice(), "14000"), "snapshot stores live USD price converted to KRW, or unknown if FX unavailable");
                require(((Number)snapshot.get("unpricedCount")).intValue() == (unavailableFx ? 1 : 0)
                        && amount(snapshot.get("totalValueKrw"), unavailableFx ? "39030" : "42030")
                        && amount(snapshot.get("profitKrw"), unavailableFx ? "10" : "3010"), "KRW overseas valuation applies live FX once; unavailable FX preserves cost fallback");
            }
            StockAccountService deletionService = new StockAccountService(new SnapshotRepository(deletion));
            require(!deletionService.deleteSnapshot(6), "cannot delete another owner's snapshot");
            require(deletion.deleteSequence.isEmpty(), "unauthorized deletion performs no writes");
            require(deletionService.deleteSnapshot(5), "owner can delete their snapshot");
            require(!deletionService.deleteSnapshot(5), "already deleted snapshot is not deleted twice");
            require(deletion.snapshots.stream().anyMatch(s -> Objects.equals(s.get("SNAPSHOT_ID"), 6L)), "other owner's header remains");
            SnapshotJdbc denied = new SnapshotJdbc();denied.failDdl = true;SnapshotRepository deniedRepository = new SnapshotRepository(denied);StockAccountService deniedService = new StockAccountService(deniedRepository);
            reject(deniedRepository::ensureSnapshotPrincipalSchema, "failed sidecar creation is surfaced");
            require(!deniedRepository.snapshotPrincipalReady() && deniedService.findSnapshot(5).get("principalKrw") == null, "migration failure leaves old snapshots readable");
            reject(() -> deniedService.createSnapshot("", "REAL"), "migration failure does not silently drop newly captured principal");
            require(denied.inserts == 0, "migration failure cannot insert a misleading snapshot");
        } finally { RequestContextHolder.resetRequestAttributes(); }
        System.out.println("Snapshot principal sidecar startup/read fallback, captured totals/null/zero, history immutability, owner/division isolation and failed-save cleanup checks passed.");
    }

    private static void requireProgress(List<StockAccountService.SnapshotProgress> progress, int total, int completed) {
        require(!progress.isEmpty() && progress.get(0).percent() == 0, "snapshot progress begins at zero");
        int previous = -1;
        for (var event : progress) {
            require(event.percent() >= previous && event.percent() < 100, "service progress is monotonic and never claims committed success");
            require(event.total() == 0 || event.total() == total, "progress total counts unique holdings and skips absent quote service");
            previous = event.percent();
        }
        var last = progress.get(progress.size() - 1);
        require(last.completed() == completed && last.total() == total, "progress advances only for completed operations");
    }

    private static void bindSession() {
        HttpSession session = (HttpSession)Proxy.newProxyInstance(HttpSession.class.getClassLoader(), new Class<?>[]{HttpSession.class}, (proxy, method, args) -> {
            if (method.getName().equals("getAttribute")) return LoginSession.USER_ID.equals(args[0]) ? OWNER : LoginSession.USER_KEY.equals(args[0]) ? 1L : null;return null;
        });
        HttpServletRequest request = (HttpServletRequest)Proxy.newProxyInstance(HttpServletRequest.class.getClassLoader(), new Class<?>[]{HttpServletRequest.class}, (proxy, method, args) -> method.getName().equals("getSession") ? session : null);
        RequestContextHolder.setRequestAttributes(new ServletRequestAttributes(request));
    }
    private static Map<String, Object> account(String owner, String div, String principal, boolean active) { return row("USER_ID", owner, "ACCOUNT_DIV", div, "PRINCIPAL_KRW", principal == null ? null : new BigDecimal(principal), "IS_ACTIVE", active); }
    private static Map<String, Object> principal(long id, String owner, String div, String principal) { return row("SNAPSHOT_ID", id, "USER_ID", owner, "ACCOUNT_DIV", div, "PRINCIPAL_KRW", principal == null ? null : new BigDecimal(principal)); }
    private static Map<String, Object> header(long id, String owner, String div) { return row("SNAPSHOT_ID", id, "USER_ID", owner, "ACCOUNT_DIV", div, "SNAPSHOT_AT", Timestamp.valueOf("2026-10-19 08:09:10"), "NOTE", "legacy", "HOLDING_COUNT", 1, "TOTAL_VALUE_KRW", new BigDecimal("1000"), "TOTAL_COST_KRW", new BigDecimal("888")); }
    private static Map<String, Object> row(Object... fields) { Map<String, Object> row = new LinkedHashMap<>();for (int i = 0; i < fields.length; i += 2) row.put(fields[i].toString(), fields[i + 1]);return row; }
    private static <T> List<T> mapped(List<Map<String, Object>> rows, RowMapper<T> mapper) {
        List<T> mapped = new ArrayList<>();
        for (Map<String, Object> row : rows) {
            ResultSet rs = (ResultSet)Proxy.newProxyInstance(ResultSet.class.getClassLoader(), new Class<?>[]{ResultSet.class}, (proxy, method, args) -> {
                Object value = args == null ? null : args[0] instanceof Integer index ? new ArrayList<>(row.values()).get(index - 1) : row.get(args[0]);
                return switch (method.getName()) { case "getLong" -> value == null ? 0L : ((Number)value).longValue();case "getInt" -> value == null ? 0 : ((Number)value).intValue();case "getString" -> value == null ? null : value.toString();case "getBigDecimal", "getTimestamp" -> value;default -> null; };
            });
            try { mapped.add(mapper.mapRow(rs, mapped.size())); } catch (SQLException ex) { throw new AssertionError(ex); }
        }
        return mapped;
    }
    private static boolean amount(Object actual, String expected) { return actual instanceof BigDecimal value && value.compareTo(new BigDecimal(expected)) == 0; }
    private static void reject(Runnable action, String message) { boolean rejected = false;try { action.run(); } catch (IllegalArgumentException | IllegalStateException ex) { rejected = true; }require(rejected, message); }
    private static void require(boolean condition, String message) { if (!condition) throw new AssertionError(message); }
}

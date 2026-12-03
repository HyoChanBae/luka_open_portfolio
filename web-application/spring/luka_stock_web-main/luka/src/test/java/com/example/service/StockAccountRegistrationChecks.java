package com.example.service;

import com.example.api.StockAccountRegistrationRequest;
import com.example.api.StockHoldingRequest;
import com.example.auth.LoginSession;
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
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Standalone regression checks; no live database or saved user accounts are modified. */
public class StockAccountRegistrationChecks {
    private static final String OWNER = "registration-test-user";

    static class FixtureJdbc extends JdbcTemplate {
        final List<Map<String, Object>> accounts = new ArrayList<>(), holdings = new ArrayList<>();
        final List<String> mutations = new ArrayList<>();
        boolean principalColumn;
        int ddlCount, migrationCount, writes;

        FixtureJdbc() {
            accounts.add(account(10, "토스증권", "이전계좌", "REAL", OWNER, null, false));
            accounts.add(account(11, " 토스증권 ", "우리", "REAL", OWNER, "100", true));
            accounts.add(account(12, "토스증권", "토스", "REAL", OWNER, "200", true));
            accounts.add(account(13, "토스", "우리", "REAL", OWNER, "50", true));
            accounts.add(account(14, "토스증권", "가상", "SCENARIO", OWNER, "500", true));
            accounts.add(account(15, "토스증권", "다른사용자", "REAL", "other-user", "900", true));
            accounts.get(0).put("CREATED_AT", Timestamp.valueOf("2026-10-15 07:08:09"));
            accounts.get(1).put("CREATED_AT", Timestamp.valueOf("2026-10-21 10:11:12"));
            accounts.get(2).put("CREATED_AT", Timestamp.valueOf("2026-10-19 08:09:10"));
            accounts.get(4).put("CREATED_AT", Timestamp.valueOf("2026-01-02 03:04:05"));
            accounts.get(5).put("CREATED_AT", Timestamp.valueOf("2025-01-02 03:04:05"));
            accounts.get(0).put("UPDATED_AT", Timestamp.valueOf("2026-11-02 14:15:16"));
            accounts.get(1).put("UPDATED_AT", Timestamp.valueOf("2026-10-30 11:12:13"));
            accounts.get(2).put("UPDATED_AT", Timestamp.valueOf("2026-11-01 12:13:14"));
            accounts.get(4).put("UPDATED_AT", Timestamp.valueOf("2027-01-02 03:04:05"));
            accounts.get(5).put("UPDATED_AT", Timestamp.valueOf("2028-01-02 03:04:05"));
            holdings.add(holding(101, 12, "005930", "삼성전자", "DOMESTIC"));
            holdings.add(holding(102, 11, "IONQ", "아이온큐", "OVERSEAS"));
            holdings.add(holding(103, 14, "005930", "삼성전자", "DOMESTIC"));
            holdings.add(holding(104, 15, "005930", "삼성전자", "DOMESTIC"));
        }

        @Override public <T> T queryForObject(String sql, Class<T> type, Object... args) {
            if (sql.contains("COUNT(*) > 0 AND COUNT(PRINCIPAL_KRW) = COUNT(*)")) {
                List<Map<String, Object>> selected = registeredRows(sql, args);
                BigDecimal total = BigDecimal.ZERO;
                for (Map<String, Object> a : selected) {
                    BigDecimal amount = (BigDecimal)a.get("PRINCIPAL_KRW");
                    if (amount == null) return null;
                    total = total.add(amount);
                }
                return selected.isEmpty() ? null : type.cast(total);
            }
            if (sql.contains("MAX(ACCOUNT_ID)")) return type.cast(maxId(accounts, "ACCOUNT_ID") + 1);
            if (sql.contains("MAX(HOLDING_ID)")) return type.cast(maxId(holdings, "HOLDING_ID") + 1);
            return type.cast(principalColumn ? 1 : 0);
        }
        @Override public <T> T queryForObject(String sql, Class<T> type) { return queryForObject(sql, type, new Object[0]); }
        @Override public void execute(String sql) { principalColumn = true;ddlCount++; }

        @Override public <T> List<T> query(String sql, RowMapper<T> mapper, Object... args) {
            List<Map<String, Object>> rows = new ArrayList<>();
            if (sql.contains("SELECT COLUMN_NAME")) {
                List<String> names = "STOCK_ACCOUNTS".equals(args[0])
                        ? List.of("ACCOUNT_ID", "BROKER_NAME", "ACCOUNT_NAME", "ACCOUNT_TYPE", "ACCOUNT_DIV", "USER_ID", "USER_KEY", "MARKET_SCOPE", "BASE_CURRENCY", "IS_ACTIVE")
                        : List.of("HOLDING_ID", "ACCOUNT_ID", "USER_ID", "USER_KEY", "SHORT_CODE", "STOCK_NAME", "MARKET_SCOPE", "INVESTMENT_TERM", "QUANTITY", "AVG_BUY_PRICE", "CURRENT_PRICE", "CURRENCY_CODE", "EXCHANGE_RATE", "MEMO");
                for (String name : names) rows.add(row("COLUMN_NAME", name, "IS_NULLABLE", "YES", "COLUMN_DEFAULT", null, "DATA_TYPE", "VARCHAR"));
            } else if (sql.contains("SELECT STOCK_NAME")) {
                if ("005930".equals(args[0])) rows.add(row("STOCK_NAME", "삼성전자"));
                if ("IONQ".equals(args[0])) rows.add(row("STOCK_NAME", "아이온큐"));
            } else if (sql.contains("SELECT MIN(ACCOUNT_ID)")) {
                require(sql.contains("GROUP BY TRIM(BROKER_NAME), ACCOUNT_DIV"), "group by broker/division");
                require(sql.contains("COUNT(PRINCIPAL_KRW) = COUNT(*)"), "missing component amounts remain missing");
                require(sql.contains("MAX(COALESCE(UPDATED_AT, CREATED_AT)) AS REGISTERED_AT"), "registration time uses the latest stored change with creation fallback");
                Map<String, List<Map<String, Object>>> groups = new LinkedHashMap<>();
                for (Map<String, Object> a : registeredRows(sql, args))
                    groups.computeIfAbsent(broker(a) + "/" + a.get("ACCOUNT_DIV"), ignored -> new ArrayList<>()).add(a);
                for (List<Map<String, Object>> group : groups.values()) {
                    BigDecimal total = BigDecimal.ZERO;
                    for (Map<String, Object> a : group) {
                        BigDecimal amount = (BigDecimal)a.get("PRINCIPAL_KRW");
                        if (amount == null) { total = null;break; }
                        total = total.add(amount);
                    }
                    rows.add(row("ACCOUNT_ID", group.stream().mapToLong(a -> id(a, "ACCOUNT_ID")).min().orElseThrow(),
                            "BROKER_NAME", broker(group.get(0)), "ACCOUNT_DIV", group.get(0).get("ACCOUNT_DIV"), "PRINCIPAL_KRW", total,
                            "REGISTERED_AT", group.stream().map(a -> (Timestamp)(a.get("UPDATED_AT") == null ? a.get("CREATED_AT") : a.get("UPDATED_AT")))
                                    .filter(Objects::nonNull).max(Timestamp::compareTo).orElse(null)));
                }
            } else if (sql.contains("SELECT TRIM(BROKER_NAME)")) {
                for (Map<String, Object> a : accounts) if (id(a, "ACCOUNT_ID") == (Long)args[0] && active(a)
                        && Objects.equals(a.get("USER_ID"), args[1]) && Objects.equals(a.get("ACCOUNT_DIV"), args[2])) rows.add(row("BROKER_NAME", broker(a)));
            } else if (sql.contains("SELECT H.HOLDING_ID")) {
                for (Map<String, Object> h : holdings) {
                    Map<String, Object> a = byId(accounts, "ACCOUNT_ID", id(h, "ACCOUNT_ID"));
                    if (!active(a)) continue;
                    boolean match = sql.contains("H.HOLDING_ID = ?")
                            ? id(h, "HOLDING_ID") == (Long)args[0] && Objects.equals(a.get("USER_ID"), args[1])
                            : group(a, args[0], args[1], args[2]) && Objects.equals(h.get("INVESTMENT_TERM"), args[3]) && Objects.equals(h.get("MARKET_SCOPE"), args[4])
                                && ((args[5] != null && Objects.equals(h.get("SHORT_CODE"), args[5])) || ((h.get("SHORT_CODE") == null || args[6] == null) && Objects.equals(h.get("STOCK_NAME"), args[7])))
                                && (sql.contains("H.HOLDING_ID = ?") || (amount(h.get("AVG_BUY_PRICE"), args[8].toString()) && Objects.equals(h.get("CURRENCY_CODE"), args[9])));
                    if (match) rows.add(row("HOLDING_ID", h.get("HOLDING_ID"), "ACCOUNT_ID", h.get("ACCOUNT_ID"), "SHORT_CODE", h.get("SHORT_CODE"), "BROKER_NAME", broker(a), "ACCOUNT_DIV", a.get("ACCOUNT_DIV")));
                }
            } else if (sql.contains("SELECT ACCOUNT_ID FROM")) {
                for (Map<String, Object> a : accounts) if (group(a, args[0], args[1], args[2])) rows.add(a);
                Comparator<Map<String, Object>> order = Comparator.comparingLong(a -> id(a, "ACCOUNT_ID"));
                if (sql.contains("IS_ACTIVE DESC")) order = Comparator.<Map<String, Object>, Boolean>comparing(FixtureJdbc::active).reversed().thenComparing(order);
                rows.sort(order);if (sql.contains("LIMIT 1") && rows.size() > 1) rows = new ArrayList<>(rows.subList(0, 1));
            } else if (sql.contains("SELECT HOLDING_ID FROM")) {
                for (Map<String, Object> h : holdings) if (id(h, "ACCOUNT_ID") == (Long)args[0] && Objects.equals(h.get("INVESTMENT_TERM"), args[1]) && Objects.equals(h.get("MARKET_SCOPE"), args[2])
                        && ((args[3] != null && Objects.equals(h.get("SHORT_CODE"), args[3])) || (h.get("SHORT_CODE") == null && args[4] == null && Objects.equals(h.get("STOCK_NAME"), args[5]))) && amount(h.get("AVG_BUY_PRICE"), args[6].toString()) && Objects.equals(h.get("CURRENCY_CODE"), args[7])) rows.add(h);
            } else throw new AssertionError("Unhandled fixture query: " + sql);
            return mapped(rows, mapper);
        }

        @Override public int update(String sql, Object... args) {
            writes++;mutations.add(sql);
            if (sql.contains("ONLY_ACCOUNT")) {
                require(sql.contains("HAVING COUNT(*) = 1") && sql.contains("A.USER_ID = P.USER_ID") && sql.contains("A.ACCOUNT_DIV = P.ACCOUNT_DIV"), "legacy migration is isolated and unambiguous");
                migrationCount++;return 1;
            }
            if (sql.startsWith("INSERT INTO")) {
                Matcher columns = Pattern.compile("\"([^\"]+)\"").matcher(sql);
                Map<String, Object> inserted = new LinkedHashMap<>();int index = 0;
                while (columns.find()) inserted.put(columns.group(1), args[index++]);
                (sql.contains("STOCK_ACCOUNT_HOLDINGS") ? holdings : accounts).add(inserted);return 1;
            }
            if (sql.contains("SET ACCOUNT_ID=?")) {
                require(sql.contains("WHERE USER_ID = ? AND IS_ACTIVE = TRUE"), "holding updates check active source ownership");
                Map<String, Object> h = byId(holdings, "HOLDING_ID", (Long)args[11]);if (h == null) return 0;
                Map<String, Object> a = byId(accounts, "ACCOUNT_ID", id(h, "ACCOUNT_ID"));if (!active(a) || !Objects.equals(a.get("USER_ID"), args[12])) return 0;
                h.put("ACCOUNT_ID", args[0]);h.put("SHORT_CODE", args[1]);h.put("STOCK_NAME", args[2]);h.put("QUANTITY", args[5]);h.put("AVG_BUY_PRICE", args[6]);h.put("CURRENCY_CODE", args[8]);return 1;
            }
            int changed = 0;
            for (Map<String, Object> a : accounts) {
                if (sql.contains("SET PRINCIPAL_KRW = CASE")) {
                    if (!group(a, args[2], args[3], args[4])) continue;
                    a.put("PRINCIPAL_KRW", id(a, "ACCOUNT_ID") == (Long)args[0] ? args[1] : BigDecimal.ZERO);a.put("IS_ACTIVE", true);
                } else if (sql.contains("SET IS_ACTIVE = TRUE")) {
                    if (!group(a, args[0], args[1], args[2])) continue;a.put("IS_ACTIVE", true);
                } else if (sql.contains("SET IS_ACTIVE = FALSE")) {
                    if (!group(a, args[0], args[2], args[1]) || !active(a)) continue;a.put("IS_ACTIVE", false);
                } else if (sql.contains("SET ACCOUNT_TYPE")) {
                    if (id(a, "ACCOUNT_ID") != (Long)args[3] || !Objects.equals(a.get("USER_ID"), args[4]) || !active(a)) continue;a.put("ACCOUNT_TYPE", args[0]);
                } else throw new AssertionError("Unhandled fixture mutation: " + sql);
                if (sql.contains("UPDATED_AT = CURRENT_TIMESTAMP()")) {
                    a.put("UPDATED_AT", new Timestamp(Timestamp.valueOf("2026-11-03 09:00:00").getTime() + writes * 1000L));
                }
                changed++;
            }
            return changed;
        }
        @Override public int update(String sql) { return update(sql, new Object[0]); }
        private List<Map<String, Object>> registeredRows(String sql, Object[] args) {
            require(sql.contains("PARTITION BY USER_ID, ACCOUNT_DIV, TRIM(BROKER_NAME), ACCOUNT_ID")
                    && sql.contains("WHERE ACCOUNT_ROW = 1"), "physical duplicates are scoped to a logical account");
            Map<List<Object>, Map<String, Object>> unique = new LinkedHashMap<>();
            for (Map<String, Object> a : accounts) {
                if (!active(a) || !Objects.equals(a.get("USER_ID"), args[0])
                        || (args.length > 1 && !Objects.equals(a.get("ACCOUNT_DIV"), args[1]))) continue;
                List<Object> key = List.of(a.get("USER_ID"), a.get("ACCOUNT_DIV"), broker(a), a.get("ACCOUNT_ID"));
                Map<String, Object> previous = unique.get(key);
                if (previous == null || Comparator.<Timestamp>nullsFirst(Timestamp::compareTo).compare(changedAt(a), changedAt(previous)) > 0) unique.put(key, a);
            }
            return new ArrayList<>(unique.values());
        }
        static Timestamp changedAt(Map<String, Object> a) { return (Timestamp)(a.get("UPDATED_AT") == null ? a.get("CREATED_AT") : a.get("UPDATED_AT")); }
        static boolean active(Map<String, Object> a) { return a != null && Boolean.TRUE.equals(a.get("IS_ACTIVE")); }
        static String broker(Map<String, Object> a) { return a.get("BROKER_NAME").toString().trim(); }
        static boolean group(Map<String, Object> a, Object broker, Object div, Object owner) { return Objects.equals(broker(a), broker) && Objects.equals(a.get("ACCOUNT_DIV"), div) && Objects.equals(a.get("USER_ID"), owner); }
    }

    public static void main(String[] args) {
        var originalZone = java.util.TimeZone.getDefault();
        checkKoreanRegistrationTime();
        java.util.TimeZone.setDefault(java.util.TimeZone.getTimeZone("Asia/Seoul"));
        FixtureJdbc jdbc = new FixtureJdbc();StockAccountRepository repository = new StockAccountRepository(jdbc);
        repository.ensureAccountPrincipalSchema();repository.ensureAccountPrincipalSchema();
        require(jdbc.ddlCount == 1 && jdbc.migrationCount == 1, "schema restart cannot restore cleared principal");
        bindSession();
        try {
            checkDuplicateAccountAmounts();
            StockAccountService service = new StockAccountService(repository);
            List<Map<String, Object>> listed = service.findAccounts("REAL");
            require(listed.size() == 2, "same broker grouped; similar names kept separate");
            Map<String, Object> broker = listed.stream().filter(a -> a.get("brokerName").equals("토스증권")).findFirst().orElseThrow();
            require(broker.get("accountId").equals(11L) && amount(broker.get("principalKrw"), "300") && !broker.containsKey("accountName"), "active representative, sum and broker-only response");
            require("2026-11-01 12:13:14".equals(broker.get("registeredAt")), "recent date/time comes from the latest active account, excluding inactive accounts, other divisions and owners");
            require(listed.stream().filter(a -> a.get("brokerName").equals("토스")).findFirst().orElseThrow().get("registeredAt") == null, "missing registration timestamps remain null");
            int beforeRead = jdbc.writes;String initialTime = registeredAt(service);
            require(initialTime.equals(registeredAt(service)) && jdbc.writes == beforeRead, "reading recent registration time does not change it or write to the database");
            account(jdbc, 13).put("CREATED_AT", Timestamp.valueOf("2026-10-29 10:20:30"));
            require("2026-10-29 10:20:30".equals(service.findAccounts("REAL").stream().filter(a -> a.get("brokerName").equals("토스")).findFirst().orElseThrow().get("registeredAt")), "creation timestamp is used when update timestamp is missing");
            account(jdbc, 13).remove("CREATED_AT");
            require(service.findAccounts(null).size() == 3 && service.findAccounts("SCENARIO").size() == 1, "list isolates owner and actual/scenario");
            StockAccountRegistrationRequest body = registration("REAL", null, false);body.setAccountName("ignored legacy name");
            require(service.saveAccount(body) == 10 && jdbc.accounts.size() == 6, "registration restores all internal accounts without creating a name-based duplicate");
            require(principal(service) == null && amount(account(jdbc, 11).get("PRINCIPAL_KRW"), "100") && account(jdbc, 10).get("ACCOUNT_NAME").equals("이전계좌"), "restoration preserves missing amounts, existing principal and internal names");
            String registeredAt = registeredAt(service);
            require(registeredAt.compareTo(initialTime) > 0 && account(jdbc, 10).get("UPDATED_AT").equals(account(jdbc, 12).get("UPDATED_AT")), "explicit registration advances recent time for the broker's restored accounts");
            body.setUpdatePrincipal(true);body.setPrincipalKrw(new BigDecimal("1500000"));service.saveAccount(body);
            require(amount(principal(service), "1500000") && amount(account(jdbc, 10).get("PRINCIPAL_KRW"), "1500000") && amount(account(jdbc, 11).get("PRINCIPAL_KRW"), "0") && amount(account(jdbc, 12).get("PRINCIPAL_KRW"), "0"), "broker total stored once without double counting");
            require(registeredAt(service).compareTo(registeredAt) > 0, "updating principal advances recent registration time");
            require(amount(account(jdbc, 13).get("PRINCIPAL_KRW"), "50") && amount(account(jdbc, 14).get("PRINCIPAL_KRW"), "500") && amount(account(jdbc, 15).get("PRINCIPAL_KRW"), "900"), "principal scopes broker, owner and division");
            body.setPrincipalKrw(null);service.saveAccount(body);require(principal(service) == null, "blank principal remains unregistered");
            require(Timestamp.valueOf("2027-01-02 03:04:05").equals(account(jdbc, 14).get("UPDATED_AT")) && Timestamp.valueOf("2028-01-02 03:04:05").equals(account(jdbc, 15).get("UPDATED_AT")), "recent timestamp updates isolate division and owner");

            String beforeHoldingSave = registeredAt(service);
            require(service.save(holdingRequest(101L, "005930", "삼성전자", "DOMESTIC")) == 101 && id(holding(jdbc, 101), "ACCOUNT_ID") == 12, "edit without accountName preserves original internal account");
            require(registeredAt(service).compareTo(beforeHoldingSave) > 0, "holding save advances broker's recent time through the original account");
            String beforeImport = registeredAt(service);
            StockHoldingRequest imported = holdingRequest(null, "005930", "삼성전자", "DOMESTIC");imported.setQuantity(new BigDecimal("8"));int holdingCount = jdbc.holdings.size();
            require(service.save(imported) == 101 && jdbc.holdings.size() == holdingCount && id(holding(jdbc, 101), "ACCOUNT_ID") == 12 && amount(holding(jdbc, 101).get("QUANTITY"), "8"), "unambiguous import updates original holding and quantity");
            require(registeredAt(service).compareTo(beforeImport) > 0, "holding import advances broker's recent time");
            require(service.save(holdingRequest(null, "", "삼성전자", "DOMESTIC")) == 101 && holding(jdbc, 101).get("SHORT_CODE").equals("005930"), "name-only import matches uniquely and preserves stock code");
            jdbc.holdings.add(holding(105, 11, "005930", "삼성전자", "DOMESTIC"));
            reject(() -> service.save(holdingRequest(null, "005930", "삼성전자", "DOMESTIC")), "ambiguous import rejected");
            require(jdbc.holdings.size() == holdingCount + 1, "ambiguous import creates no duplicate");
            StockHoldingRequest secondLot = holdingRequest(null, "005930", "삼성전자", "DOMESTIC");
            secondLot.setAvgBuyPrice(new BigDecimal("2.50"));secondLot.setQuantity(new BigDecimal("3"));
            long secondLotId = service.save(secondLot);
            require(secondLotId != 101 && jdbc.holdings.size() == holdingCount + 2, "different purchase price creates a separate lot instead of overwriting the first");
            require(amount(holding(jdbc, 101).get("AVG_BUY_PRICE"), "1"), "first lot retains its purchase price");
            secondLot.setHoldingId(secondLotId);secondLot.setAvgBuyPrice(new BigDecimal("2.75"));service.save(secondLot);
            require(amount(holding(jdbc, secondLotId).get("AVG_BUY_PRICE"), "2.75") && amount(holding(jdbc, 101).get("AVG_BUY_PRICE"), "1"), "ID-based edits affect only the selected lot");

            reject(() -> service.save(holdingRequest(104L, "005930", "삼성전자", "DOMESTIC")), "other owner's holding ID rejected");
            List<Map<String, Object>> savedHoldings = new ArrayList<>();for (Map<String, Object> h : jdbc.holdings) savedHoldings.add(new LinkedHashMap<>(h));
            String beforeArchive = registeredAt(service);
            require(!service.deleteAccount(10, "SCENARIO") && !service.deleteAccount(15, "REAL"), "delete scopes division and owner");
            require(service.deleteAccount(10, "REAL") && !service.deleteAccount(10, "REAL"), "delete archives broker and is repeat-safe");
            require(!FixtureJdbc.active(account(jdbc, 10)) && !FixtureJdbc.active(account(jdbc, 11)) && !FixtureJdbc.active(account(jdbc, 12)), "all internal accounts archived");
            require(FixtureJdbc.active(account(jdbc, 13)) && FixtureJdbc.active(account(jdbc, 14)) && FixtureJdbc.active(account(jdbc, 15)), "unrelated registrations stay active");
            require(jdbc.holdings.equals(savedHoldings) && account(jdbc, 10).get("PRINCIPAL_KRW") == null, "archive preserves holdings and principal");
            reject(() -> service.save(holdingRequest(101L, "005930", "삼성전자", "DOMESTIC")), "stale ID autosave cannot restore archived broker");
            reject(() -> service.save(holdingRequest(null, "IONQ", "아이온큐", "OVERSEAS")), "stale import cannot restore archived broker");
            body.setUpdatePrincipal(false);require(service.saveAccount(body) == 10 && principal(service) == null, "explicit restore preserves missing principal");
            require(registeredAt(service).compareTo(beforeArchive) > 0, "restoring an archived broker advances recent registration time");
            require(jdbc.mutations.stream().noneMatch(sql -> sql.contains("DELETE FROM") || sql.contains("PORTFOLIO_SNAPSHOT")), "broker management retains snapshots and holding records");

            StockAccountRegistrationRequest fresh = registration("REAL", BigDecimal.ZERO, true);fresh.setBrokerName("새증권");
            require(service.saveAccount(fresh) == 16 && account(jdbc, 16).get("ACCOUNT_NAME").equals("기본") && amount(account(jdbc, 16).get("PRINCIPAL_KRW"), "0"), "new broker uses private default name and explicit zero");
            StockHoldingRequest newHolding = holdingRequest(null, "", "새종목", "DOMESTIC");newHolding.setBrokerName("새증권");service.save(newHolding);
            require(id(jdbc.holdings.get(jdbc.holdings.size() - 1), "ACCOUNT_ID") == 16, "new holding reuses registered broker");
            StockHoldingRequest otherMarket = holdingRequest(null, "", "새종목", "OVERSEAS");otherMarket.setBrokerName("새증권");
            int beforeOtherMarket = jdbc.holdings.size();service.save(otherMarket);
            require(jdbc.holdings.size() == beforeOtherMarket + 1, "different markets do not overwrite each other's holdings");
            for (StockAccountRegistrationRequest invalid : List.of(registration("WRONG", BigDecimal.ONE, true), registration("REAL", new BigDecimal("-1"), true), registration("REAL", new BigDecimal("1.001"), true), registration("REAL", new BigDecimal("10000000000000000"), true))) {
                int writes = jdbc.writes;reject(() -> service.saveAccount(invalid), "invalid registration rejected");require(jdbc.writes == writes, "invalid registration performs no writes");
            }
            reject(() -> service.deleteAccount(0, "REAL"), "invalid deletion ID rejected");
        } finally { RequestContextHolder.resetRequestAttributes(); java.util.TimeZone.setDefault(originalZone); }
        System.out.println("Broker grouping/principal, archive/restore, owner/division isolation, legacy holding preservation/import, migration and validation checks passed.");
    }

    private static void checkDuplicateAccountAmounts() {
        FixtureJdbc jdbc = new FixtureJdbc();
        Map<String, Object> duplicate = new LinkedHashMap<>(account(jdbc, 11));
        duplicate.put("PRINCIPAL_KRW", new BigDecimal("999999"));
        duplicate.put("UPDATED_AT", Timestamp.valueOf("2026-10-01 00:00:00"));
        jdbc.accounts.add(duplicate);
        jdbc.accounts.add(new LinkedHashMap<>(account(jdbc, 10)));
        StockAccountRepository repository = new StockAccountRepository(jdbc);
        StockAccountService service = new StockAccountService(repository);
        require(amount(principal(service), "300"), "latest duplicate is counted once; distinct internal accounts are still added");
        for (String input : List.of("1500000", "1500000", "10500000", "1250000.25", "0")) {
            service.saveAccount(registration("REAL", new BigDecimal(input), true));
            require(amount(principal(service), input), "saving replaces the broker amount exactly even with duplicate IDs: " + input);
            require(amount(repository.findRegisteredPrincipal("REAL"), new BigDecimal(input).add(new BigDecimal("50")).toPlainString()), "snapshot total uses the same deduplication");
            require(amount(service.findAccounts("SCENARIO").get(0).get("principalKrw"), "500"), "duplicate repair preserves the other division");
        }
        service.saveAccount(registration("REAL", null, true));
        require(principal(service) == null && repository.findRegisteredPrincipal("REAL") == null, "clearing an amount remains missing in both views");
    }

    private static void checkKoreanRegistrationTime() {
        var original = java.util.TimeZone.getDefault();
        bindSession();
        try {
            for (String zone : List.of("UTC", "America/Los_Angeles", "Asia/Seoul")) {
                java.util.TimeZone.setDefault(java.util.TimeZone.getTimeZone(zone));
                FixtureJdbc jdbc = new FixtureJdbc(); jdbc.accounts.clear();
                var row = account(11, "시간대검증", "기본", "REAL", OWNER, "0", true);
                row.put("UPDATED_AT", Timestamp.from(java.time.Instant.parse("2026-11-04T01:21:34Z")));
                jdbc.accounts.add(row);
                require("2026-11-04 10:21:34".equals(new StockAccountRepository(jdbc).findAccounts("REAL").get(0).get("registeredAt")),
                        "registration timestamp must use Korea time regardless of JVM timezone: " + zone);
            }
        } finally { java.util.TimeZone.setDefault(original); RequestContextHolder.resetRequestAttributes(); }
    }

    private static void bindSession() {
        HttpSession session = (HttpSession)Proxy.newProxyInstance(HttpSession.class.getClassLoader(), new Class<?>[]{HttpSession.class}, (proxy, method, args) -> {
            if (method.getName().equals("getAttribute")) return LoginSession.USER_ID.equals(args[0]) ? OWNER : LoginSession.USER_KEY.equals(args[0]) ? 1L : null;return null;
        });
        HttpServletRequest request = (HttpServletRequest)Proxy.newProxyInstance(HttpServletRequest.class.getClassLoader(), new Class<?>[]{HttpServletRequest.class}, (proxy, method, args) -> method.getName().equals("getSession") ? session : null);
        RequestContextHolder.setRequestAttributes(new ServletRequestAttributes(request));
    }
    private static StockAccountRegistrationRequest registration(String div, BigDecimal amount, boolean update) {
        StockAccountRegistrationRequest body = new StockAccountRegistrationRequest();body.setBrokerName(" 토스증권 ");body.setAccountDiv(div);body.setPrincipalKrw(amount);body.setUpdatePrincipal(update);return body;
    }
    private static StockHoldingRequest holdingRequest(Long id, String code, String name, String scope) {
        StockHoldingRequest row = new StockHoldingRequest();row.setHoldingId(id);row.setBrokerName(" 토스증권 ");row.setAccountDiv("REAL");row.setShortCode(code);row.setStockName(name);row.setMarketScope(scope);row.setQuantity(BigDecimal.ONE);row.setAvgBuyPrice(BigDecimal.ONE);return row;
    }
    private static Map<String, Object> account(long id, String broker, String name, String div, String owner, String principal, boolean active) { return row("ACCOUNT_ID", id, "BROKER_NAME", broker, "ACCOUNT_NAME", name, "ACCOUNT_DIV", div, "USER_ID", owner, "PRINCIPAL_KRW", principal == null ? null : new BigDecimal(principal), "IS_ACTIVE", active); }
    private static Map<String, Object> holding(long id, long accountId, String code, String name, String scope) { return row("HOLDING_ID", id, "ACCOUNT_ID", accountId, "SHORT_CODE", code, "STOCK_NAME", name, "MARKET_SCOPE", scope, "INVESTMENT_TERM", "LONG", "QUANTITY", BigDecimal.ONE, "AVG_BUY_PRICE", BigDecimal.ONE, "CURRENCY_CODE", "KRW"); }
    private static Map<String, Object> row(Object... fields) { Map<String, Object> row = new LinkedHashMap<>();for (int i = 0; i < fields.length; i += 2) row.put(fields[i].toString(), fields[i + 1]);return row; }
    private static <T> List<T> mapped(List<Map<String, Object>> rows, RowMapper<T> mapper) {
        List<T> mapped = new ArrayList<>();
        for (Map<String, Object> row : rows) {
            ResultSet rs = (ResultSet)Proxy.newProxyInstance(ResultSet.class.getClassLoader(), new Class<?>[]{ResultSet.class}, (proxy, method, args) -> {
                Object value = args == null ? null : args[0] instanceof Integer index ? new ArrayList<>(row.values()).get(index - 1) : row.get(args[0]);
                return switch (method.getName()) { case "getLong" -> value == null ? 0L : ((Number)value).longValue();case "getString" -> value == null ? null : value.toString();case "getBigDecimal", "getTimestamp" -> value;default -> null; };
            });
            try { mapped.add(mapper.mapRow(rs, mapped.size())); } catch (SQLException ex) { throw new AssertionError(ex); }
        }
        return mapped;
    }
    private static BigDecimal principal(StockAccountService service) { return (BigDecimal)service.findAccounts("REAL").stream().filter(a -> a.get("brokerName").equals("토스증권")).findFirst().orElseThrow().get("principalKrw"); }
    private static String registeredAt(StockAccountService service) { return (String)service.findAccounts("REAL").stream().filter(a -> a.get("brokerName").equals("토스증권")).findFirst().orElseThrow().get("registeredAt"); }
    private static Map<String, Object> account(FixtureJdbc jdbc, long id) { return byId(jdbc.accounts, "ACCOUNT_ID", id); }
    private static Map<String, Object> holding(FixtureJdbc jdbc, long id) { return byId(jdbc.holdings, "HOLDING_ID", id); }
    private static Map<String, Object> byId(List<Map<String, Object>> rows, String key, long id) { return rows.stream().filter(row -> id(row, key) == id).findFirst().orElse(null); }
    private static long id(Map<String, Object> row, String key) { return ((Number)row.get(key)).longValue(); }
    private static long maxId(List<Map<String, Object>> rows, String key) { return rows.stream().mapToLong(row -> id(row, key)).max().orElse(0); }
    private static boolean amount(Object actual, String expected) { return actual instanceof BigDecimal value && value.compareTo(new BigDecimal(expected)) == 0; }
    private static void reject(Runnable action, String message) { boolean rejected = false;try { action.run(); } catch (IllegalArgumentException ex) { rejected = true; }require(rejected, message); }
    private static void require(boolean condition, String message) { if (!condition) throw new AssertionError(message); }
}

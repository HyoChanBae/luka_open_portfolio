package com.example.service;

import com.example.controller.LongInvestmentApiController;
import com.example.model.StockAccountHolding;
import com.example.repository.LongInvestmentRepository;
import com.example.repository.StockAccountRepository;
import org.springframework.jdbc.core.JdbcTemplate;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Regression checks for the REAL/LONG read model and goal writes; no DB or network. */
public class LongInvestmentChecks {
    private static class Accounts extends StockAccountRepository {
        List<StockAccountHolding> rows = List.of();
        final List<String> divisions = new ArrayList<>();
        Accounts() { super(new JdbcTemplate()); }
        @Override public List<StockAccountHolding> findAll(String division) { divisions.add(division); return rows; }
    }
    private static class Prices extends StockCurrentPriceService {
        final Map<String, BigDecimal> values = new LinkedHashMap<>();
        final List<String> calls = new ArrayList<>();
        Prices() { super(new JdbcTemplate()); }
        @Override public Quote usdKrw() { throw new AssertionError("Valuation must use entered FX without another quote lookup"); }
        @Override public Quote latest(String symbol, String name, String market, String currency) {
            String key = symbol + ":" + currency;
            calls.add(key);
            if (!values.containsKey(key)) throw new IllegalStateException("No fixture quote");
            return new Quote(symbol, values.get(key), currency, "2026-11-11T01:00:00Z", "fixture");
        }
    }
    private static class Goals extends LongInvestmentRepository {
        boolean ready = true, failHistory, failGoals, failWrites;
        int writes;
        final Map<String, Goal> goals = new LinkedHashMap<>();
        PortfolioGoal portfolio;
        List<SnapshotQuantity> snapshots = List.of();
        Goals() { super(new JdbcTemplate()); }
        @Override public boolean goalsReady() { return ready; }
        @Override public Map<String, Goal> stockGoals() {
            if (failGoals) throw new IllegalStateException("fixture internal SQL detail");
            return goals;
        }
        @Override public PortfolioGoal portfolioGoal() { return portfolio; }
        @Override public List<SnapshotQuantity> snapshotQuantities() {
            if (failHistory) throw new IllegalStateException("fixture missing snapshot table");
            return snapshots;
        }
        @Override public void saveStockGoal(String key, BigDecimal quantity, Integer years, String sector, String memo) {
            writes++;
            goals.put(key, new Goal(key, quantity, years, sector, memo, "2026-11-11 10:00"));
        }
        @Override public void savePortfolioGoal(BigDecimal quantity, Integer years) {
            if (failWrites) throw new IllegalArgumentException("fixture internal SQL detail");
            writes++;
            portfolio = new PortfolioGoal(quantity, years, "2026-11-11 10:00");
        }
    }

    public static void main(String[] args) {
        groupingAndValuation();
        comparableKrwValuation();
        ambiguousNamesAndCurrency();
        recordedMaximums();
        historicalAliasesAndGoalContinuity();
        goalsAndValidation();
        System.out.println("LongInvestmentChecks passed");
    }

    private static void groupingAndValuation() {
        Accounts accounts = new Accounts();
        Prices prices = new Prices();
        Goals goals = new Goals();
        StockAccountHolding samsung = holding(1, "REAL", "LONG", "KRX:A005930.KS", "삼성 전자", "DOMESTIC", "KRW", "2", "100");
        accounts.rows = List.of(samsung, samsung,
                holding(2, "REAL", "LONG", "005930", "삼성전자", "DOMESTIC", "KRW", "0.5", "200"),
                holding(3, "REAL", "LONG", "", "삼성전자", "DOMESTIC", "KRW", "0.5", "300"),
                holding(4, "REAL", "LONG", "NYSE:IONQ", "아이온큐", "OVERSEAS", "USD", "3", "10"),
                holding(5, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "1", "14"),
                holding(6, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "KRW", "1", "15000"),
                holding(7, "VIRTUAL", "LONG", "AAPL", "애플", "OVERSEAS", "USD", "99", "1"),
                holding(8, "REAL", "SHORT", "AAPL", "애플", "OVERSEAS", "USD", "99", "1"),
                holding(9, "REAL", "MID", "AAPL", "애플", "OVERSEAS", "USD", "99", "1"));
        prices.values.put("005930:KRW", decimal("200"));
        prices.values.put("IONQ:USD", decimal("12"));
        LongInvestmentService service = new LongInvestmentService(accounts, prices, goals);
        var summary = service.findSummary();
        require(summary.accountDiv().equals("REAL") && summary.investmentTerm().equals("LONG"), "fixed real long scope");
        require(summary.holdings().size() == 3, "physical row deduplication, aliases, and long-term filtering");
        require(accounts.divisions.equals(List.of("REAL")), "account repository always uses REAL");
        amount(summary.totalQuantity(), "8", "total quantity excludes virtual and short/mid-term rows");
        var kr = find(summary, "005930", "KRW");
        amount(kr.quantity(), "3", "name-only lot joins the one unambiguous domestic code");
        amount(kr.costValue(), "450", "fractional quantity cost is summed exactly");
        amount(kr.averagePrice(), "150", "average price is quantity weighted");
        amount(kr.marketValue(), "600", "live quote determines market value");
        amount(kr.profit(), "150", "profit");
        require(kr.stockKey().matches("[a-f0-9]{64}"), "opaque canonical server key");
        require(kr.memos().equals(List.of("메모 1", "메모 2", "메모 3")), "entered holding memos preserved");
        require(kr.brokers().equals(List.of("토스", "증권사2")), "unique brokers preserved");
        var us = find(summary, "IONQ", "USD");
        amount(us.averagePrice(), "11", "overseas weighted average");
        amount(us.profit(), "4", "overseas profit remains in entered currency");
        var usKrw = find(summary, "IONQ", "KRW");
        require(usKrw.currentPrice() == null && usKrw.quoteAsOf() == null, "missing quote never reuses stale saved price");
        require(usKrw.fallbackCount() == 1, "fallback count marks missing quote");
        amount(usKrw.marketValue(), "15000", "explicit cost fallback");
        require(!us.stockKey().equals(usKrw.stockKey()), "different currency lots have separate identities");
        require(prices.calls.equals(List.of("005930:KRW", "IONQ:USD", "IONQ:KRW")), "quote only once per group");

        accounts.rows = List.of(holding(10, "REAL", "LONG", "ＫＲＸ:Ａ００５９３０.ＫＱ", "삼성전자", "DOMESTIC", "KRW", "3", "150"));
        require(service.findSummary().holdings().get(0).stockKey().equals(kr.stockKey()), "key survives lot changes and full-width aliases");
        accounts.rows = List.of(samsung, holding(1, "REAL", "LONG", "005930", "삼성전자", "DOMESTIC", "KRW", "999", "100"));
        expect(IllegalStateException.class, service::findSummary, "conflicting physical duplicates do not silently inflate quantity");
    }

    private static void ambiguousNamesAndCurrency() {
        Accounts accounts = new Accounts();
        Prices prices = new Prices();
        Goals goals = new Goals();
        accounts.rows = List.of(
                holding(1, "REAL", "LONG", "AAA", "동일 이름", "OVERSEAS", "USD", "1", "10"),
                holding(2, "REAL", "LONG", "BBB", "동일이름", "OVERSEAS", "USD", "2", "20"),
                holding(3, "REAL", "LONG", "", "동일이름", "OVERSEAS", "USD", "3", "30"),
                holding(4, "REAL", "LONG", "", "동일이름", "OVERSEAS", "KRW", "4", "40"));
        var summary = new LongInvestmentService(accounts, prices, goals).findSummary();
        require(summary.holdings().size() == 4, "ambiguous name-only instruments never attach to arbitrary code");
        amount(find(summary, "", "USD").quantity(), "3", "ambiguous name group remains separate");

        accounts.rows = List.of(holding(1, "REAL", "LONG", "AAA", "알파", "OVERSEAS", "USD", "1", null));
        prices.values.put("AAA:USD", decimal("50"));
        var incomplete = new LongInvestmentService(accounts, prices, goals).findSummary().holdings().get(0);
        require(incomplete.costValue() == null && incomplete.profit() == null && incomplete.averagePrice() == null,
                "unknown cost does not fabricate zero average or profit");
        amount(incomplete.marketValue(), "50", "valid quantity and quote still show market value");
    }

    private static void comparableKrwValuation() {
        Accounts accounts = new Accounts();
        Prices prices = new Prices();
        Goals goals = new Goals();
        accounts.rows = List.of(
                holding(1, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "2", "10", "1300"),
                holding(2, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "3", "20", "1400"),
                holding(3, "REAL", "LONG", "005930", "삼성전자", "DOMESTIC", "KRW", "2", "100", "9999"),
                holding(4, "REAL", "LONG", "005930", "삼성전자", "DOMESTIC", "KRW", "1", "110", null),
                holding(5, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "KRW", "1", "15000", "-1"));
        prices.values.put("IONQ:USD", decimal("12"));
        prices.values.put("IONQ:KRW", decimal("16000"));
        prices.values.put("005930:KRW", decimal("120"));
        LongInvestmentService service = new LongInvestmentService(accounts, prices, goals);
        var summary = service.findSummary();
        amount(find(summary, "IONQ", "USD").marketValue(), "60", "entered-currency valuation is unchanged");
        amount(find(summary, "IONQ", "USD").marketValueKrw(), "81600", "KRW valuation applies each lot's own quantity and exchange rate");
        amount(find(summary, "005930", "KRW").marketValueKrw(), "360", "KRW holdings ignore entered exchange rates including missing rates");
        amount(find(summary, "IONQ", "KRW").marketValueKrw(), "16000", "overseas holdings entered in KRW are not converted again");
        prices.values.clear();
        summary = service.findSummary();
        amount(find(summary, "IONQ", "USD").marketValueKrw(), "110000", "missing quotes use lot-specific converted cost, not weighted average times average FX");
        amount(find(summary, "005930", "KRW").marketValueKrw(), "310", "KRW cost fallback ignores exchange rates");

        for (String invalidFx : new String[] {null, "0", "-1"}) {
            accounts.rows = List.of(
                    holding(1, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "2", "10", "1300"),
                    holding(2, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "3", "20", invalidFx));
            prices.values.put("IONQ:USD", decimal("12"));
            var row = service.findSummary().holdings().get(0);
            require(row.marketValueKrw() == null, "one invalid FX makes the complete converted valuation unknown");
            amount(row.marketValue(), "60", "invalid FX does not hide entered-currency valuation");
            prices.values.clear();
            require(service.findSummary().holdings().get(0).marketValueKrw() == null, "cost fallback never publishes a partial converted sum");
        }
        for (String invalidQuantity : new String[] {null, "-1"}) {
            accounts.rows = List.of(
                    holding(1, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "2", "10", "1300"),
                    holding(2, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", invalidQuantity, "20", "1400"));
            prices.values.put("IONQ:USD", decimal("12"));
            require(service.findSummary().holdings().get(0).marketValueKrw() == null, "unknown quantity cannot produce a partial converted value");
        }
        for (String invalidAverage : new String[] {null, "-1"}) {
            accounts.rows = List.of(
                    holding(1, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "2", "10", "1300"),
                    holding(2, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "3", invalidAverage, "1400"));
            prices.values.put("IONQ:USD", decimal("12"));
            amount(service.findSummary().holdings().get(0).marketValueKrw(), "81600", "live converted valuation does not require acquisition cost");
            prices.values.clear();
            require(service.findSummary().holdings().get(0).marketValueKrw() == null, "missing cost makes fallback valuation unknown rather than partial");
        }
    }

    private static void recordedMaximums() {
        Accounts accounts = new Accounts();
        Prices prices = new Prices();
        Goals goals = new Goals();
        accounts.rows = List.of(holding(1, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "5", "10"),
                holding(2, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "KRW", "3", "15000"));
        goals.snapshots = List.of(
                snapshot(1, "2026-10-01 09:00", "NYSE:IONQ", "아이온큐", "USD", "4"),
                snapshot(1, "2026-10-01 09:00", "", "아이온큐", "USD", "3.5"),
                snapshot(2, "2026-10-02 09:00", "IONQ", "아이온큐", "USD", "6"),
                snapshot(2, "2026-10-02 09:00", "IONQ", "아이온큐", "KRW", "2"),
                snapshot(3, "2026-10-03 09:00", "IONQ", "아이온큐", "USD", "100"),
                snapshot(3, "2026-10-03 09:00", "IONQ", "아이온큐", "USD", null));
        LongInvestmentService service = new LongInvestmentService(accounts, prices, goals);
        var summary = service.findSummary();
        var us = find(summary, "IONQ", "USD");
        amount(us.maxQuantity(), "7.5", "max sums lots within snapshot, never across snapshots or unknown partial rows");
        require("2026-10-01 09:00".equals(us.maxQuantityAt()) && "snapshot".equals(us.maxQuantitySource()), "maximum's recorded time and source");
        var krw = find(summary, "IONQ", "KRW");
        amount(krw.maxQuantity(), "3", "current record can exceed saved records");
        require(krw.maxQuantityAt() == null && "current".equals(krw.maxQuantitySource()), "current maximum has no invented historical date");
        goals.failHistory = true;
        summary = service.findSummary();
        require(!summary.maxHistoryAvailable() && !summary.maxHistoryMessage().isBlank(), "unavailable snapshot history clearly explained");
        amount(find(summary, "IONQ", "USD").maxQuantity(), "5", "failure uses only known current baseline");
    }

    private static void goalsAndValidation() {
        Accounts accounts = new Accounts();
        Prices prices = new Prices();
        Goals goals = new Goals();
        accounts.rows = List.of(holding(1, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "5", "10"));
        LongInvestmentService service = new LongInvestmentService(accounts, prices, goals);
        LongInvestmentApiController controller = new LongInvestmentApiController(service);
        var summary = service.findSummary();
        String key = summary.holdings().get(0).stockKey();
        int callsBeforeSave = prices.calls.size();
        service.saveStockGoal(new LongInvestmentService.StockGoalRequest(key, decimal("100.12345678"), decimal("10"), " 기술 ", " 목표 메모 "));
        require(prices.calls.size() == callsBeforeSave, "goal ownership validation does not fetch external quotes");
        var saved = goals.goals.get(key);
        amount(saved.targetQuantity(), "100.12345678", "target fractional shares preserved");
        require(saved.targetYears() == 10 && saved.sector().equals("기술") && saved.memo().equals("목표 메모"), "saved fields normalized");
        service.savePortfolioGoal(new LongInvestmentService.PortfolioGoalRequest(decimal("1000"), decimal("20")));
        summary = service.findSummary();
        amount(summary.goal().targetQuantity(), "1000", "portfolio goal displayed");
        amount(summary.holdings().get(0).targetQuantity(), "100.12345678", "stock goal displayed");
        require(summary.goal().targetYears() == 20, "portfolio goal years displayed");
        require(controller.summary().getStatusCode().value() == 200 && "no-store".equals(controller.summary().getHeaders().getFirst("Cache-Control")), "API disables account caching");

        int writes = goals.writes;
        for (String quantity : List.of("-1", "1000000000001", "0.123456789")) {
            expect(IllegalArgumentException.class, () -> service.savePortfolioGoal(new LongInvestmentService.PortfolioGoalRequest(decimal(quantity), decimal("10"))), "invalid quantity rejected");
        }
        for (String years : List.of("-1", "101", "1.5", "99999999999999999999")) {
            expect(IllegalArgumentException.class, () -> service.savePortfolioGoal(new LongInvestmentService.PortfolioGoalRequest(decimal("100"), decimal(years))), "invalid years rejected without truncation");
        }
        expect(IllegalArgumentException.class, () -> service.saveStockGoal(new LongInvestmentService.StockGoalRequest(key, null, null, "x".repeat(101), null)), "long sector rejected");
        expect(IllegalArgumentException.class, () -> service.saveStockGoal(new LongInvestmentService.StockGoalRequest(key, null, null, null, "x".repeat(2001))), "long memo rejected");
        expect(IllegalArgumentException.class, () -> service.saveStockGoal(new LongInvestmentService.StockGoalRequest("a".repeat(64), null, null, null, null)), "unknown key cannot write another stock goal");
        require(goals.writes == writes, "validation failures never write");
        require(controller.savePortfolioGoal(new LongInvestmentService.PortfolioGoalRequest(decimal("-1"), null)).getStatusCode().value() == 400, "validation returns 400");

        accounts.rows = List.of(holding(1, "REAL", "SHORT", "IONQ", "아이온큐", "OVERSEAS", "USD", "5", "10"));
        expect(IllegalArgumentException.class, () -> service.saveStockGoal(new LongInvestmentService.StockGoalRequest(key, null, null, null, null)), "reclassified holding is no longer an owned long stock");
        accounts.rows = List.of(holding(1, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "5", "10"));
        goals.ready = false;
        summary = service.findSummary();
        require(!summary.goalSchemaReady() && summary.holdings().size() == 1 && summary.holdings().get(0).targetQuantity() == null, "missing goal schema never hides actual holdings");
        require(summary.goal().targetQuantity() == null && !summary.goalMessage().isBlank(), "missing targets stay unset");
        require(controller.savePortfolioGoal(new LongInvestmentService.PortfolioGoalRequest(null, null)).getStatusCode().value() == 503, "manual DDL needed yields 503");
        goals.ready = true;
        service.saveStockGoal(new LongInvestmentService.StockGoalRequest(key, null, null, null, null));
        service.savePortfolioGoal(new LongInvestmentService.PortfolioGoalRequest(null, null));
        require(goals.goals.get(key).targetQuantity() == null && goals.portfolio.targetYears() == null, "null clears goals after schema becomes available without restart");
        goals.failWrites = true;
        var failedSave = controller.savePortfolioGoal(new LongInvestmentService.PortfolioGoalRequest(decimal("1"), decimal("1")));
        require(failedSave.getStatusCode().value() == 500 && !String.valueOf(failedSave.getBody()).contains("SQL"), "unexpected storage errors cannot leak SQL through validation responses");
        goals.failGoals = true;
        summary = service.findSummary();
        require(!summary.goalSchemaReady() && summary.holdings().size() == 1 && !summary.goalMessage().contains("SQL"), "goal read failure remains safe and still loads holdings");
    }

    private static void historicalAliasesAndGoalContinuity() {
        Accounts accounts = new Accounts();
        Prices prices = new Prices();
        Goals goals = new Goals();
        StockAccountHolding nameOnly = holding(1, "REAL", "LONG", "", "아이온큐", "OVERSEAS", "USD", "2", "10");
        StockAccountHolding coded = holding(2, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "USD", "1", "12");
        accounts.rows = List.of(nameOnly);
        goals.snapshots = List.of(snapshot(1, "2026-10-01 10:00", "NYSE:IONQ", "아이온큐", "USD", "10"));
        LongInvestmentService service = new LongInvestmentService(accounts, prices, goals);
        var row = service.findSummary().holdings().get(0);
        String nameKey = row.stockKey();
        amount(row.maxQuantity(), "10", "coded historical snapshot maps back to the unique current name-only group");
        require("snapshot".equals(row.maxQuantitySource()), "historical alias preserves recorded source");
        goals.goals.put(nameKey, new LongInvestmentRepository.Goal(nameKey, decimal("100"), 10, "기술", "이름 기준 목표", "2026-11-01 10:00:00.000000000"));
        accounts.rows = List.of(nameOnly, coded);
        row = service.findSummary().holdings().get(0);
        String codeKey = row.stockKey();
        require(!nameKey.equals(codeKey), "current canonical identity becomes code based when a code is entered");
        amount(row.targetQuantity(), "100", "goal saved before code entry still displays by unique name alias");
        amount(row.maxQuantity(), "10", "historical max remains stable after code entry");

        goals.goals.put(codeKey, new LongInvestmentRepository.Goal(codeKey, decimal("200"), 20, null, null, "2026-11-02 10:00:00.000000000"));
        amount(service.findSummary().holdings().get(0).targetQuantity(), "200", "newer coded goal wins");
        accounts.rows = List.of(nameOnly);
        amount(service.findSummary().holdings().get(0).targetQuantity(), "200", "code removal recovers coded goal through unique recorded alias");
        goals.goals.put(nameKey, new LongInvestmentRepository.Goal(nameKey, decimal("300"), 30, null, null, "2026-11-03 10:00:00.000000000"));
        amount(service.findSummary().holdings().get(0).targetQuantity(), "300", "later name-only goal edit is not replaced by stale coded goal");
        accounts.rows = List.of(coded);
        amount(service.findSummary().holdings().get(0).targetQuantity(), "300", "restoring code retains the latest name-based edit");
        goals.goals.put(codeKey, new LongInvestmentRepository.Goal(codeKey, decimal("400"), 40, null, null, "2026-11-03 10:00:00.000000000"));
        amount(service.findSummary().holdings().get(0).targetQuantity(), "400", "coded goal wins exact timestamp ties deterministically");

        accounts.rows = List.of(holding(3, "REAL", "LONG", "IONQ", "아이온큐", "OVERSEAS", "KRW", "2", "15000"));
        require(service.findSummary().holdings().get(0).targetQuantity() == null, "goals never cross entered currencies");

        accounts.rows = List.of(nameOnly);
        goals.snapshots = List.of(snapshot(1, "2026-10-01 10:00", "IONQ", "아이온큐", "USD", "10"),
                snapshot(2, "2026-10-02 10:00", "OTHER", "아이온큐", "USD", "20"));
        amount(service.findSummary().holdings().get(0).maxQuantity(), "2", "ambiguous historical code aliases never inflate name-only maximum");
        accounts.rows = List.of(coded, holding(4, "REAL", "LONG", "OTHER", "아이온큐", "OVERSEAS", "USD", "1", "10"));
        goals.goals.remove(codeKey);
        var ambiguous = service.findSummary();
        require(ambiguous.holdings().stream().allMatch(holding -> holding.targetQuantity() == null), "same-name goal is not borrowed by ambiguous coded instruments");
    }

    private static StockAccountHolding holding(long id, String division, String term, String symbol, String name,
                                                String market, String currency, String quantity, String average) {
        return holding(id, division, term, symbol, name, market, currency, quantity, average, "1");
    }
    private static StockAccountHolding holding(long id, String division, String term, String symbol, String name,
                                                String market, String currency, String quantity, String average, String fx) {
        return new StockAccountHolding(id, 10, id % 2 == 0 ? "증권사2" : "토스", "기본", "GENERAL", division, market, term,
                symbol, name, "", currency, decimal(quantity), decimal(average), decimal("9999999"), decimal(fx), "메모 " + id, "2026-11-01");
    }
    private static LongInvestmentRepository.SnapshotQuantity snapshot(long id, String at, String symbol, String name, String currency, String quantity) {
        return new LongInvestmentRepository.SnapshotQuantity(id, at, "OVERSEAS", symbol, name, currency, decimal(quantity));
    }
    private static LongInvestmentService.Holding find(LongInvestmentService.Summary summary, String code, String currency) {
        return summary.holdings().stream().filter(row -> code.equals(row.shortCode()) && currency.equals(row.currencyCode())).findFirst().orElseThrow();
    }
    private static BigDecimal decimal(String value) { return value == null ? null : new BigDecimal(value); }
    private static void amount(BigDecimal actual, String expected, String message) {
        require(actual != null && actual.compareTo(decimal(expected)) == 0, message + ": expected " + expected + ", got " + actual);
    }
    private static void require(boolean condition, String message) { if (!condition) throw new AssertionError(message); }
    private static void expect(Class<? extends RuntimeException> type, Runnable action, String message) {
        try { action.run(); } catch (RuntimeException ex) { if (type.isInstance(ex)) return; throw ex; }
        throw new AssertionError(message);
    }
}

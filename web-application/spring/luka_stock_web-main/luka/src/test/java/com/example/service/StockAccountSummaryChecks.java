package com.example.service;

import com.example.controller.StockAccountApiController;
import com.example.model.StockAccountHolding;
import com.example.repository.StockAccountRepository;
import org.springframework.jdbc.core.JdbcTemplate;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Read-only portfolio summary regression checks; no network or database is used. */
public class StockAccountSummaryChecks {
    private static class FixtureRepository extends StockAccountRepository {
        BigDecimal planned = decimal("100000");
        List<StockAccountHolding> holdings = List.of();
        final List<String> divisions = new ArrayList<>();
        FixtureRepository() { super(new JdbcTemplate()); }
        @Override public BigDecimal findRegisteredPrincipal(String div) { divisions.add(div); return planned; }
        @Override public List<StockAccountHolding> findAll(String div) { divisions.add(div); return holdings; }
    }

    private static class FixturePrices extends StockCurrentPriceService {
        final Map<String, BigDecimal> prices = new LinkedHashMap<>();
        final List<String> requests = new ArrayList<>();
        FixturePrices() { super(new JdbcTemplate()); }
        @Override public Quote latest(String symbol, String name, String market, String currency) {
            String key = symbol + ":" + currency;
            requests.add(key);
            if (!prices.containsKey(key)) throw new IllegalStateException("fixture quote unavailable");
            return new Quote(symbol, prices.get(key), currency, "2026-11-11T01:00:00Z", "fixture");
        }
    }

    public static void main(String[] args) throws Exception {
        FixtureRepository repository = new FixtureRepository();
        FixturePrices prices = new FixturePrices();
        StockAccountService service = new StockAccountService(repository);
        var priceField = StockAccountService.class.getDeclaredField("currentPrices");
        priceField.setAccessible(true);
        priceField.set(service, prices);

        repository.holdings = List.of(
                holding(1, "005930", "DOMESTIC", "KRW", "2", "100", "6667"),
                holding(2, "IONQ", "OVERSEAS", "USD", "3", "10", "1300"),
                holding(3, "IONQ", "OVERSEAS", "KRW", "2", "15000", "999"),
                holding(4, "IONQ", "OVERSEAS", "USD", "1", "11", "1200"));
        prices.prices.put("005930:KRW", decimal("120"));
        prices.prices.put("IONQ:USD", decimal("12"));
        prices.prices.put("IONQ:KRW", decimal("16000"));
        Map<String, Object> summary = service.findSummary("실제");
        amount(summary, "plannedAmountKrw", "100000");
        amount(summary, "purchaseAmountKrw", "82400");
        amount(summary, "remainingPlanKrw", "17600");
        amount(summary, "marketValueKrw", "93440");
        amount(summary, "profitKrw", "11040");
        amount(summary, "profitRate", "13.398058");
        require(repository.divisions.equals(List.of("REAL", "REAL")), "both reads use canonical actual-account division");
        require(prices.requests.equals(List.of("005930:KRW", "IONQ:USD", "IONQ:KRW")), "quotes are reused per currency, including overseas KRW holdings");
        require(summary.get("holdingCount").equals(4) && summary.get("costFallbackCount").equals(0), "counts describe actual holding rows");

        repository.planned = null;
        summary = service.findSummary("REAL");
        require(summary.get("plannedAmountKrw") == null && summary.get("remainingPlanKrw") == null, "missing registered plans stay unknown");
        amount(summary, "purchaseAmountKrw", "82400");
        repository.planned = decimal("100");
        amount(service.findSummary("REAL"), "remainingPlanKrw", "-82300");

        repository.holdings = List.of(holding(5, "UNKNOWN", "OVERSEAS", "USD", "2", "10", "1300"));
        summary = service.findSummary("REAL");
        amount(summary, "purchaseAmountKrw", "26000");
        amount(summary, "marketValueKrw", "26000");
        amount(summary, "profitKrw", "0");
        require(summary.get("costFallbackCount").equals(1), "unavailable live quotes use cost, ignoring stale saved price");

        for (StockAccountHolding invalid : List.of(
                holding(6, "IONQ", "OVERSEAS", "USD", "2", "10", null),
                holding(6, "IONQ", "OVERSEAS", "USD", "2", "10", "0"),
                holding(6, "IONQ", "OVERSEAS", "USD", "2", null, "1300"),
                holding(6, "IONQ", "OVERSEAS", "USD", null, "10", "1300"))) {
            repository.holdings = List.of(holding(1, "005930", "DOMESTIC", "KRW", "2", "100", "1"), invalid);
            summary = service.findSummary("REAL");
            for (String field : List.of("purchaseAmountKrw", "remainingPlanKrw", "marketValueKrw", "profitKrw", "profitRate")) {
                require(summary.get(field) == null, "incomplete valuation does not publish a partial " + field);
            }
            require(summary.get("unknownCount").equals(1), "missing cost or exchange rate is counted");
        }

        StockAccountHolding duplicate = holding(7, "005930", "DOMESTIC", "KRW", "2", "100", "1");
        repository.holdings = List.of(duplicate, duplicate);
        summary = service.findSummary("REAL");
        amount(summary, "purchaseAmountKrw", "200");
        require(summary.get("holdingCount").equals(1), "duplicate physical rows do not inflate totals");
        repository.holdings = List.of(duplicate, holding(7, "005930", "DOMESTIC", "KRW", "3", "100", "1"));
        reject(() -> service.findSummary("REAL"), "conflicting duplicate rows are rejected");
        repository.holdings = List.of();
        summary = service.findSummary("REAL");
        amount(summary, "purchaseAmountKrw", "0");
        amount(summary, "remainingPlanKrw", "100");
        amount(summary, "profitRate", "0");
        repository.planned = null;
        require(service.findSummary("REAL").get("remainingPlanKrw") == null, "an empty account without a plan has no fabricated cash");
        reject(() -> service.findSummary(null), "a division is required");
        reject(() -> service.findSummary("ALL"), "mixed account divisions are rejected");

        var response = new StockAccountApiController(service).summary("REAL");
        require(response.getStatusCode().value() == 200 && "no-store".equals(response.getHeaders().getFirst("Cache-Control")), "successful summary is returned without caching account data");
        require(new StockAccountApiController(service).summary("ALL").getStatusCode().value() == 400, "invalid division returns a client error");
        System.out.println("StockAccountSummaryChecks passed");
    }

    private static StockAccountHolding holding(long id, String symbol, String market, String currency, String quantity, String average, String fx) {
        return new StockAccountHolding(id, 10, "fixture", "기본", "GENERAL", "REAL", market, "LONG", symbol, symbol, "", currency,
                decimal(quantity), decimal(average), decimal("999999"), decimal(fx), "", "2026-11-01");
    }
    private static BigDecimal decimal(String value) { return value == null ? null : new BigDecimal(value); }
    private static void amount(Map<String, Object> summary, String field, String expected) {
        require(summary.get(field) instanceof BigDecimal value && value.compareTo(decimal(expected)) == 0,
                field + " expected " + expected + ", got " + summary.get(field));
    }
    private static void require(boolean condition, String message) { if (!condition) throw new AssertionError(message); }
    private static void reject(Runnable action, String message) {
        try { action.run(); } catch (IllegalArgumentException expected) { return; }
        throw new AssertionError(message);
    }
}

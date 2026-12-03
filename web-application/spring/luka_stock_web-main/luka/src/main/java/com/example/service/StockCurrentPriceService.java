package com.example.service;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.beans.factory.annotation.Autowired;
import java.time.*;
import java.math.BigDecimal;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/** KIS current prices. asOf is the retrieval time: these endpoints omit the trade timestamp. */
@Service
public class StockCurrentPriceService {
    private final JdbcTemplate jdbc;
    private final KisApiClient client;
    private final Clock clock;
    private final KisMarketData marketData;
    private final Map<String, Cached> cache = new ConcurrentHashMap<>();
    public StockCurrentPriceService(JdbcTemplate jdbc) { this(jdbc, KisApiClient.shared()); }
    @Autowired
    public StockCurrentPriceService(JdbcTemplate jdbc, KisApiClient client) { this(jdbc, client, Clock.systemUTC()); }
    StockCurrentPriceService(JdbcTemplate jdbc, KisApiClient client, Clock clock) {
        this.jdbc = jdbc;
        this.client = client;
        this.clock = clock;
        this.marketData = new KisMarketData(client, clock);
    }
    public record Quote(String symbol, BigDecimal price, String currency, String asOf, String source) {}
    private record Cached(Instant until, Quote quote) {}

    public Quote usdKrw() {
        String key = "FX:USD/KRW";
        Cached saved = cache.get(key);
        if (saved != null && saved.until().isAfter(clock.instant())) return saved.quote();
        // t_rate is KIS's USD valuation rate, not an independently streamed FX quote.
        var instrument = new KisMarketData.Instrument("AAPL", "NAS", "USD");
        var snapshot = marketData.detailSnapshot(instrument);
        JsonNode detail = snapshot.output();
        BigDecimal rate = KisMarketData.positive(detail.path("t_rate"));
        if (rate == null || !"USD".equals(detail.path("curr").asText("")))
            throw new IllegalStateException("한국투자증권 USD/KRW 적용환율을 확인하지 못했습니다.");
        Quote quote = exchangeRateQuote(new Quote("USD/KRW", rate, "KRW", snapshot.retrievedAt().toString(),
                "한국투자증권 KIS · USD/KRW 당일 적용환율 · 조회 시각"));
        cache.put(key, new Cached(Instant.parse(quote.asOf()).plusSeconds(60), quote));
        return quote;
    }

    static Quote exchangeRateQuote(Quote quote) {
        if (quote == null || !"KRW".equals(quote.currency())) {
            throw new IllegalStateException("USD/KRW 환율 정보를 확인하지 못했습니다.");
        }
        requireUsableQuote(quote);
        return new Quote(quote.symbol(), quote.price(), quote.currency(), quote.asOf(), "한국투자증권 KIS · USD/KRW 당일 적용환율 · 조회 시각");
    }

    /** Convert a live market quote to the holding's entered currency without changing its acquisition cost. */
    public Quote latest(String rawSymbol, String name, String market, String targetCurrency) {
        Quote quote = latest(rawSymbol, name, market);
        requireUsableQuote(quote);
        String target = targetCurrency == null ? "" : targetCurrency.trim().toUpperCase(Locale.ROOT);
        if (target.isEmpty() || target.equalsIgnoreCase(quote.currency())) return quote;
        if (!"OVERSEAS".equals(market) || !"USD".equalsIgnoreCase(quote.currency()) || !"KRW".equals(target)) {
            throw new IllegalArgumentException("시세 통화(" + quote.currency() + ")와 입력 통화(" + target + ")가 다릅니다.");
        }
        Quote fx = exchangeRateQuote(usdKrw());
        Quote converted = new Quote(quote.symbol(), quote.price().multiply(fx.price()), "KRW", quote.asOf(),
                quote.source() + " · 원화 환산 ($1 = " + fx.price().stripTrailingZeros().toPlainString()
                        + "원, 환율 조회시각 " + fx.asOf() + ")");
        requireUsableQuote(converted);
        return converted;
    }

    private static void requireUsableQuote(Quote quote) {
        if (quote == null || quote.price() == null || quote.price().signum() <= 0 || !Double.isFinite(quote.price().doubleValue())
                || quote.currency() == null || quote.currency().isBlank() || quote.asOf() == null) {
            throw new IllegalStateException("가격 또는 시세 기준시각이 없습니다.");
        }
        try {
            if (!Instant.parse(quote.asOf()).isAfter(Instant.EPOCH)) throw new java.time.DateTimeException("Non-positive quote timestamp");
        } catch (java.time.DateTimeException ex) {
            throw new IllegalStateException("유효한 시세 기준시각이 없습니다.", ex);
        }
    }

    public Quote latest(String rawSymbol, String name, String market) {
        if (!Set.of("DOMESTIC", "OVERSEAS").contains(market == null ? "" : market)) throw new IllegalArgumentException("국내·해외 구분을 확인해 주세요.");
        String symbol = rawSymbol == null ? "" : rawSymbol.trim().toUpperCase(Locale.ROOT);
        if (symbol.isEmpty() && name != null) {
            Map<String, String> aliases = Map.ofEntries(
                Map.entry("아이온큐", "IONQ"), Map.entry("리게티컴퓨팅", "RGTI"), Map.entry("뉴스케일파워", "SMR"),
                Map.entry("오클로", "OKLO"), Map.entry("이노데이터", "INOD"), Map.entry("팔로알토네트웍스", "PANW"),
                Map.entry("삼성전자", "005930"), Map.entry("레인보우로보틱스", "277810"), Map.entry("ACEKRX금현물", "411060"),
                Map.entry("두산에너빌리티", "034020"), Map.entry("TSMC(ADR)", "TSM"), Map.entry("TSMC", "TSM"));
            String normalized = name.replaceAll("\\s+", "");
            String known = aliases.get(normalized);
            if (known != null && (market.equals("DOMESTIC") == known.matches("\\d{6}"))) symbol = known;
        }
        if (symbol.isEmpty()) {
            if (name == null || name.isBlank() || name.length() > 200) throw new IllegalArgumentException("종목명을 입력해 주세요.");
            List<String> codes = jdbc.query("SELECT DISTINCT SHORT_CODE FROM STOCK_MASTER WHERE REPLACE(UPPER(STOCK_NAME), ' ', '') = REPLACE(UPPER(?), ' ', '') AND SHORT_CODE IS NOT NULL", (rs, i) -> rs.getString(1), name.trim());
            if (codes.size() != 1) throw new IllegalArgumentException("종목을 정확히 식별하지 못했습니다.");
            symbol = codes.get(0).trim().toUpperCase(Locale.ROOT);
        }
        symbol = KisMarketData.normalizeSymbol(symbol, market);
        String key = market + ":" + symbol;
        Cached saved = cache.get(key);
        if (saved != null && saved.until().isAfter(clock.instant())) return saved.quote();
        var instrument = marketData.resolve(symbol, market);
        JsonNode output;
        Instant retrievedAt;
        if ("DOMESTIC".equals(market)) {
            output = client.get("/uapi/domestic-stock/v1/quotations/inquire-price", "FHKST01010100",
                    Map.of("FID_COND_MRKT_DIV_CODE", "J", "FID_INPUT_ISCD", instrument.symbol())).path("output");
            retrievedAt = clock.instant();
        } else {
            var snapshot = marketData.detailSnapshot(instrument);
            output = snapshot.output();
            retrievedAt = snapshot.retrievedAt();
        }
        Quote quote = parse(output, instrument.symbol(), instrument.currency(), market, retrievedAt);
        if (cache.size() > 512) cache.clear();
        cache.put(key, new Cached(Instant.parse(quote.asOf()).plusSeconds(60), quote));
        return quote;
    }

    static Quote parse(JsonNode output, String symbol, String currency, String market, Instant retrievedAt) {
        BigDecimal price = KisMarketData.positive(output.path("DOMESTIC".equals(market) ? "stck_prpr" : "last"));
        Quote quote = new Quote(symbol, price, currency, retrievedAt == null ? null : retrievedAt.toString(),
                "한국투자증권 KIS · 현재가 · 조회 시각 (체결시각 미제공, 지연 가능)");
        requireUsableQuote(quote);
        return quote;
    }
}

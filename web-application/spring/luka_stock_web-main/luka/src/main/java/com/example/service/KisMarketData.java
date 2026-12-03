package com.example.service;

import com.fasterxml.jackson.databind.JsonNode;
import java.math.BigDecimal;
import java.time.Instant;
import java.time.Clock;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

/** Resolves KIS quotation exchange codes, never an order/account exchange code. */
public final class KisMarketData {
    private static final Map<String, String> EXCHANGES = Map.ofEntries(
        Map.entry("NASDAQ", "NAS"), Map.entry("NAS", "NAS"), Map.entry("NYSE", "NYS"),
        Map.entry("NYS", "NYS"), Map.entry("AMEX", "AMS"), Map.entry("NYSEARCA", "AMS"),
        Map.entry("AMS", "AMS"));
    private final KisApiClient client;
    private final Clock clock;
    private final Map<String, Resolved> instruments = new ConcurrentHashMap<>();
    private final Map<String, DetailSnapshot> details = new ConcurrentHashMap<>();
    public record Instrument(String symbol, String exchange, String currency) {}
    private record Resolved(Instrument instrument, Instant until) {}
    public record DetailSnapshot(JsonNode output, Instant retrievedAt) {}

    public KisMarketData(KisApiClient client) { this(client, Clock.systemUTC()); }
    KisMarketData(KisApiClient client, Clock clock) { this.client = client; this.clock = clock; }

    public static String normalizeSymbol(String raw, String market) {
        if (!Set.of("DOMESTIC", "OVERSEAS").contains(market == null ? "" : market))
            throw new IllegalArgumentException("국내·해외 구분을 확인해 주세요.");
        String symbol = raw == null ? "" : raw.trim().toUpperCase(Locale.ROOT);
        if ("DOMESTIC".equals(market)) {
            symbol = symbol.replaceFirst("^KRX:", "").replaceFirst("\\.(KS|KQ)$", "");
            if (!symbol.matches("[0-9]{6}")) throw new IllegalArgumentException("국내 종목코드는 6자리 숫자로 입력해 주세요.");
        } else {
            String[] parts = symbol.split(":", -1);
            if (parts.length > 2 || (parts.length == 2 && !EXCHANGES.containsKey(parts[0]))
                    || !parts[parts.length - 1].matches("[A-Z0-9][A-Z0-9.\\-/]{0,19}")
                    || parts[parts.length - 1].contains("..") || parts[parts.length - 1].contains("//"))
                throw new IllegalArgumentException("미국 종목코드와 거래소(NASDAQ·NYSE·AMEX)를 확인해 주세요.");
            // KIS uses BRK/B, while existing holdings can contain BRK-B or BRK.B.
            String ticker = parts[parts.length - 1];
            if (ticker.matches("[A-Z]+[.\\-][A-Z]")) ticker = ticker.replace('.', '/').replace('-', '/');
            symbol = parts.length == 2 ? EXCHANGES.get(parts[0]) + ":" + ticker : ticker;
        }
        return symbol;
    }

    public Instrument resolve(String raw, String market) {
        String symbol = normalizeSymbol(raw, market);
        if ("DOMESTIC".equals(market)) return new Instrument(symbol, "J", "KRW");
        Resolved saved = instruments.get(symbol);
        if (saved != null && saved.until().isAfter(clock.instant())) return saved.instrument();
        String[] parts = symbol.split(":");
        String ticker = parts[parts.length - 1];
        List<String> candidates = parts.length == 2 ? List.of(parts[0]) : List.of("NAS", "NYS", "AMS");
        for (String exchange : candidates) {
            JsonNode output = fetchDetail(exchange, ticker).output();
            if (positive(output.path("last")) == null) continue;
            String currency = output.path("curr").asText("").trim().toUpperCase(Locale.ROOT);
            if (!"USD".equals(currency))
                throw new IllegalStateException("한국투자증권 미국주식의 달러 시세를 확인하지 못했습니다.");
            Instrument instrument = new Instrument(ticker, exchange, currency);
            if (instruments.size() >= 512) instruments.clear();
            instruments.put(symbol, new Resolved(instrument, clock.instant().plusSeconds(3600)));
            return instrument;
        }
        throw new IllegalArgumentException("한국투자증권에서 해당 종목의 시세를 찾을 수 없습니다. 종목코드와 거래소를 확인해 주세요.");
    }

    /** Return the price and its retrieval time together, even if another request refreshes the cache. */
    public DetailSnapshot detailSnapshot(Instrument instrument) {
        return fetchDetail(instrument.exchange(), instrument.symbol());
    }

    private DetailSnapshot fetchDetail(String exchange, String symbol) {
        String key = exchange + ":" + symbol;
        DetailSnapshot saved = details.get(key);
        if (saved != null && saved.retrievedAt().plusSeconds(60).isAfter(clock.instant())) return saved;
        JsonNode output = client.get("/uapi/overseas-price/v1/quotations/price-detail", "HHDFS76200200",
                Map.of("AUTH", "", "EXCD", exchange, "SYMB", symbol)).path("output");
        if (details.size() >= 512) details.clear();
        DetailSnapshot snapshot = new DetailSnapshot(output, clock.instant());
        details.put(key, snapshot);
        return snapshot;
    }

    public static BigDecimal positive(JsonNode value) {
        try {
            BigDecimal number = new BigDecimal(value.asText("").trim());
            return number.signum() > 0 && Double.isFinite(number.doubleValue()) ? number : null;
        } catch (NumberFormatException ex) { return null; }
    }
}

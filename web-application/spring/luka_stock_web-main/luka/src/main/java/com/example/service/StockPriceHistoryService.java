package com.example.service;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.ConcurrentHashMap;

/** KIS adjusted daily candles, independent of portfolio snapshots and account quantities. */
@Service
public class StockPriceHistoryService {
    private static final ZoneId SEOUL = ZoneId.of("Asia/Seoul");
    private static final DateTimeFormatter KIS_DATE = DateTimeFormatter.BASIC_ISO_DATE;
    private static final String SOURCE = "한국투자증권 KIS · 일별 시세 · 수정주가";
    private static final String DOMESTIC_PATH = "/uapi/domestic-stock/v1/quotations/inquire-daily-itemchartprice";
    private static final String OVERSEAS_PATH = "/uapi/overseas-price/v1/quotations/dailyprice";
    private final KisApiClient client;
    private final KisMarketData marketData;
    private final Map<String, CachedHistory> cache = new ConcurrentHashMap<>();
    private final Clock clock;

    public StockPriceHistoryService() { this(KisApiClient.shared(), Clock.systemUTC()); }

    @Autowired
    public StockPriceHistoryService(KisApiClient client) { this(client, Clock.systemUTC()); }

    StockPriceHistoryService(Clock clock) { this(KisApiClient.shared(), clock); }

    StockPriceHistoryService(KisApiClient client, Clock clock) {
        this.client = client;
        this.marketData = new KisMarketData(client);
        this.clock = clock;
    }

    public record Price(String date, double close, Double open, Double high, Double low, Double volume) {}
    public record History(String symbol, String currency, String from, String to, String source, List<Price> prices) {}
    private record CachedHistory(Instant expiresAt, History history) {}

    public History history(String rawSymbol, String market, LocalDate from) {
        // Validate before resolving the exchange, which can make an external request.
        String symbol = KisMarketData.normalizeSymbol(rawSymbol, market);
        LocalDate to = LocalDate.now(clock.withZone(SEOUL));
        if (from == null || from.isAfter(to) || from.isBefore(LocalDate.of(1900, 1, 1))) {
            throw new IllegalArgumentException("주식가격 조회 시작일을 확인해 주세요.");
        }
        String key = market + ":" + symbol + ":" + from + ":" + to;
        CachedHistory saved = cache.get(key);
        if (saved != null && saved.expiresAt().isAfter(clock.instant())) return saved.history();

        var instrument = marketData.resolve(symbol, market);
        History history = fetch(instrument.symbol(), instrument.exchange(), instrument.currency(),
                "DOMESTIC".equals(market), from, to);
        synchronized (cache) {
            cache.entrySet().removeIf(entry -> !entry.getValue().expiresAt().isAfter(clock.instant()));
            if (cache.size() >= 256) cache.clear();
            cache.put(key, new CachedHistory(clock.instant().plusSeconds(900), history));
        }
        return history;
    }

    private History fetch(String symbol, String exchange, String currency, boolean domestic,
                          LocalDate from, LocalDate to) {
        Map<LocalDate, Price> daily = new TreeMap<>();
        LocalDate cursor = to;
        int pages = 0;
        while (!cursor.isBefore(from)) {
            // An uncooperative provider must produce an error, never a silently truncated chart.
            if (++pages > 1000) throw new IllegalStateException("한국투자증권 시세 조회가 너무 길어졌습니다. 조회 기간을 줄여 주세요.");
            JsonNode response = domestic
                    ? client.get(DOMESTIC_PATH, "FHKST03010100", Map.of(
                            "FID_COND_MRKT_DIV_CODE", "J", "FID_INPUT_ISCD", symbol,
                            "FID_INPUT_DATE_1", from.format(KIS_DATE), "FID_INPUT_DATE_2", cursor.format(KIS_DATE),
                            "FID_PERIOD_DIV_CODE", "D", "FID_ORG_ADJ_PRC", "0"))
                    : client.get(OVERSEAS_PATH, "HHDFS76240000", Map.of(
                            "AUTH", "", "EXCD", exchange, "SYMB", symbol,
                            "GUBN", "0", "BYMD", cursor.format(KIS_DATE), "MODP", "1"));
            JsonNode rows = response.path("output2");
            if (!rows.isArray()) throw new IllegalStateException("한국투자증권 일별 시세 응답 형식이 올바르지 않습니다.");
            if (rows.isEmpty()) break;

            LocalDate oldest = null;
            for (JsonNode row : rows) {
                LocalDate date = rowDate(row, domestic);
                if (date == null) continue;
                if (oldest == null || date.isBefore(oldest)) oldest = date;
                if (date.isBefore(from) || date.isAfter(cursor)) continue;
                Price price = parsePrice(row, domestic, date);
                if (price != null) daily.putIfAbsent(date, price);
            }
            if (oldest == null) throw new IllegalStateException("한국투자증권 일별 시세에 유효한 거래일이 없습니다.");
            if (!oldest.isAfter(from)) break;
            LocalDate next = oldest.minusDays(1);
            if (!next.isBefore(cursor)) {
                throw new IllegalStateException("한국투자증권 과거 시세의 다음 페이지를 확인하지 못했습니다.");
            }
            cursor = next;
        }
        return new History(symbol, currency, from.toString(), to.toString(), SOURCE, List.copyOf(daily.values()));
    }

    static LocalDate rowDate(JsonNode row, boolean domestic) {
        String date = row.path(domestic ? "stck_bsop_date" : "xymd").asText("");
        if (!date.matches("\\d{8}")) return null;
        try { return LocalDate.parse(date, KIS_DATE); }
        catch (DateTimeParseException ex) { return null; }
    }

    static Price parsePrice(JsonNode row, boolean domestic, LocalDate date) {
        Double close = quoteNumber(row.path(domestic ? "stck_clpr" : "clos"), false);
        if (close == null) return null;
        Double open = quoteNumber(row.path(domestic ? "stck_oprc" : "open"), false);
        Double high = quoteNumber(row.path(domestic ? "stck_hgpr" : "high"), false);
        Double low = quoteNumber(row.path(domestic ? "stck_lwpr" : "low"), false);
        if (open == null || high == null || low == null || high < Math.max(open, close)
                || low > Math.min(open, close)) open = high = low = null;
        return new Price(date.toString(), close, open, high, low,
                quoteNumber(row.path(domestic ? "acml_vol" : "tvol"), true));
    }

    private static Double quoteNumber(JsonNode node, boolean allowZero) {
        if (!node.isNumber() && !node.isTextual()) return null;
        try {
            double value = Double.parseDouble(node.asText().trim());
            return Double.isFinite(value) && (allowZero ? value >= 0 : value > 0) ? value : null;
        } catch (NumberFormatException ex) { return null; }
    }
}

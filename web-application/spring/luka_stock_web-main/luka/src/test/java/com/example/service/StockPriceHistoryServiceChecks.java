package com.example.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.ObjectNode;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Run this main for fixtures; --live additionally calls only KIS market-data endpoints. */
public class StockPriceHistoryServiceChecks {
    private static final ObjectMapper JSON = new ObjectMapper();
    private static final LocalDate TODAY = LocalDate.of(2026, 11, 3);
    private static final Clock CLOCK = Clock.fixed(Instant.parse("2026-11-03T00:00:00Z"), ZoneId.of("UTC"));

    public static void main(String[] args) {
        parsingChecks();
        paginationChecks(true);
        paginationChecks(false);
        failureChecks();
        validationChecks();
        System.out.println("KIS history parsing, pagination, date filtering, OHLC, caching and failure checks passed.");
        if (List.of(args).contains("--live")) liveChecks();
        if (List.of(args).contains("--live-full")) fullHistoryChecks();
    }

    private static void parsingChecks() {
        LocalDate date = LocalDate.of(2026, 11, 2);
        ObjectNode row = candle(false, date, 21);
        var parsed = StockPriceHistoryService.parsePrice(row, false, date);
        require(parsed.close() == 21 && parsed.open() == 20 && parsed.high() == 22 && parsed.low() == 19, "preserve KIS decimal strings as OHLC");
        require(parsed.volume() == 0, "zero volume remains valid");
        row.put("high", "19");
        parsed = StockPriceHistoryService.parsePrice(row, false, date);
        require(parsed.open() == null && parsed.high() == null && parsed.low() == null, "invalid candle ranges never fabricated");
        require(parsed.close() == 21, "invalid OHLC retains independently valid close");
        for (String invalid : new String[]{"", "NaN", "Infinity", "0", "-1", "null"}) {
            row.put("clos", invalid);
            require(StockPriceHistoryService.parsePrice(row, false, date) == null, "reject invalid close: " + invalid);
        }
        row.put("xymd", "20260230");
        require(StockPriceHistoryService.rowDate(row, false) == null, "reject impossible exchange date");
        row.put("xymd", "20261102");
        require(date.equals(StockPriceHistoryService.rowDate(row, false)), "use provider exchange date without UTC shifting");
    }

    private static void paginationChecks(boolean domestic) {
        FixtureClient client = new FixtureClient(domestic);
        StockPriceHistoryService service = new StockPriceHistoryService(client, CLOCK);
        LocalDate from = TODAY.minusDays(249);
        var result = service.history(domestic ? "005930.KS" : "NYSE:TSM", domestic ? "DOMESTIC" : "OVERSEAS", from);
        require(result.prices().size() == 250, "all pages returned, including more than 100 rows");
        require(result.prices().get(0).date().equals(from.toString()), "inclusive requested start");
        require(result.prices().get(249).date().equals(TODAY.toString()), "inclusive requested end");
        require(result.currency().equals(domestic ? "KRW" : "USD"), "market currency retained");
        require(result.source().contains("한국투자증권") && result.source().contains("수정주가"), "truthful provider and adjustment labels");
        require(client.requests.size() == 3, "fetch successive 100-row pages");
        for (int i = 0; i < result.prices().size(); i++) {
            require(result.prices().get(i).date().equals(from.plusDays(i).toString()), "sorted, deduplicated, gap-free result");
        }
        for (Map<String, String> params : client.requests) {
            require(params.get(domestic ? "FID_ORG_ADJ_PRC" : "MODP").equals(domestic ? "0" : "1"), "request adjusted prices");
            require(params.get(domestic ? "FID_PERIOD_DIV_CODE" : "GUBN").equals(domestic ? "D" : "0"), "request daily candles");
            require(params.get(domestic ? "FID_INPUT_ISCD" : "SYMB").equals(domestic ? "005930" : "TSM"), "provider symbol normalization");
            if (!domestic) require(params.get("EXCD").equals("NYS"), "preserve explicit overseas exchange");
        }
        require(result == service.history(domestic ? "005930.KS" : "NYSE:TSM", domestic ? "DOMESTIC" : "OVERSEAS", from), "same requested window uses cache");
        require(client.requests.size() == 3, "cached chart does not refetch");
        var shorter = service.history(domestic ? "005930" : "NYSE:TSM", domestic ? "DOMESTIC" : "OVERSEAS", TODAY.minusDays(3));
        require(shorter.prices().size() == 4, "different requested start has isolated cache and filters extra provider rows");

        // A short provider page is not proof of reaching the beginning of the listing.
        var sparse = new KisApiClient() {
            int calls;
            @Override public JsonNode get(String path, String trId, Map<String, String> params) {
                ObjectNode root = JSON.createObjectNode();
                ArrayNode rows = root.putArray("output2");
                if (calls++ < 2) rows.add(candle(true, TODAY.minusDays(calls), 100));
                return root;
            }
        };
        var sparseHistory = new StockPriceHistoryService(sparse, CLOCK).history("005930", "DOMESTIC", TODAY.minusDays(10));
        require(sparseHistory.prices().size() == 2 && sparse.calls == 3, "short pages continue until explicit empty result");
    }

    private static void failureChecks() {
        KisApiClient stuck = new KisApiClient() {
            @Override public JsonNode get(String path, String trId, Map<String, String> params) {
                ObjectNode root = JSON.createObjectNode();
                root.putArray("output2").add(candle(true, TODAY, 100));
                return root;
            }
        };
        expectState(() -> new StockPriceHistoryService(stuck, CLOCK).history("005930", "DOMESTIC", TODAY.minusYears(1)), "repeated pages must fail instead of silently returning partial data");
        KisApiClient malformed = new KisApiClient() {
            @Override public JsonNode get(String path, String trId, Map<String, String> params) { return JSON.createObjectNode(); }
        };
        expectState(() -> new StockPriceHistoryService(malformed, CLOCK).history("005930", "DOMESTIC", TODAY.minusDays(1)), "malformed API response");
        KisApiClient failedPage = new KisApiClient() {
            int calls;
            @Override public JsonNode get(String path, String trId, Map<String, String> params) {
                if (calls++ > 0) throw new IllegalStateException("fixture network failure");
                ObjectNode root = JSON.createObjectNode();
                root.putArray("output2").add(candle(true, TODAY, 100));
                return root;
            }
        };
        expectState(() -> new StockPriceHistoryService(failedPage, CLOCK).history("005930", "DOMESTIC", TODAY.minusDays(1)), "failed subsequent pages must fail the entire response");
    }

    private static void validationChecks() {
        KisApiClient offline = new KisApiClient() {
            @Override public JsonNode get(String path, String trId, Map<String, String> params) { throw new AssertionError("Invalid input must not make a network request"); }
        };
        var service = new StockPriceHistoryService(offline, CLOCK);
        for (String invalid : new String[]{"../TSM", "https://example.com", "TSM?x=1", "", "INVALID:TSM"}) {
            expectArgument(() -> service.history(invalid, "OVERSEAS", TODAY.minusDays(1)), "invalid symbol: " + invalid);
        }
        expectArgument(() -> service.history("TSM", "DOMESTIC", TODAY), "domestic numeric code required");
        expectArgument(() -> service.history("TSM", "INVALID", TODAY), "market validation");
        for (LocalDate invalid : new LocalDate[]{null, TODAY.plusDays(1), LocalDate.of(1899, 12, 31)}) {
            expectArgument(() -> service.history("TSM", "OVERSEAS", invalid), "invalid start date");
        }
    }

    private static class FixtureClient extends KisApiClient {
        final boolean domestic;
        final List<Map<String, String>> requests = new ArrayList<>();
        FixtureClient(boolean domestic) { this.domestic = domestic; }
        @Override public JsonNode get(String path, String trId, Map<String, String> params) {
            ObjectNode root = JSON.createObjectNode();
            if (path.endsWith("/price-detail")) {
                root.putObject("output").put("last", "21.50").put("curr", "USD");
                return root;
            }
            require(trId.equals(domestic ? "FHKST03010100" : "HHDFS76240000"), "correct KIS transaction ID");
            requests.add(Map.copyOf(params));
            LocalDate cursor = LocalDate.parse(params.get(domestic ? "FID_INPUT_DATE_2" : "BYMD"), DateTimeFormatter.BASIC_ISO_DATE);
            ArrayNode rows = root.putArray("output2");
            // Include an overlap and an out-of-window future row to exercise filtering.
            rows.add(candle(domestic, cursor.plusDays(1), 900));
            for (int i = 0; i < 100; i++) rows.add(candle(domestic, cursor.minusDays(i), 100 + i));
            rows.add(candle(domestic, cursor, 999));
            return root;
        }
    }

    private static ObjectNode candle(boolean domestic, LocalDate date, double close) {
        ObjectNode row = JSON.createObjectNode();
        row.put(domestic ? "stck_bsop_date" : "xymd", date.format(DateTimeFormatter.BASIC_ISO_DATE));
        row.put(domestic ? "stck_clpr" : "clos", Double.toString(close));
        row.put(domestic ? "stck_oprc" : "open", Double.toString(close - 1));
        row.put(domestic ? "stck_hgpr" : "high", Double.toString(close + 1));
        row.put(domestic ? "stck_lwpr" : "low", Double.toString(close - 2));
        row.put(domestic ? "acml_vol" : "tvol", "0");
        return row;
    }

    private static void liveChecks() {
        var live = new StockPriceHistoryService();
        LocalDate from = LocalDate.now(ZoneId.of("Asia/Seoul")).minusYears(1);
        for (String symbol : new String[]{"005930", "277810", "NYSE:TSM", "NASDAQ:FSLR"}) {
            var history = live.history(symbol, symbol.matches("\\d{6}") ? "DOMESTIC" : "OVERSEAS", from);
            require(history.prices().size() > 100, "live pagination includes a year: " + symbol);
            require(LocalDate.parse(history.prices().get(0).date()).isBefore(from.plusDays(15)), "oldest requested trading days included");
            require(history.prices().stream().anyMatch(p -> p.open() != null && p.volume() != null), "live actual OHLC and volume");
            for (int i = 1; i < history.prices().size(); i++) {
                require(history.prices().get(i - 1).date().compareTo(history.prices().get(i).date()) < 0, "live dates unique and ascending");
            }
            var last = history.prices().get(history.prices().size() - 1);
            System.out.println(history.symbol() + " " + history.currency() + ": " + history.prices().size()
                    + " KIS daily candles, latest " + last.date() + " close=" + last.close());
        }
    }

    private static void fullHistoryChecks() {
        var live = new StockPriceHistoryService();
        LocalDate from = LocalDate.of(1970, 1, 2);
        for (String symbol : new String[]{"005930", "277810", "NYSE:TSM", "NASDAQ:AAPL", "NYSE:IONQ", "NASDAQ:FSLR"}) {
            var history = live.history(symbol, symbol.matches("\\d{6}") ? "DOMESTIC" : "OVERSEAS", from);
            require(history.prices().size() > 500, "live full history has multiple years: " + symbol);
            for (int i = 1; i < history.prices().size(); i++) {
                require(history.prices().get(i - 1).date().compareTo(history.prices().get(i).date()) < 0, "full-history dates unique and ascending");
            }
            var first = history.prices().get(0);
            var last = history.prices().get(history.prices().size() - 1);
            System.out.println(history.symbol() + " " + history.currency() + ": " + history.prices().size()
                    + " full-history KIS daily candles, " + first.date() + " through " + last.date() + ", latest close=" + last.close());
        }
    }

    private static void expectArgument(Runnable task, String message) {
        try { task.run(); throw new AssertionError(message); } catch (IllegalArgumentException expected) { }
    }
    private static void expectState(Runnable task, String message) {
        try { task.run(); throw new AssertionError(message); } catch (IllegalStateException expected) { }
    }
    private static void require(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
}

package com.example.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.math.BigDecimal;

public class StockCurrentPriceChecks {
    public static void main(String[] args) throws Exception {
        var mapper = new ObjectMapper();
        var retrieved = java.time.Instant.parse("2026-11-04T01:23:45Z");
        var quote = StockCurrentPriceService.parse(mapper.readTree("{\"last\":\"31.2500\"}"), "IONQ", "USD", "OVERSEAS", retrieved);
        if (quote.price().compareTo(new BigDecimal("31.25")) != 0 || !quote.asOf().equals(retrieved.toString())
                || !quote.source().contains("체결시각 미제공")) throw new AssertionError("KIS current-price value/retrieval semantics changed");
        var domestic = StockCurrentPriceService.parse(mapper.readTree("{\"stck_prpr\":\"55000\"}"), "005930", "KRW", "DOMESTIC", retrieved);
        if (domestic.price().intValueExact() != 55000) throw new AssertionError("Domestic price field not parsed");
        var fx = StockCurrentPriceService.exchangeRateQuote(new StockCurrentPriceService.Quote("USD/KRW", new BigDecimal("1451.75"), "KRW", retrieved.toString(), "fixture"));
        if (fx.price().compareTo(new BigDecimal("1451.75")) != 0 || !fx.source().contains("적용환율")) throw new AssertionError("FX direction/type changed");
        try { StockCurrentPriceService.exchangeRateQuote(quote); throw new AssertionError("Accepted the wrong target currency"); } catch (IllegalStateException expected) { }
        try { StockCurrentPriceService.exchangeRateQuote(null); throw new AssertionError("Accepted missing FX"); } catch (IllegalStateException expected) { }
        for (String price : new String[]{"", "0", "-1", "NaN", "1E10000"}) {
            try { StockCurrentPriceService.parse(mapper.createObjectNode().put("last", price), "IONQ", "USD", "OVERSEAS", retrieved); throw new AssertionError("Accepted invalid price"); }
            catch (IllegalStateException expected) { }
        }
        checkKisRoutingAndCache();
        checkSharedDetailExpiry();
        var service = new StockCurrentPriceService(null);
        try { service.latest("../../../x", "", "OVERSEAS"); throw new AssertionError("Accepted unsafe symbol"); } catch (IllegalArgumentException expected) { }
        checkHoldingCurrencyConversion();
        checkSavedHoldingConversion();
        System.out.println("CHECK_CURRENT_PRICE_OK");
        if (args.length > 0 && (args[0].equals("live") || args[0].equals("--live"))) {
            var liveFx = service.usdKrw();
            if (liveFx != service.usdKrw()) throw new AssertionError("FX cache not reused");
            System.out.println("CHECK_LIVE_FX " + liveFx.symbol() + " " + liveFx.currency() + " " + liveFx.price() + " " + liveFx.asOf());
            for (String[] stock : new String[][]{{"아이온큐", "OVERSEAS"}, {"레인보우로보틱스", "DOMESTIC"}}) {
                var live = service.latest("", stock[0], stock[1]);
                System.out.println("CHECK_LIVE " + live.symbol() + " " + live.currency() + " " + live.price() + " " + live.asOf());
            }
        }
    }

    private static void checkKisRoutingAndCache() throws Exception {
        var calls = new java.util.ArrayList<String>();
        var mapper = new ObjectMapper();
        KisApiClient client = new KisApiClient() {
            @Override public com.fasterxml.jackson.databind.JsonNode get(String path, String tr, java.util.Map<String,String> params) {
                calls.add(path + ":" + params);
                var output = mapper.createObjectNode();
                if (path.endsWith("inquire-price")) {
                    if (!"005930".equals(params.get("FID_INPUT_ISCD")) || !"FHKST01010100".equals(tr)) throw new AssertionError("KIS domestic mapping");
                    output.put("stck_prpr", "55000");
                } else if (("NYS".equals(params.get("EXCD")) && "IONQ".equals(params.get("SYMB")))
                        || ("NAS".equals(params.get("EXCD")) && "AAPL".equals(params.get("SYMB")))) {
                    output.put("last", "31.25").put("curr", "USD").put("t_rate", "1451.75");
                }
                return mapper.createObjectNode().set("output", output);
            }
        };
        var prices = new StockCurrentPriceService(null, client);
        var quote = prices.latest("IONQ", "", "OVERSEAS");
        if (calls.size() != 2 || !calls.get(1).contains("EXCD=NYS")) throw new AssertionError("US exchange discovery");
        if (prices.latest("IONQ", "", "OVERSEAS") != quote || calls.size() != 2) throw new AssertionError("Quote cache");
        var domestic = prices.latest("005930.KS", "", "DOMESTIC");
        if (!"005930".equals(domestic.symbol()) || !"KRW".equals(domestic.currency())) throw new AssertionError("Domestic aliases");
        var fx = prices.usdKrw();
        if (fx.price().compareTo(new BigDecimal("1451.75")) != 0 || prices.usdKrw() != fx) throw new AssertionError("KIS FX and cache");
        if (!"NYS:BRK/B".equals(KisMarketData.normalizeSymbol("NYSE:BRK-B", "OVERSEAS"))) throw new AssertionError("Class-share ticker");
        reject(() -> prices.latest("NASDAQ:IONQ", "", "OVERSEAS"), "Explicit wrong exchange should not fallback");
        reject(() -> prices.latest("005930", "", "UNKNOWN"), "Invalid market");
    }

    private static void checkSharedDetailExpiry() {
        var time = new java.util.concurrent.atomic.AtomicReference<>(java.time.Instant.parse("2026-11-04T00:00:00Z"));
        java.time.Clock clock = new java.time.Clock() {
            @Override public java.time.ZoneId getZone() { return java.time.ZoneOffset.UTC; }
            @Override public java.time.Clock withZone(java.time.ZoneId zone) { return this; }
            @Override public java.time.Instant instant() { return time.get(); }
        };
        var calls = new java.util.concurrent.atomic.AtomicInteger();
        var mapper = new ObjectMapper();
        KisApiClient client = new KisApiClient() {
            @Override public com.fasterxml.jackson.databind.JsonNode get(String path, String tr, java.util.Map<String,String> params) {
                int count = calls.incrementAndGet();
                return mapper.createObjectNode().set("output", mapper.createObjectNode()
                        .put("last", 100 + count).put("curr", "USD").put("t_rate", "1451.75"));
            }
        };
        var prices = new StockCurrentPriceService(null, client, clock);
        var fx = prices.usdKrw();
        time.set(time.get().plusSeconds(59));
        var old = prices.latest("AAPL", "", "OVERSEAS");
        if (calls.get() != 1 || !old.asOf().equals(fx.asOf())) throw new AssertionError("Price and retrieval time must share the same detail snapshot");
        time.set(time.get().plusSeconds(2));
        var fresh = prices.latest("AAPL", "", "OVERSEAS");
        if (calls.get() != 2 || fresh.price().compareTo(old.price()) <= 0 || !fresh.asOf().equals(time.get().toString()))
            throw new AssertionError("Reusing a cached detail must not extend its 60-second lifetime");
    }

    private static class FixturePrices extends StockCurrentPriceService {
        final Quote nativeQuote = new Quote("IONQ", new BigDecimal("31.25"), "USD", "2026-11-04T00:00:00Z", "fixture");
        Quote fx = new Quote("USD/KRW", new BigDecimal("1451.75"), "KRW", "2026-11-04T01:23:45Z", "fixture");
        int fxCalls;
        boolean failFx;
        FixturePrices() { super(null); }
        @Override public Quote latest(String symbol, String name, String market) { return nativeQuote; }
        @Override public Quote usdKrw() {
            fxCalls++;
            if (failFx) throw new IllegalStateException("fixture: FX unavailable");
            return fx;
        }
    }

    private static void checkHoldingCurrencyConversion() {
        var prices = new FixturePrices();
        var converted = prices.latest("IONQ", "아이온큐", "OVERSEAS", "KRW");
        if (converted.price().compareTo(new BigDecimal("45367.1875")) != 0 || !converted.currency().equals("KRW"))
            throw new AssertionError("USD price must use live USD/KRW, without whole-won rounding");
        if (!converted.symbol().equals("IONQ") || !converted.asOf().equals(prices.nativeQuote.asOf())
                || !converted.source().contains("1451.75") || !converted.source().contains(prices.fx.asOf()))
            throw new AssertionError("Conversion must retain stock identity/time and disclose FX time");
        if (prices.latest("IONQ", "", "OVERSEAS", "USD") != prices.nativeQuote
                || prices.latest("IONQ", "", "OVERSEAS", null) != prices.nativeQuote || prices.fxCalls != 1
                || prices.nativeQuote.price().compareTo(new BigDecimal("31.25")) != 0)
            throw new AssertionError("KRW conversion must not mutate native/cached USD quote or fetch unnecessary FX");
        reject(() -> prices.latest("IONQ", "", "OVERSEAS", "JPY"), "Unsupported conversion must remain unavailable");
        if (prices.fxCalls != 1) throw new AssertionError("Unsupported currency must not fetch USD/KRW");
        for (var invalid : new StockCurrentPriceService.Quote[]{null,
                new StockCurrentPriceService.Quote("USD/KRW", BigDecimal.ZERO, "KRW", "2026-11-04T01:23:45Z", "fixture"),
                new StockCurrentPriceService.Quote("USD/KRW", new BigDecimal("-1400"), "KRW", "2026-11-04T01:23:45Z", "fixture"),
                new StockCurrentPriceService.Quote("USD/KRW", new BigDecimal("1E10000"), "KRW", "2026-11-04T01:23:45Z", "fixture"),
                new StockCurrentPriceService.Quote("USD/KRW", new BigDecimal("1400"), "USD", "2026-11-04T01:23:45Z", "fixture"),
                new StockCurrentPriceService.Quote("USD/KRW", new BigDecimal("1400"), "KRW", "invalid", "fixture")}) {
            prices.fx = invalid;
            reject(() -> prices.latest("IONQ", "", "OVERSEAS", "KRW"), "Invalid FX must not yield a converted quote");
        }
        prices.failFx = true;
        reject(() -> prices.latest("IONQ", "", "OVERSEAS", "KRW"), "FX failure must remain unavailable");
    }

    private static void checkSavedHoldingConversion() throws Exception {
        var repository = new com.example.repository.StockAccountRepository(null) {
            @Override public long upsertAccount(com.example.api.StockHoldingRequest row) { return 1L; }
            @Override public long upsertHolding(long accountId, com.example.api.StockHoldingRequest row) { return 2L; }
        };
        var service = new StockAccountService(repository);
        var prices = new FixturePrices();
        var field = StockAccountService.class.getDeclaredField("currentPrices");field.setAccessible(true);field.set(service, prices);
        var row = new com.example.api.StockHoldingRequest();
        row.setBrokerName("fixture");row.setStockName("아이온큐");row.setMarketScope("OVERSEAS");row.setCurrencyCode("KRW");
        row.setQuantity(new BigDecimal("3"));row.setAvgBuyPrice(new BigDecimal("41000.5"));row.setExchangeRate(BigDecimal.ONE);
        service.save(row);
        if (row.getCurrentPrice().compareTo(new BigDecimal("45367.1875")) != 0
                || row.getAvgBuyPrice().compareTo(new BigDecimal("41000.5")) != 0 || row.getExchangeRate().compareTo(BigDecimal.ONE) != 0
                || !row.getCurrencyCode().equals("KRW")) throw new AssertionError("Saving must convert the current quote while preserving entered cost/currency/FX");
        prices.failFx = true;service.save(row);
        if (row.getCurrentPrice() != null || row.getAvgBuyPrice().compareTo(new BigDecimal("41000.5")) != 0 || row.getExchangeRate().compareTo(BigDecimal.ONE) != 0)
            throw new AssertionError("FX failure must save unknown current price without rewriting acquisition data");
    }

    private static void reject(Runnable action, String message) {
        try { action.run(); } catch (IllegalArgumentException | IllegalStateException expected) { return; }
        throw new AssertionError(message);
    }
}

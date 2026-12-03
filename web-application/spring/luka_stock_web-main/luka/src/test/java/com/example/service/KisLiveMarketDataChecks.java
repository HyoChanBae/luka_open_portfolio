package com.example.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.Map;

/** Explicit opt-in integration checks. Only public market-data GETs and authentication are used. */
public class KisLiveMarketDataChecks {
    public static void main(String[] args) throws Exception {
        if (args.length != 1 || !"--live".equals(args[0])) {
            throw new IllegalArgumentException("Pass --live to use the configured KIS credentials for read-only market data.");
        }
        var client = KisApiClient.shared();
        var quotes = new StockCurrentPriceService(null, client);
        var histories = new StockPriceHistoryService(client);
        var mapper = new ObjectMapper();
        LocalDate today = LocalDate.now(ZoneId.of("Asia/Seoul"));
        Files.createDirectories(Path.of("target"));
        for (String[] item : new String[][] {{"005930", "DOMESTIC", "J"}, {"277810", "DOMESTIC", "J"},
                {"TSM", "OVERSEAS", "NYS"}, {"FSLR", "OVERSEAS", "NAS"}, {"IONQ", "OVERSEAS", "NYS"},
                {"AAPL", "OVERSEAS", "NAS"}, {"SPY", "OVERSEAS", "AMS"}, {"BRK-B", "OVERSEAS", "NYS"}}) {
            String symbol = item[0], market = item[1];
            var quote = quotes.latest(symbol, "", market);
            var history = histories.history(symbol, market, today.minusYears(1));
            require(quote.price().signum() > 0 && history.prices().size() > 200, "price/history unavailable: " + symbol);
            require(history.currency().equals(quote.currency()), "currency mismatch: " + symbol);
            LocalDate previous = null;
            for (var candle : history.prices()) {
                LocalDate day = LocalDate.parse(candle.date());
                require(previous == null || day.isAfter(previous), "duplicate/unsorted candle: " + symbol);
                require(!day.isBefore(today.minusYears(1)) && !day.isAfter(today), "date outside requested range");
                require(candle.open() != null && candle.high() >= Math.max(candle.open(), candle.close())
                        && candle.low() <= Math.min(candle.open(), candle.close()) && candle.volume() != null
                        && candle.volume() >= 0, "invalid OHLCV: " + symbol + " " + day);
                previous = day;
            }
            var latest = history.prices().get(history.prices().size() - 1);
            require(!LocalDate.parse(latest.date()).isBefore(today.minusDays(7)), "stale daily data: " + symbol);
            // Read current quote independently. If unchanged across the request window, the current
            // daily candle must agree; allow a 1% movement if the market was trading during the calls.
            var raw = "DOMESTIC".equals(market)
                    ? client.get("/uapi/domestic-stock/v1/quotations/inquire-price", "FHKST01010100",
                        Map.of("FID_COND_MRKT_DIV_CODE", "J", "FID_INPUT_ISCD", symbol))
                    : client.get("/uapi/overseas-price/v1/quotations/price-detail", "HHDFS76200200",
                        Map.of("AUTH", "", "EXCD", item[2], "SYMB", quote.symbol()));
            var direct = KisMarketData.positive(raw.path("output").path("DOMESTIC".equals(market) ? "stck_prpr" : "last"));
            require(direct != null, "direct KIS quote missing");
            double deviation = Math.abs(latest.close() / quote.price().doubleValue() - 1);
            require(deviation < 0.01, "latest chart/current quote diverged: " + symbol);
            require(Math.abs(direct.doubleValue() / quote.price().doubleValue() - 1) < 0.01, "direct quote mismatch");
            require(quotes.latest(symbol, "", market) == quote, "current-price cache miss");
            require(histories.history(symbol, market, today.minusYears(1)) == history, "history cache miss");
            mapper.writeValue(Path.of("target", "kis-live-history-" + symbol + ".json").toFile(), history);
            mapper.writeValue(Path.of("target", "kis-live-quote-" + symbol + ".json").toFile(), quote);
            System.out.printf("PASS %s %s current=%s direct=%s daily=%s (%s), candles=%d%n", symbol,
                    quote.currency(), quote.price().toPlainString(), direct.toPlainString(), latest.close(), latest.date(), history.prices().size());
        }
        var fx = quotes.usdKrw();
        var usd = quotes.latest("IONQ", "", "OVERSEAS");
        var won = quotes.latest("IONQ", "", "OVERSEAS", "KRW");
        require(won.price().compareTo(usd.price().multiply(fx.price())) == 0, "FX conversion precision");
        require(fx.price().compareTo(new BigDecimal("500")) > 0 && fx.price().compareTo(new BigDecimal("5000")) < 0,
                "unexpected USD/KRW magnitude");
        mapper.writeValue(Path.of("target", "kis-live-fx.json").toFile(), fx);
        System.out.println("PASS KIS USD/KRW applied rate=" + fx.price() + ", USD→KRW conversion=" + won.price());
    }

    private static void require(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
}

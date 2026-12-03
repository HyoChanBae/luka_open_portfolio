package com.example.service;

import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;

/** Offline transport checks; every credential and token here is a synthetic fixture. */
public class KisApiClientChecks {
    private static final Clock CLOCK = Clock.fixed(Instant.parse("2026-11-12T00:00:00Z"), ZoneOffset.UTC);
    private static final String URL = "/uapi/domestic-stock/v1/quotations/inquire-price";
    private static final String TR = "FHKST01010100";
    private static final String QUOTE = "{\"rt_cd\":\"0\",\"output\":{\"stck_prpr\":\"123000\"}}";
    private static final String TOKEN = "{\"access_token\":\"fixture-access-token\",\"access_token_token_expired\":\"2026-11-13 09:00:00\"}";

    public static void main(String[] args) throws Exception {
        Path root = Path.of("target", "kis-client-checks").toAbsolutePath();
        Files.createDirectories(root);
        Path config = config(root);
        Path cache = Files.createTempDirectory(root, "cache-");
        AtomicInteger auth = new AtomicInteger(), quotes = new AtomicInteger();
        KisApiClient.Transport transport = request -> {
            require("openapi.koreainvestment.com".equals(request.uri().getHost()), "trusted server");
            if (request.uri().getPath().equals("/oauth2/tokenP")) {
                require("POST".equals(request.method()), "token method");
                auth.incrementAndGet();
                return new KisApiClient.Response(200, TOKEN);
            }
            require("GET".equals(request.method()), "read-only market data");
            require("Bearer fixture-access-token".equals(request.headers().firstValue("authorization").orElse("")), "bearer header");
            require("fixture-key".equals(request.headers().firstValue("appkey").orElse("")), "application key header");
            require("fixture-secret".equals(request.headers().firstValue("appsecret").orElse("")), "application secret header");
            require(TR.equals(request.headers().firstValue("tr_id").orElse("")), "transaction header");
            require(request.uri().getRawQuery().contains("FID_INPUT_ISCD=005930"), "query encoding");
            quotes.incrementAndGet();
            return new KisApiClient.Response(200, QUOTE);
        };
        KisApiClient client = new KisApiClient(CLOCK, transport, config, cache);
        require(auth.get() == 0, "lazy authentication");
        for (int i = 0; i < 2; i++) require("123000".equals(client.get(URL, TR, params()).at("/output/stck_prpr").asText()), "quote response");
        require(auth.get() == 1 && quotes.get() == 2, "in-memory token reuse");
        new KisApiClient(CLOCK, transport, config, cache).get(URL, TR, params());
        require(auth.get() == 1, "restart cache reuse");

        for (String path : new String[]{"https://example.org/", "/uapi/domestic-stock/v1/trading/order-cash", URL + "?other=true", URL + "/../trading"}) {
            try { client.get(path, TR, params()); throw new AssertionError("unsafe path accepted"); }
            catch (IllegalArgumentException expected) { }
        }
        require(quotes.get() == 3, "rejected paths do not send requests");

        Path legacyConfig = config(root);
        Files.writeString(legacyConfig.resolve("KIS20261112_prod"), "token: fixture-access-token\nvalid-date: 2026-11-12 10:00:00\n");
        // This wrong-environment token must never be reused.
        Files.writeString(legacyConfig.resolve("KIS20261112_vps"), "token: wrong-paper-token\nvalid-date: 2026-11-13 10:00:00\n");
        new KisApiClient(CLOCK, transport, legacyConfig, Files.createTempDirectory(root, "legacy-cache-")).get(URL, TR, params());
        require(auth.get() == 1, "official cache uses Seoul expiry and production environment");

        Path elapsedConfig = config(root);
        Files.writeString(elapsedConfig.resolve("KIS20261112_prod"), "token: fixture-expired-token\nvalid-date: 2026-11-12 08:30:00\n");
        new KisApiClient(CLOCK, transport, elapsedConfig, Files.createTempDirectory(root, "elapsed-cache-")).get(URL, TR, params());
        require(auth.get() == 2, "already expired Seoul cache must not be interpreted as UTC");

        AtomicInteger renewal = new AtomicInteger();
        KisApiClient expired = new KisApiClient(CLOCK, request -> {
            if (request.uri().getPath().equals("/oauth2/tokenP")) {
                renewal.incrementAndGet();
                return new KisApiClient.Response(200, TOKEN);
            }
            if (renewal.get() == 0) return new KisApiClient.Response(500, "{\"rt_cd\":\"1\",\"msg_cd\":\"EGW00123\"}");
            return new KisApiClient.Response(200, QUOTE);
        }, legacyConfig, Files.createTempDirectory(root, "renew-cache-"));
        require("123000".equals(expired.get(URL, TR, params()).at("/output/stck_prpr").asText()), "expired broker token retries once");
        require(renewal.get() == 1, "single renewal");

        AtomicInteger limitedCalls = new AtomicInteger();
        KisApiClient limited = new KisApiClient(CLOCK, request -> limitedCalls.incrementAndGet() == 1
                ? new KisApiClient.Response(500, "{\"rt_cd\":\"1\",\"msg_cd\":\"EGW00201\"}")
                : new KisApiClient.Response(200, QUOTE), legacyConfig, Files.createTempDirectory(root, "rate-cache-"));
        limited.get(URL, TR, params());
        require(limitedCalls.get() == 2, "rate limit retry");

        KisApiClient failed = new KisApiClient(CLOCK, request -> new KisApiClient.Response(500,
                "{\"rt_cd\":\"1\",\"msg_cd\":\"ERROR01\",\"msg1\":\"sensitive-response\"}"), legacyConfig, cache.resolve("failure"));
        try { failed.get(URL, TR, params()); throw new AssertionError("API business error accepted"); }
        catch (IllegalStateException expected) {
            require(expected.getMessage().contains("ERROR01"), "safe diagnostic code");
            require(!expected.getMessage().contains("sensitive-response") && expected.getCause() == null, "response secrets not exposed");
        }

        Path badConfig = config(root);
        Files.writeString(badConfig.resolve("kis_devlp.yaml"), "my_app: \"sensitive-config\nmy_sec: broken\n");
        KisApiClient malformed = new KisApiClient(CLOCK, transport, badConfig, cache.resolve("malformed"));
        try { malformed.get(URL, TR, params()); throw new AssertionError("broken config accepted"); }
        catch (IllegalStateException expected) {
            require(!expected.getMessage().contains("sensitive-config") && expected.getCause() == null, "YAML error redaction");
        }
        Files.writeString(badConfig.resolve("kis_devlp.yaml"), "my_app: fixture-key\nmy_sec: fixture-secret\nprod: https://example.org\n");
        try { malformed.get(URL, TR, params()); throw new AssertionError("untrusted host accepted"); }
        catch (IllegalStateException expected) { require(expected.getMessage().contains("prod"), "fixed official host"); }
        Files.writeString(badConfig.resolve("kis_devlp.yaml"), "my_app: fixture-key\nmy_sec: \"sensitive-config\\nheader\"\n");
        try { malformed.get(URL, TR, params()); throw new AssertionError("invalid header accepted"); }
        catch (IllegalStateException expected) { require(!expected.getMessage().contains("sensitive-config"), "header errors do not expose config"); }
        System.out.println("KIS authentication, cache, Seoul token expiry, request headers, rate retries, URL restrictions and error redaction checks passed.");
    }

    private static Path config(Path root) throws Exception {
        Path path = Files.createTempDirectory(root, "config-");
        Files.writeString(path.resolve("kis_devlp.yaml"), "my_app: \"fixture-key\" # comment\nmy_sec: 'fixture-secret'\nprod: \"https://openapi.koreainvestment.com:9443\"\n");
        return path;
    }
    private static Map<String, String> params() { return Map.of("FID_COND_MRKT_DIV_CODE", "J", "FID_INPUT_ISCD", "005930"); }
    private static void require(boolean condition, String message) { if (!condition) throw new AssertionError(message); }
}

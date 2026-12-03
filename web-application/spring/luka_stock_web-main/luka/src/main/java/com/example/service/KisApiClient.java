package com.example.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Service;
import org.yaml.snakeyaml.LoaderOptions;
import org.yaml.snakeyaml.Yaml;
import org.yaml.snakeyaml.constructor.SafeConstructor;

import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.attribute.PosixFilePermissions;
import java.security.MessageDigest;
import java.time.Clock;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.Comparator;
import java.util.Date;
import java.util.HexFormat;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

/** Read-only KIS market data transport. Credentials are read lazily and never logged. */
@Service
public class KisApiClient {
    private static final String BASE_URL = "https://openapi.koreainvestment.com:9443";
    private static final ZoneId SEOUL = ZoneId.of("Asia/Seoul");
    private static final DateTimeFormatter TOKEN_DATE = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm:ss");
    private static final ObjectMapper JSON = new ObjectMapper();
    private static final State SHARED_STATE = new State();
    private static final Set<String> TOKEN_ERRORS = Set.of("EGW00121", "EGW00123");
    private static final long REQUEST_INTERVAL_MILLIS = 120;
    private final State state;
    private final Clock clock;
    private final Transport transport;
    private final Path configDirectory;
    private final Path cacheDirectory;

    private static class SharedHolder { private static final KisApiClient CLIENT = new KisApiClient(); }
    public static KisApiClient shared() { return SharedHolder.CLIENT; }

    public KisApiClient() {
        this(SHARED_STATE, Clock.systemUTC(), defaultTransport(), defaultConfigDirectory(),
                Path.of(System.getProperty("user.dir"), "target", "kis-cache"));
    }

    KisApiClient(Clock clock, Transport transport, Path configDirectory, Path cacheDirectory) {
        this(new State(), clock, transport, configDirectory, cacheDirectory);
    }

    private KisApiClient(State state, Clock clock, Transport transport, Path configDirectory, Path cacheDirectory) {
        this.state = state;
        this.clock = clock;
        this.transport = transport;
        this.configDirectory = configDirectory;
        this.cacheDirectory = cacheDirectory;
    }

    private static Path defaultConfigDirectory() {
        String override = System.getProperty("kis.config.dir");
        if (override == null || override.isBlank()) override = System.getenv("KIS_CONFIG_DIR");
        return override == null || override.isBlank()
                ? Path.of(System.getProperty("user.home"), "KIS", "config") : Path.of(override);
    }

    @FunctionalInterface
    interface Transport { Response send(HttpRequest request) throws IOException, InterruptedException; }
    record Response(int status, String body) {}
    private static class HttpHolder {
        private static final HttpClient HTTP = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(5))
                .followRedirects(HttpClient.Redirect.NEVER).build();
    }
    private static Transport defaultTransport() {
        return request -> {
            HttpResponse<String> response = HttpHolder.HTTP.send(request, HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
            return new Response(response.statusCode(), response.body());
        };
    }

    /** Only quotation URLs are accepted; this client cannot submit orders or read account holdings. */
    public JsonNode get(String path, String trId, Map<String, String> parameters) {
        if (path == null || !path.matches("/uapi/(domestic-stock|overseas-price)/v1/quotations/[a-z0-9-]+")
                || trId == null || !trId.matches("[A-Z0-9]{8,20}")) {
            throw new IllegalArgumentException("허용되지 않은 한국투자증권 시세 요청입니다.");
        }
        String query = parameters.entrySet().stream()
                .map(entry -> encode(entry.getKey()) + "=" + encode(entry.getValue()))
                .collect(Collectors.joining("&"));
        // A shared lock also coalesces token issuance and spaces requests from concurrent chart/quote callers.
        synchronized (state) {
            Settings settings = settings();
            boolean refreshed = false;
            for (int attempt = 0; attempt < 4; attempt++) {
                Token token = accessToken(settings);
                HttpRequest request = HttpRequest.newBuilder(URI.create(BASE_URL + path + "?" + query))
                        .timeout(Duration.ofSeconds(15)).header("content-type", "application/json; charset=utf-8")
                        .header("accept", "application/json").header("authorization", "Bearer " + token.value)
                        .header("appkey", settings.appKey).header("appsecret", settings.appSecret)
                        .header("tr_id", trId).header("custtype", "P").GET().build();
                pace();
                Response response = send(request);
                JsonNode body = parse(response.body());
                String code = body.path("msg_cd").asText("");
                if (response.status() == 200 && "0".equals(body.path("rt_cd").asText())) return body;
                if (!refreshed && (response.status() == 401 || TOKEN_ERRORS.contains(code))) {
                    state.token = null;
                    state.ignoreSavedToken = true;
                    refreshed = true;
                    continue;
                }
                if (attempt < 3 && (response.status() == 429 || "EGW00201".equals(code))) {
                    pause(500L * (attempt + 1));
                    continue;
                }
                throw error("한국투자증권 시세 조회에 실패했습니다", response.status(), code);
            }
            throw new IllegalStateException("한국투자증권 시세 요청이 지연되고 있습니다. 잠시 후 다시 시도해 주세요.");
        }
    }

    private Settings settings() {
        if (state.settings != null) return state.settings;
        try {
            Map<?, ?> values = readYaml(configDirectory.resolve("kis_devlp.yaml"));
            String appKey = string(values.get("my_app"));
            String appSecret = string(values.get("my_sec"));
            String base = string(values.get("prod")).replaceAll("/+$", "");
            if (!safeHeader(appKey, 4096) || !safeHeader(appSecret, 4096) || (!base.isEmpty() && !BASE_URL.equals(base))) {
                throw new IllegalStateException("한국투자증권 설정의 my_app, my_sec 및 prod(실전 서버)를 확인해 주세요.");
            }
            state.settings = new Settings(appKey, appSecret);
            return state.settings;
        } catch (IOException | org.yaml.snakeyaml.error.YAMLException ex) {
            // Do not attach parser errors: they may contain source lines with secrets.
            throw new IllegalStateException("한국투자증권 설정 파일 kis_devlp.yaml을 읽을 수 없습니다. KIS_CONFIG_DIR를 확인해 주세요.");
        }
    }

    static Map<?, ?> readYaml(Path file) throws IOException {
        if (Files.size(file) > 64 * 1024) throw new IOException("Configuration too large");
        LoaderOptions options = new LoaderOptions();
        options.setAllowDuplicateKeys(false);
        options.setMaxAliasesForCollections(0);
        options.setCodePointLimit(64 * 1024);
        Yaml yaml = new Yaml(new SafeConstructor(options));
        Object parsed = yaml.load(Files.readString(file, StandardCharsets.UTF_8));
        if (!(parsed instanceof Map<?, ?>)) throw new IOException("Invalid configuration");
        return (Map<?, ?>) parsed;
    }

    private Token accessToken(Settings settings) {
        if (valid(state.token)) return state.token;
        if (!state.ignoreSavedToken) {
            Token saved = readSavedToken(settings);
            if (valid(saved)) return state.token = saved;
        }
        if (state.lastTokenAttempt != null && state.lastTokenAttempt.plusSeconds(60).isAfter(clock.instant())) {
            throw new IllegalStateException("한국투자증권 인증 요청 간격을 기다리는 중입니다. 1분 후 다시 시도해 주세요.");
        }
        state.lastTokenAttempt = clock.instant();
        try {
            String payload = JSON.writeValueAsString(Map.of("grant_type", "client_credentials",
                    "appkey", settings.appKey, "appsecret", settings.appSecret));
            HttpRequest request = HttpRequest.newBuilder(URI.create(BASE_URL + "/oauth2/tokenP"))
                    .timeout(Duration.ofSeconds(15)).header("content-type", "application/json; charset=utf-8")
                    .POST(HttpRequest.BodyPublishers.ofString(payload)).build();
            Response response = send(request);
            JsonNode body = parse(response.body());
            if (response.status() != 200 || body.path("access_token").asText().isBlank()) {
                throw error("한국투자증권 인증에 실패했습니다", response.status(), body.path("error_code").asText(""));
            }
            Instant expiry;
            String date = body.path("access_token_token_expired").asText("");
            if (!date.isBlank()) expiry = LocalDateTime.parse(date, TOKEN_DATE).atZone(SEOUL).toInstant();
            else expiry = clock.instant().plusSeconds(body.path("expires_in").asLong(0));
            Token token = new Token(body.path("access_token").asText(), expiry);
            if (!valid(token)) throw new IllegalStateException("한국투자증권 인증 토큰의 유효기간을 확인할 수 없습니다.");
            state.token = token;
            state.ignoreSavedToken = false;
            saveToken(settings, token);
            return token;
        } catch (IOException | java.time.DateTimeException ex) {
            throw new IllegalStateException("한국투자증권 인증 응답을 읽을 수 없습니다.");
        }
    }

    private Token readSavedToken(Settings settings) {
        Path cache = cachePath(settings);
        try {
            if (Files.isRegularFile(cache) && Files.size(cache) < 64 * 1024) {
                JsonNode json = JSON.readTree(Files.readString(cache));
                Token saved = new Token(json.path("token").asText(), Instant.parse(json.path("expiresAt").asText()));
                if (valid(saved)) return saved;
            }
        } catch (IOException | RuntimeException ignored) { /* An invalid cache never prevents fresh authentication. */ }
        try (var files = Files.list(configDirectory)) {
            for (Path file : files.filter(Files::isRegularFile)
                    .filter(p -> p.getFileName().toString().matches("KIS\\d{8}(_prod)?"))
                    .sorted(Comparator.comparing((Path p) -> p.getFileName().toString()).reversed()).toList()) {
                try {
                    Map<?, ?> data = readYaml(file);
                    Object date = data.get("valid-date");
                    // SnakeYAML treats an unzoned timestamp as UTC. Recover its literal wall-clock fields.
                    Instant expiry = date instanceof Date parsed
                            ? parsed.toInstant().atZone(java.time.ZoneOffset.UTC).toLocalDateTime().atZone(SEOUL).toInstant()
                            : LocalDateTime.parse(string(date), TOKEN_DATE).atZone(SEOUL).toInstant();
                    Token token = new Token(string(data.get("token")), expiry);
                    if (valid(token)) return token;
                } catch (IOException | RuntimeException ignored) { /* Empty/expired legacy cache. */ }
            }
        } catch (IOException ignored) { /* Configuration read already gives the actionable error. */ }
        return null;
    }

    private void saveToken(Settings settings, Token token) {
        Path temporary = null;
        try {
            Files.createDirectories(cacheDirectory);
            temporary = Files.createTempFile(cacheDirectory, "kis-", ".tmp");
            if (Files.getFileStore(temporary).supportsFileAttributeView("posix")) {
                Files.setPosixFilePermissions(temporary, PosixFilePermissions.fromString("rw-------"));
            }
            Files.writeString(temporary, JSON.writeValueAsString(Map.of("token", token.value, "expiresAt", token.expiresAt.toString())), StandardCharsets.UTF_8);
            Files.move(temporary, cachePath(settings), StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException ignored) {
            // The in-memory token remains valid even on a read-only deployment directory.
        } finally {
            if (temporary != null) try { Files.deleteIfExists(temporary); } catch (IOException ignored) { }
        }
    }

    private Path cachePath(Settings settings) {
        try {
            byte[] fingerprint = MessageDigest.getInstance("SHA-256").digest(settings.appKey.getBytes(StandardCharsets.UTF_8));
            return cacheDirectory.resolve("prod-" + HexFormat.of().formatHex(fingerprint, 0, 12) + ".json");
        } catch (java.security.NoSuchAlgorithmException ex) { throw new IllegalStateException("SHA-256 unavailable"); }
    }

    private boolean valid(Token token) {
        return token != null && safeHeader(token.value, 8192) && token.expiresAt.isAfter(clock.instant().plusSeconds(60));
    }
    private static boolean safeHeader(String value, int maxLength) {
        return value != null && !value.isEmpty() && value.length() <= maxLength && value.matches("[\\x21-\\x7E]+");
    }
    private static String string(Object value) { return value instanceof String ? ((String) value).trim() : ""; }
    private static String encode(String value) { return URLEncoder.encode(value, StandardCharsets.UTF_8); }
    private static JsonNode parse(String body) {
        try { JsonNode parsed = JSON.readTree(body); return parsed == null ? JSON.createObjectNode() : parsed; }
        catch (IOException ex) { return JSON.createObjectNode(); }
    }
    private Response send(HttpRequest request) {
        try { return transport.send(request); }
        catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("한국투자증권 시세 조회가 중단되었습니다.");
        } catch (IOException ex) {
            throw new IllegalStateException("한국투자증권 서버에 연결하지 못했습니다. 잠시 후 다시 시도해 주세요.");
        }
    }
    private void pace() {
        long elapsedMillis = (System.nanoTime() - state.lastRequestNanos) / 1_000_000;
        if (state.lastRequestNanos != 0 && elapsedMillis < REQUEST_INTERVAL_MILLIS) pause(REQUEST_INTERVAL_MILLIS - elapsedMillis);
        state.lastRequestNanos = System.nanoTime();
    }
    private static void pause(long millis) {
        try { Thread.sleep(millis); }
        catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException("한국투자증권 시세 조회가 중단되었습니다.");
        }
    }
    private static IllegalStateException error(String message, int status, String code) {
        String safeCode = code.matches("[A-Za-z0-9]{1,20}") ? ", " + code : "";
        return new IllegalStateException(message + " (HTTP " + status + safeCode + ").");
    }
    private static class State {
        Settings settings;
        Token token;
        Instant lastTokenAttempt;
        boolean ignoreSavedToken;
        long lastRequestNanos;
    }
    // Deliberately not records: default toString() must never include credentials or bearer tokens.
    private static class Settings {
        final String appKey, appSecret;
        Settings(String appKey, String appSecret) { this.appKey = appKey; this.appSecret = appSecret; }
    }
    private static class Token {
        final String value;
        final Instant expiresAt;
        Token(String value, Instant expiresAt) { this.value = value; this.expiresAt = expiresAt; }
    }
}

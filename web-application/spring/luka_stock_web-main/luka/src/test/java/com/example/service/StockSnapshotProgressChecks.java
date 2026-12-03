package com.example.service;

import com.example.auth.LoginSession;
import com.example.controller.StockAccountApiController;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;
import org.springframework.aop.framework.ProxyFactory;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.TransactionStatus;
import org.springframework.transaction.TransactionSystemException;
import org.springframework.transaction.annotation.AnnotationTransactionAttributeSource;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.interceptor.TransactionInterceptor;
import org.springframework.transaction.support.SimpleTransactionStatus;

import java.io.IOException;
import java.io.PrintWriter;
import java.io.StringWriter;
import java.io.Writer;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Consumer;

/** Progress transport checks without a server, database, or background request thread. */
public class StockSnapshotProgressChecks {
    private static class ResponseFixture {
        final StringWriter text = new StringWriter();
        final Map<String, String> headers = new LinkedHashMap<>();
        final PrintWriter writer;
        String contentType, encoding;
        ResponseFixture(boolean disconnected) {
            writer = disconnected ? new PrintWriter(new Writer() {
                @Override public void write(char[] chars, int offset, int length) throws IOException { throw new IOException("client disconnected"); }
                @Override public void flush() throws IOException { throw new IOException("client disconnected"); }
                @Override public void close() {}
            }) : new PrintWriter(text);
        }
        HttpServletResponse response() {
            return (HttpServletResponse) Proxy.newProxyInstance(HttpServletResponse.class.getClassLoader(), new Class<?>[]{HttpServletResponse.class}, (proxy, method, args) -> {
                switch (method.getName()) {
                    case "getWriter": return writer;
                    case "setHeader": headers.put((String) args[0], (String) args[1]); break;
                    case "setContentType": contentType = (String) args[0]; break;
                    case "setCharacterEncoding": encoding = (String) args[0]; break;
                    default: break;
                }
                return null;
            });
        }
        List<JsonNode> events() throws IOException {
            var events = new ArrayList<JsonNode>();
            for (String line : text.toString().split("\\R")) if (!line.isBlank()) events.add(new ObjectMapper().readTree(line));
            return events;
        }
    }

    public static void main(String[] args) throws Exception {
        require(StockAccountService.class.getMethod("createSnapshot", String.class, String.class, Consumer.class).isAnnotationPresent(Transactional.class), "streaming snapshot entry point must retain its transaction");
        HttpSession session = (HttpSession) Proxy.newProxyInstance(HttpSession.class.getClassLoader(), new Class<?>[]{HttpSession.class},
                (proxy, method, values) -> method.getName().equals("getAttribute") && LoginSession.USER_ID.equals(values[0]) ? "progress-owner" : null);
        HttpServletRequest request = (HttpServletRequest) Proxy.newProxyInstance(HttpServletRequest.class.getClassLoader(), new Class<?>[]{HttpServletRequest.class},
                (proxy, method, values) -> method.getName().equals("getSession") ? session : null);
        RequestContextHolder.setRequestAttributes(new ServletRequestAttributes(request));
        try {
            for (int mode = 0; mode < 3; mode++) {
                final boolean fail = mode == 1, disconnected = mode == 2;
                ResponseFixture response = new ResponseFixture(disconnected);
                Thread requestThread = Thread.currentThread();
                int[] calls = {0};
                boolean[] saved = {false};
                var service = new StockAccountService(null) {
                    @Override public Map<String, Object> createSnapshot(String note, String division, Consumer<SnapshotProgress> progress) {
                        calls[0]++;
                        require(Thread.currentThread() == requestThread && "progress-owner".equals(LoginSession.userId()), "save retains authenticated request thread");
                        require("메모\n여러 줄".equals(note) && "REAL".equals(division), "request data is preserved");
                        progress.accept(new SnapshotProgress(25, 1, 4, "현재가 조회 1 / 1개"));
                        require(disconnected || response.text.toString().contains("현재가 조회"), "progress is sent before save finishes");
                        require(!response.text.toString().contains("\"type\":\"done\""), "success cannot precede save confirmation");
                        if (fail) throw new IllegalStateException("fixture: snapshot save failed");
                        saved[0] = true;
                        Map<String, Object> result = new LinkedHashMap<>();
                        result.put("snapshotId", 10L);result.put("holdingCount", 1);result.put("principalKrw", null);
                        return result;
                    }
                };
                new StockAccountApiController(service).snapshotStream(Map.of("note", "메모\n여러 줄", "accountDiv", "REAL"), response.response());
                require(calls[0] == 1 && saved[0] == !fail, "disconnect does not interrupt or repeat snapshot persistence");
                require("application/x-ndjson".equals(response.contentType) && "UTF-8".equals(response.encoding)
                        && "no-store".equals(response.headers.get("Cache-Control")) && "no".equals(response.headers.get("X-Accel-Buffering")), "stream headers prevent caching and proxy buffering");
                if (disconnected) continue;
                List<JsonNode> events = response.events();
                require(events.size() == 2 && events.get(0).path("type").asText().equals("progress"), "one complete JSON object is written per line");
                JsonNode last = events.get(1);
                if (fail) require(last.path("type").asText().equals("error") && !last.path("ok").asBoolean()
                        && events.stream().noneMatch(e -> e.path("percent").asInt() == 100), "failed saves never emit completed progress");
                else require(last.path("type").asText().equals("done") && last.path("ok").asBoolean() && last.path("percent").asInt() == 100
                        && last.path("snapshotId").asLong() == 10L && last.has("principalKrw") && last.get("principalKrw").isNull(), "success preserves normal response fields after persistence");
            }
            checkTransactionConfirmation(false);
            checkTransactionConfirmation(true);
        } finally { RequestContextHolder.resetRequestAttributes(); }
        System.out.println("CHECK_SNAPSHOT_PROGRESS_OK");
    }

    private static void checkTransactionConfirmation(boolean failCommit) throws Exception {
        ResponseFixture response = new ResponseFixture(false);
        boolean[] committed = {false};
        PlatformTransactionManager transactions = new PlatformTransactionManager() {
            @Override public TransactionStatus getTransaction(TransactionDefinition definition) { return new SimpleTransactionStatus(); }
            @Override public void commit(TransactionStatus status) {
                require(!response.text.toString().contains("\"type\":\"done\"") && !response.text.toString().contains("\"percent\":100"), "100 percent waits for transaction commit");
                if (failCommit) throw new TransactionSystemException("fixture: commit failed");
                committed[0] = true;
            }
            @Override public void rollback(TransactionStatus status) {}
        };
        var service = new StockAccountService(null) {
            @Override @Transactional
            public Map<String, Object> createSnapshot(String note, String division, Consumer<SnapshotProgress> progress) {
                progress.accept(new SnapshotProgress(75, 3, 4, "저장 결과 확인 중"));
                return Map.of("snapshotId", 11L, "holdingCount", 1);
            }
        };
        ProxyFactory proxyFactory = new ProxyFactory(service);
        proxyFactory.setProxyTargetClass(true);
        proxyFactory.addAdvice(new TransactionInterceptor(transactions, new AnnotationTransactionAttributeSource()));
        new StockAccountApiController((StockAccountService)proxyFactory.getProxy()).snapshotStream(Map.of(), response.response());
        var events = response.events();
        var last = events.get(events.size() - 1);
        require(committed[0] == !failCommit && last.path("type").asText().equals(failCommit ? "error" : "done"), "commit outcome determines the final progress event");
        if (failCommit) require(events.stream().noneMatch(e -> e.path("percent").asInt() == 100), "commit failure never shows completed progress");
    }

    private static void require(boolean condition, String message) { if (!condition) throw new AssertionError(message); }
}

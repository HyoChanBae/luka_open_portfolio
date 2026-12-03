package com.example.controller;

import com.example.api.BotConnectionRequest;
import com.example.service.BotConnectionService;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.logging.Level;
import java.util.logging.Logger;

@RestController
@RequestMapping("/api/bot-connections")
public class BotConnectionApiController {
    private static final Logger LOG = Logger.getLogger(BotConnectionApiController.class.getName());
    private final BotConnectionService service;

    public BotConnectionApiController(BotConnectionService service) { this.service = service; }

    @GetMapping(produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> list() {
        try { return ResponseEntity.ok(service.connections()); }
        catch (Exception ex) { return failure(ex); }
    }

    @GetMapping(value = "/accounts", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> accounts() {
        try { return ResponseEntity.ok(service.accounts()); }
        catch (Exception ex) { return failure(ex); }
    }

    @GetMapping(value = "/trades", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> trades() {
        try { return ResponseEntity.ok(service.tradeHistory()); }
        catch (Exception ex) { return failure(ex); }
    }

    @PostMapping(consumes = MediaType.APPLICATION_JSON_VALUE, produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> connect(@RequestBody BotConnectionRequest request) {
        try {
            long instanceId = service.connect(request);
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("ok", true);
            result.put("instanceId", instanceId);
            result.put("message", "계좌와 봇을 연결했습니다.");
            return ResponseEntity.ok(result);
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        } catch (Exception ex) { return failure(ex); }
    }

    @DeleteMapping(value = "/{instanceId}", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> disconnect(@PathVariable long instanceId) {
        try {
            service.disconnect(instanceId);
            return ResponseEntity.ok(Map.of("ok", true, "message", "봇 연결을 해제했습니다."));
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        } catch (Exception ex) { return failure(ex); }
    }

    private ResponseEntity<Map<String, Object>> failure(Exception ex) {
        LOG.log(Level.SEVERE, "봇 연결 요청 처리 실패", ex);
        return ResponseEntity.internalServerError().body(Map.of("ok", false,
                "message", "봇 연결 요청을 처리하지 못했습니다. 잠시 후 다시 시도해 주세요."));
    }
}

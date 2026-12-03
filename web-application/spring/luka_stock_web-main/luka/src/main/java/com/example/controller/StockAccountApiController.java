package com.example.controller;

import com.example.api.StockHoldingRequest;
import com.example.api.StockAccountRegistrationRequest;
import com.example.service.StockAccountService;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.math.BigDecimal;
import java.io.IOException;
import java.io.PrintWriter;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/stock-accounts")
public class StockAccountApiController {
    private final StockAccountService service;
    private final ObjectMapper streamJson = new ObjectMapper();

    public StockAccountApiController(StockAccountService service) {
        this.service = service;
    }

    @GetMapping(value = "/accounts", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> accounts(@RequestParam(value = "div", required = false) String div) {
        try {
            return ResponseEntity.ok(service.findAccounts(div));
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        }
    }

    @PostMapping(value = "/accounts", consumes = MediaType.APPLICATION_JSON_VALUE, produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<Map<String, Object>> saveAccount(@RequestBody StockAccountRegistrationRequest request) {
        try {
            long accountId = service.saveAccount(request);
            return ResponseEntity.ok(Map.of("ok", true, "accountId", accountId));
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        } catch (Exception ex) {
            return ResponseEntity.internalServerError().body(Map.of("ok", false, "message", shortMessage(ex)));
        }
    }

    @DeleteMapping(value = "/accounts/{accountId}", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<Map<String, Object>> deleteAccount(@PathVariable long accountId,
                                                            @RequestParam("div") String div) {
        try {
            if (!service.deleteAccount(accountId, div)) {
                return ResponseEntity.status(HttpStatus.NOT_FOUND).body(Map.of("ok", false, "message", "삭제할 증권사가 없거나 이미 삭제되었습니다."));
            }
            return ResponseEntity.ok(Map.of("ok", true));
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        } catch (Exception ex) {
            return ResponseEntity.internalServerError().body(Map.of("ok", false, "message", shortMessage(ex)));
        }
    }

    @GetMapping(value = "/holdings", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> holdings(@RequestParam(value = "div", required = false) String div) {
        try {
            return ResponseEntity.ok(service.findAll(div));
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        }
    }

    @GetMapping(value = "/summary", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> summary(@RequestParam("div") String div) {
        try {
            return ResponseEntity.ok().header("Cache-Control", "no-store").body(service.findSummary(div));
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        } catch (Exception ex) {
            return ResponseEntity.internalServerError().body(Map.of("ok", false, "message", "투자 기록 요약을 불러오지 못했습니다. 다시 시도해 주세요."));
        }
    }

    @PostMapping(value = "/holdings", consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<Map<String, Object>> save(@RequestBody StockHoldingRequest request) {
        try {
            long holdingId = service.save(request);
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("ok", true);
            result.put("holdingId", holdingId);
            result.put("registeredDate", service.findHoldingRegisteredDate(holdingId));
            result.put("stockName", request.getStockName());
            return ResponseEntity.ok(result);
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        } catch (IllegalStateException ex) {
            return ResponseEntity.status(HttpStatus.CONFLICT).body(Map.of("ok", false, "message", ex.getMessage()));
        } catch (Exception ex) {
            return ResponseEntity.internalServerError().body(Map.of("ok", false, "message", shortMessage(ex)));
        }
    }

    @PostMapping(value = "/holdings/import", consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<Map<String, Object>> importRows(@RequestBody List<StockHoldingRequest> rows) {
        int success = 0;
        List<Map<String, Object>> errors = new ArrayList<>();
        for (int i = 0; i < rows.size(); i++) {
            try {
                service.save(rows.get(i));
                success++;
            } catch (Exception ex) {
                Map<String, Object> error = new LinkedHashMap<>();
                error.put("row", i + 2);
                error.put("message", shortMessage(ex));
                errors.add(error);
            }
        }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("ok", errors.isEmpty());
        result.put("successCount", success);
        result.put("errorCount", errors.size());
        result.put("errors", errors);
        return ResponseEntity.status(errors.isEmpty() ? HttpStatus.OK : HttpStatus.MULTI_STATUS).body(result);
    }

    @GetMapping(value = "/snapshots", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> snapshots(@RequestParam(value = "div", required = false) String div) {
        try {
            return ResponseEntity.ok(service.findSnapshots(div));
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        }
    }

    @GetMapping(value = "/snapshots/{snapshotId}", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<Map<String, Object>> snapshot(@PathVariable long snapshotId) {
        Map<String, Object> found = service.findSnapshot(snapshotId);
        if (found == null) {
            return ResponseEntity.status(HttpStatus.NOT_FOUND).body(Map.of("ok", false, "message", "스냅샷을 찾을 수 없습니다."));
        }
        return ResponseEntity.ok(found);
    }

    @DeleteMapping(value = "/snapshots/{snapshotId}", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> deleteSnapshot(@PathVariable long snapshotId) {
        try {
            if (!service.deleteSnapshot(snapshotId)) return ResponseEntity.status(HttpStatus.NOT_FOUND)
                    .body(Map.of("message", "삭제할 스냅샷을 찾을 수 없습니다."));
            return ResponseEntity.ok(Map.of("ok", true));
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("message", ex.getMessage()));
        } catch (Exception ex) {
            return ResponseEntity.internalServerError().body(Map.of("message", "스냅샷을 삭제하지 못했습니다. 다시 시도해 주세요."));
        }
    }

    @PostMapping(value = "/snapshots", consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<Map<String, Object>> snapshot(@RequestBody(required = false) Map<String, String> body) {
        try {
            String note = body == null ? "" : body.getOrDefault("note", "");
            String div = body == null ? "" : body.getOrDefault("accountDiv", "");
            Map<String, Object> saved = service.createSnapshot(note, div);
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("ok", true);
            result.putAll(saved);
            return ResponseEntity.ok(result);
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        } catch (Exception ex) {
            return ResponseEntity.internalServerError().body(Map.of("ok", false, "message", shortMessage(ex)));
        }
    }

    @PostMapping(value = "/snapshots/stream", consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = "application/x-ndjson")
    public void snapshotStream(@RequestBody(required = false) Map<String, String> body,
                               HttpServletResponse response) throws IOException {
        response.setContentType("application/x-ndjson");
        response.setCharacterEncoding("UTF-8");
        response.setHeader("Cache-Control", "no-store");
        response.setHeader("X-Accel-Buffering", "no");
        PrintWriter writer = response.getWriter();
        try {
            String note = body == null ? "" : body.getOrDefault("note", "");
            String div = body == null ? "" : body.getOrDefault("accountDiv", "");
            // Remain on the request thread so LoginSession and the service transaction retain their context.
            Map<String, Object> saved = service.createSnapshot(note, div, progress -> writeSnapshotEvent(writer, Map.of(
                    "type", "progress", "percent", progress.percent(), "completed", progress.completed(),
                    "total", progress.total(), "message", progress.message())));
            Map<String, Object> result = new LinkedHashMap<>(saved);
            result.put("type", "done");
            result.put("ok", true);
            result.put("percent", 100);
            writeSnapshotEvent(writer, result);
        } catch (IllegalArgumentException ex) {
            writeSnapshotEvent(writer, Map.of("type", "error", "ok", false, "message", ex.getMessage()));
        } catch (Exception ex) {
            writeSnapshotEvent(writer, Map.of("type", "error", "ok", false, "message", shortMessage(ex)));
        }
    }

    private void writeSnapshotEvent(PrintWriter writer, Map<String, Object> event) {
        // A disconnected progress stream must not interrupt a save or cause an automatic duplicate retry.
        if (writer.checkError()) return;
        try {
            writer.println(streamJson.writeValueAsString(event));
            writer.flush();
        } catch (JsonProcessingException ex) {
            throw new IllegalStateException("저장 진행 상태를 표시하지 못했습니다.", ex);
        }
    }

    @GetMapping(value = "/principal", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<Map<String, Object>> principal(@RequestParam(value = "div", required = false) String div) {
        try {
            BigDecimal principal = service.findPrincipal(div);
            Map<String, Object> result = new LinkedHashMap<>();
            result.put("ok", true);
            result.put("principalKrw", principal);
            return ResponseEntity.ok(result);
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        } catch (Exception ex) {
            return ResponseEntity.internalServerError().body(Map.of("ok", false, "message", principalTableMessage(ex)));
        }
    }

    @PutMapping(value = "/principal", consumes = MediaType.APPLICATION_JSON_VALUE,
            produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<Map<String, Object>> savePrincipal(@RequestBody Map<String, Object> body) {
        try {
            String div = body == null || body.get("accountDiv") == null ? "" : String.valueOf(body.get("accountDiv"));
            service.savePrincipal(div, principalAmount(body == null ? null : body.get("principalKrw")));
            return ResponseEntity.ok(Map.of("ok", true));
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        } catch (Exception ex) {
            return ResponseEntity.internalServerError().body(Map.of("ok", false, "message", principalTableMessage(ex)));
        }
    }

    private BigDecimal principalAmount(Object raw) {
        if (raw == null) {
            return null;
        }
        String text = String.valueOf(raw).replace(",", "").trim();
        if (text.isEmpty()) {
            return null;
        }
        try {
            return new BigDecimal(text);
        } catch (NumberFormatException ex) {
            throw new IllegalArgumentException("원금은 숫자로 입력해 주세요.");
        }
    }

    private String principalTableMessage(Exception ex) {
        String message = ex.getMessage() == null ? "" : ex.getMessage();
        if (message.contains("PORTFOLIO_PRINCIPAL") || message.contains("does not exist") || message.contains("Object does not exist")) {
            return "PORTFOLIO_PRINCIPAL 테이블이 없습니다. 원금 저장용 테이블을 만든 뒤 다시 입력해 주세요.";
        }
        return shortMessage(ex);
    }

    @DeleteMapping(value = "/holdings/{holdingId}", produces = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> delete(@PathVariable long holdingId) {
        service.delete(holdingId);
        return Map.of("ok", true);
    }

    @DeleteMapping(value = "/holdings", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<Map<String, Object>> deleteAll(@RequestParam(value = "div", required = false) String div) {
        try {
            service.deleteAll(div);
            return ResponseEntity.ok(Map.of("ok", true));
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("ok", false, "message", ex.getMessage()));
        }
    }

    private String shortMessage(Exception ex) {
        String message = ex.getMessage() == null ? "저장 실패" : ex.getMessage();
        int columnAt = message.indexOf("failed on column ");
        if (columnAt >= 0) {
            String tail = message.substring(columnAt + "failed on column ".length());
            int split = tail.indexOf(" with error:");
            String column = split >= 0 ? tail.substring(0, split).trim() : tail.trim();
            String reason = split >= 0 ? tail.substring(split + " with error:".length()).trim() : "";
            String table = "";
            int tableAt = message.indexOf("table ");
            if (tableAt >= 0) {
                String rest = message.substring(tableAt + "table ".length());
                int end = rest.indexOf(' ');
                table = (end >= 0 ? rest.substring(0, end) : rest) + ".";
            }
            return table + column + (reason.isEmpty() ? "" : ": " + reason);
        }
        return message.length() > 180 ? message.substring(0, 180) : message;
    }
}

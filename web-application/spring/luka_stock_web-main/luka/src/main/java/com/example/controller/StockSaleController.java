package com.example.controller;

import com.example.api.StockSaleRequest;
import com.example.service.StockSaleService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.util.Map;
import java.util.function.Supplier;
import java.util.logging.Level;
import java.util.logging.Logger;

@RestController
@RequestMapping("/api/stock-accounts/sales")
public class StockSaleController {
    private final StockSaleService service;
    public StockSaleController(StockSaleService service) { this.service = service; }
    @GetMapping("/options") public ResponseEntity<?> options(@RequestParam("div") String div) { return respond(() -> service.options(div)); }
    @GetMapping public ResponseEntity<?> history(@RequestParam("div") String div) { return respond(() -> service.history(div)); }
    @PostMapping public ResponseEntity<?> sell(@RequestBody StockSaleRequest request) {
        return respond(() -> Map.of("ok", true, "sale", service.sell(request)));
    }
    private ResponseEntity<?> respond(Supplier<?> action) {
        try { return ResponseEntity.ok(action.get()); }
        catch (IllegalArgumentException e) { return ResponseEntity.badRequest().body(Map.of("ok", false, "message", e.getMessage())); }
        catch (IllegalStateException e) { return ResponseEntity.status(409).body(Map.of("ok", false, "message", e.getMessage())); }
        catch (Exception e) {
            Logger.getLogger(getClass().getName()).log(Level.WARNING, "매도 요청 실패", e);
            return ResponseEntity.internalServerError().body(Map.of("ok", false, "message", "매도를 처리하지 못했습니다. 서버 연결과 매도 원장 설정을 확인해 주세요. 입력 내용은 유지됩니다."));
        }
    }
}

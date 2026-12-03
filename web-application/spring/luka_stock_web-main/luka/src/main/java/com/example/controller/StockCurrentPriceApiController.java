package com.example.controller;

import com.example.service.StockCurrentPriceService;
import org.springframework.web.bind.annotation.*;
import org.springframework.http.ResponseEntity;
import java.util.Map;

@RestController
public class StockCurrentPriceApiController {
    private final StockCurrentPriceService service;
    public StockCurrentPriceApiController(StockCurrentPriceService service) { this.service = service; }
    @GetMapping("/api/exchange-rates/usd-krw")
    public ResponseEntity<?> usdKrw() {
        try { return ResponseEntity.ok(service.usdKrw()); }
        catch (IllegalStateException ex) { return ResponseEntity.status(502).body(Map.of("message", ex.getMessage())); }
    }
    @GetMapping("/api/stock-prices/latest")
    public ResponseEntity<?> latest(@RequestParam(value="symbol", required=false) String symbol,
                                   @RequestParam(value="name", required=false) String name,
                                   @RequestParam("market") String market,
                                   @RequestParam(value="currency", required=false) String currency) {
        try { return ResponseEntity.ok(service.latest(symbol, name, market, currency)); }
        catch (IllegalArgumentException ex) { return ResponseEntity.badRequest().body(Map.of("message", ex.getMessage())); }
        catch (IllegalStateException ex) { return ResponseEntity.status(502).body(Map.of("message", ex.getMessage())); }
    }
}

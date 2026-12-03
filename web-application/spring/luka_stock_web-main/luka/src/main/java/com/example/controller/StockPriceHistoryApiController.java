package com.example.controller;

import com.example.service.StockPriceHistoryService;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;
import java.time.LocalDate;

@RestController
public class StockPriceHistoryApiController {
    private final StockPriceHistoryService service;

    public StockPriceHistoryApiController(StockPriceHistoryService service) {
        this.service = service;
    }

    @GetMapping(value = "/api/stock-prices/history", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> history(@RequestParam("symbol") String symbol,
                                     @RequestParam("market") String market,
                                     @RequestParam("from") @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from) {
        try {
            return ResponseEntity.ok(service.history(symbol, market, from));
        } catch (IllegalArgumentException ex) {
            return ResponseEntity.badRequest().body(Map.of("message", ex.getMessage()));
        } catch (IllegalStateException ex) {
            return ResponseEntity.status(HttpStatus.BAD_GATEWAY).body(Map.of("message", ex.getMessage()));
        }
    }
}

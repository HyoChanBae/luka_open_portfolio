package com.example.controller;

import com.example.service.LongInvestmentService;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.annotation.*;

import java.util.Map;
import java.util.logging.Level;
import java.util.logging.Logger;

@RestController
@RequestMapping("/api/long-investment")
public class LongInvestmentApiController {
    private static final Logger LOG = Logger.getLogger(LongInvestmentApiController.class.getName());
    private final LongInvestmentService service;

    public LongInvestmentApiController(LongInvestmentService service) { this.service = service; }

    @GetMapping
    public ResponseEntity<?> summary() {
        try { return ResponseEntity.ok().header("Cache-Control", "no-store").body(service.findSummary()); }
        catch (RuntimeException ex) {
            LOG.log(Level.WARNING, "Could not read long-investment holdings", ex);
            return error(HttpStatus.INTERNAL_SERVER_ERROR, "장기 보유 내역을 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.");
        }
    }

    @PostMapping("/goals/stock")
    public ResponseEntity<?> saveStockGoal(@RequestBody LongInvestmentService.StockGoalRequest request) {
        return save(() -> service.saveStockGoal(request));
    }

    @PostMapping("/goals/portfolio")
    public ResponseEntity<?> savePortfolioGoal(@RequestBody LongInvestmentService.PortfolioGoalRequest request) {
        return save(() -> service.savePortfolioGoal(request));
    }

    private ResponseEntity<?> save(Runnable action) {
        try {
            action.run();
            return ResponseEntity.ok().header("Cache-Control", "no-store").body(Map.of("ok", true));
        } catch (LongInvestmentService.GoalSchemaUnavailableException ex) {
            return error(HttpStatus.SERVICE_UNAVAILABLE, ex.getMessage());
        } catch (LongInvestmentService.GoalValidationException ex) {
            return error(HttpStatus.BAD_REQUEST, ex.getMessage());
        } catch (RuntimeException ex) {
            LOG.log(Level.WARNING, "Could not save long-investment goal", ex);
            return error(HttpStatus.INTERNAL_SERVER_ERROR, "목표를 저장하지 못했습니다. 잠시 후 다시 시도해 주세요.");
        }
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    public ResponseEntity<?> malformedInput() {
        return error(HttpStatus.BAD_REQUEST, "입력값을 확인해 주세요. 목표 수량과 연수에는 숫자를 입력해 주세요.");
    }

    private static ResponseEntity<?> error(HttpStatus status, String message) {
        return ResponseEntity.status(status).header("Cache-Control", "no-store").body(Map.of("ok", false, "message", message));
    }
}

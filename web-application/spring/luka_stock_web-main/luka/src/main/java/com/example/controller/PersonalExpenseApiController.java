package com.example.controller;

import com.example.auth.LoginSession;
import com.example.repository.PersonalExpenseRepository;
import org.springframework.dao.DataAccessException;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/personal-expenses")
public class PersonalExpenseApiController {
    private final PersonalExpenseRepository repository;
    public PersonalExpenseApiController(PersonalExpenseRepository repository) { this.repository = repository; }

    public record ExpenseRequest(String id, String description, BigDecimal amountKrw, String expenseDate) {
        public ExpenseRequest {
            try { id = UUID.fromString(id == null ? "" : id).toString(); }
            catch (IllegalArgumentException ex) { throw new IllegalArgumentException("입력 내용을 새로 열어 다시 저장해 주세요."); }
            description = description == null ? "" : description.trim();
            if (description.isEmpty() || description.length() > 500) throw new IllegalArgumentException("지출 내역은 1~500자로 입력해 주세요.");
            if (amountKrw == null || amountKrw.signum() <= 0 || amountKrw.stripTrailingZeros().scale() > 0
                    || amountKrw.compareTo(new BigDecimal("999999999999")) > 0)
                throw new IllegalArgumentException("지출 금액은 1~999,999,999,999원의 정수로 입력해 주세요.");
            try { LocalDate date = LocalDate.parse(expenseDate == null ? "" : expenseDate);
                if (date.getYear() < 1900 || date.getYear() > 9999) throw new DateTimeParseException("range", "", 0);
            } catch (DateTimeParseException ex) { throw new IllegalArgumentException("날짜를 YYYY-MM-DD 형식으로 입력해 주세요."); }
        }
    }

    @GetMapping
    public ResponseEntity<?> list() {
        String owner = LoginSession.userId();
        if (owner == null) return ResponseEntity.status(401).body(Map.of("message", "로그인이 필요합니다."));
        try { return ResponseEntity.ok(repository.findAll(owner)); }
        catch (DataAccessException ex) { return storageError(); }
    }

    @PostMapping
    public ResponseEntity<?> save(@RequestBody ExpenseRequest request) {
        String owner = LoginSession.userId();
        if (owner == null) return ResponseEntity.status(401).body(Map.of("message", "로그인이 필요합니다."));
        try {
            repository.insert(owner, request.id(), request.description(), request.amountKrw(), LocalDate.parse(request.expenseDate()));
            return ResponseEntity.ok(Map.of("ok", true));
        } catch (DataAccessException ex) { return storageError(); }
    }

    private ResponseEntity<?> storageError() {
        return ResponseEntity.status(503).body(Map.of("message", "개인지출 저장소에 연결하지 못했습니다. 테이블 생성 및 DB 연결 상태를 확인해 주세요."));
    }
}

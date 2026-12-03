package com.example.controller;

import com.example.model.MacroReleaseEvent;
import com.example.repository.MacroReleaseCalendarRepository;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import java.time.OffsetDateTime;
import java.time.format.DateTimeParseException;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/calendar-events")
public class CalendarApiController {
    private final MacroReleaseCalendarRepository repository;

    public CalendarApiController(MacroReleaseCalendarRepository repository) {
        this.repository = repository;
    }

    @GetMapping(produces = MediaType.APPLICATION_JSON_VALUE)
    public List<MacroReleaseEvent> events(@RequestParam("start") String start,
                                          @RequestParam("end") String end) {
        OffsetDateTime from = parse(start, "start");
        OffsetDateTime to = parse(end, "end");
        if (!to.isAfter(from) || ChronoUnit.DAYS.between(from, to) > 62) {
            throw new IllegalArgumentException("조회 기간은 1일 이상 62일 이하여야 합니다.");
        }
        return repository.findBetween(from.toString(), to.toString());
    }

    @GetMapping(value = "/series", produces = MediaType.APPLICATION_JSON_VALUE)
    public ResponseEntity<?> series(@RequestParam("code") String code) {
        if (code == null || code.isBlank() || code.length() > 80) {
            return ResponseEntity.badRequest().body(Map.of("message", "지표 코드를 확인해 주세요."));
        }
        return ResponseEntity.ok(repository.findSeries(code.trim()));
    }

    private OffsetDateTime parse(String value, String field) {
        try { return OffsetDateTime.parse(value); }
        catch (DateTimeParseException ex) {
            throw new IllegalArgumentException(field + "는 ISO-8601 형식이어야 합니다.");
        }
    }
}

package com.example.service;

import com.example.model.StockAccountHolding;
import com.example.repository.StockAccountRepository;
import org.springframework.jdbc.core.JdbcTemplate;

import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.sql.ResultSet;
import java.sql.Timestamp;
import java.time.Instant;
import java.util.Objects;
import java.util.TimeZone;

/** Verifies Korean registration dates without connecting to a database. */
public class StockHoldingDateChecks {
    public static void main(String[] args) throws Exception {
        TimeZone original = TimeZone.getDefault();
        try {
            for (String zone : new String[]{"UTC", "America/Los_Angeles", "Asia/Seoul"}) {
                TimeZone.setDefault(TimeZone.getTimeZone(zone));
                check("2026-11-05T14:59:59Z", "2026-11-05 23:59:59");
                check("2026-11-05T15:00:00Z", "2026-11-06 00:00:00");
                check("2026-11-06T00:34:56Z", "2026-11-06 09:34:56");
                check(null, null);
            }
        } finally {
            TimeZone.setDefault(original);
        }
        System.out.println("StockHoldingDateChecks passed");
    }

    private static void check(String instant, String expected) throws Exception {
        Timestamp createdAt = instant == null ? null : Timestamp.from(Instant.parse(instant));
        ResultSet rs = (ResultSet) Proxy.newProxyInstance(ResultSet.class.getClassLoader(),
                new Class<?>[]{ResultSet.class}, (proxy, method, args) -> switch (method.getName()) {
                    case "getTimestamp" -> {
                        if (!"CREATED_AT".equals(args[0])) throw new AssertionError("Use initial registration time");
                        yield createdAt;
                    }
                    case "getLong" -> 1L;
                    default -> null;
                });
        Method mapper = StockAccountRepository.class.getDeclaredMethod("mapHolding", ResultSet.class, int.class);
        mapper.setAccessible(true);
        StockAccountHolding holding = (StockAccountHolding) mapper.invoke(
                new StockAccountRepository(new JdbcTemplate()), rs, 0);
        if (!Objects.equals(expected, holding.registeredDate())) {
            throw new AssertionError("Expected " + expected + ", got " + holding.registeredDate());
        }
    }
}

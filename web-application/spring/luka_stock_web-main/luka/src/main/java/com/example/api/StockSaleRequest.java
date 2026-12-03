package com.example.api;

import java.math.BigDecimal;

/** Execution values are entered in the instrument's currency; time is Korea local time. */
public record StockSaleRequest(String requestId, Long holdingId, String accountDiv,
        BigDecimal quantity, BigDecimal price, BigDecimal exchangeRate, String executedAt) {}

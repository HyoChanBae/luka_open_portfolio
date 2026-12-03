package com.example.model;

import java.math.BigDecimal;
import java.util.List;
import com.fasterxml.jackson.annotation.JsonFormat;

/** Immutable sale and the original lots consumed by it, retained after holdings are deleted. */
public record StockSale(String saleId, String requestId, String accountDiv, String stockName,
        String shortCode, String marketScope, String currencyCode, @JsonFormat(shape=JsonFormat.Shape.STRING) BigDecimal quantity,
        BigDecimal price, BigDecimal exchangeRate, String executedAt, String recordedAt,
        @JsonFormat(shape=JsonFormat.Shape.STRING) BigDecimal remainingQuantity, BigDecimal realizedNative, BigDecimal realizedUsd,
        BigDecimal realizedKrw, List<Allocation> allocations) {
    public record Allocation(long holdingId, long accountId, String brokerName, String registeredDate,
            @JsonFormat(shape=JsonFormat.Shape.STRING) BigDecimal originalQuantity,
            @JsonFormat(shape=JsonFormat.Shape.STRING) BigDecimal soldQuantity,
            @JsonFormat(shape=JsonFormat.Shape.STRING) BigDecimal remainingQuantity,
            boolean deleted, BigDecimal avgBuyPrice, BigDecimal buyExchangeRate,
            BigDecimal realizedNative, BigDecimal realizedKrw) {}
}

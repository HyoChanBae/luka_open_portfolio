package com.example.model;

import java.math.BigDecimal;

public record StockAccountHolding(
        long holdingId,
        long accountId,
        String brokerName,
        String accountName,
        String accountType,
        String accountDiv,
        String marketScope,
        String investmentTerm,
        String shortCode,
        String stockName,
        String marketName,
        String currencyCode,
        BigDecimal quantity,
        BigDecimal avgBuyPrice,
        BigDecimal currentPrice,
        BigDecimal exchangeRate,
        String memo,
        String registeredDate
) {
    @com.fasterxml.jackson.annotation.JsonProperty("quantityExact")
    public String quantityExact() { return quantity == null ? null : quantity.toPlainString(); }
}

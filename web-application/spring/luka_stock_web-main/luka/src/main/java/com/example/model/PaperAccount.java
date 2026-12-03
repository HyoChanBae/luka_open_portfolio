package com.example.model;

import java.math.BigDecimal;

public record PaperAccount(
        long accountId,
        String accountName,
        String currency,
        BigDecimal balance,
        BigDecimal reserved,
        BigDecimal allocated,
        BigDecimal availableToAllocate
) {
}

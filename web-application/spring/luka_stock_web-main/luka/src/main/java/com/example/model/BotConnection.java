package com.example.model;

import java.math.BigDecimal;

public record BotConnection(
        long instanceId,
        long accountId,
        String accountName,
        long botId,
        String botCode,
        String botName,
        String modelType,
        String executionMode,
        BigDecimal allocatedAmount,
        String status,
        String connectedAt
) {
}

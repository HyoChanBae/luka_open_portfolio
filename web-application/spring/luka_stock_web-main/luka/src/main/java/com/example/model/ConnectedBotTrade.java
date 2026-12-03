package com.example.model;

import java.math.BigDecimal;

public record ConnectedBotTrade(
        String tradeId,
        long instanceId,
        long accountId,
        String accountName,
        long botId,
        String botName,
        String symbol,
        String symbolName,
        String selectReason,
        BigDecimal buyPrice,
        BigDecimal quantity,
        BigDecimal currentPrice,
        String boughtAt
) {
}

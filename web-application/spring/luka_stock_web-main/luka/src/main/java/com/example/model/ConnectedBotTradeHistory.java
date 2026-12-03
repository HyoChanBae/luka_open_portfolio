package com.example.model;

import java.util.List;

public record ConnectedBotTradeHistory(
        List<ConnectedBotTrade> trades,
        String currentPriceUpdatedAt
) {
}

package com.example.model;

import java.time.LocalDate;

public class BotRank {

    private final long botId;
    private final int rank;
    private final String code;
    private final String name;
    private final String description;
    private final String modelType;
    private final Double dailyReturn;
    private final Double cumReturn;
    private final LocalDate tradeStartDate;
    private final LocalDate tradeEndDate;
    private final Integer tradeDays;
    private final Double virtualTotalBalance;
    private final Double virtualStartAmount;
    private final Double totalBuyAmount;
    private final Double marketValue;
    private final Double virtualValue;

    public BotRank(
            long botId,
            int rank,
            String code,
            String name,
            String description,
            String modelType,
            Double dailyReturn,
            Double cumReturn
    ) {
        this(
                botId,
                rank,
                code,
                name,
                description,
                modelType,
                dailyReturn,
                cumReturn,
                null,
                null,
                null,
                null,
                null,
                null,
                null,
                null
        );
    }

    public BotRank(
            long botId,
            int rank,
            String code,
            String name,
            String description,
            String modelType,
            Double dailyReturn,
            Double cumReturn,
            LocalDate tradeStartDate,
            LocalDate tradeEndDate,
            Integer tradeDays,
            Double virtualTotalBalance,
            Double virtualStartAmount,
            Double totalBuyAmount,
            Double marketValue,
            Double virtualValue
    ) {
        this.botId = botId;
        this.rank = rank;
        this.code = code;
        this.name = name;
        this.description = description;
        this.modelType = modelType;
        this.dailyReturn = dailyReturn;
        this.cumReturn = cumReturn;
        this.tradeStartDate = tradeStartDate;
        this.tradeEndDate = tradeEndDate;
        this.tradeDays = tradeDays;
        this.virtualTotalBalance = virtualTotalBalance;
        this.virtualStartAmount = virtualStartAmount;
        this.totalBuyAmount = totalBuyAmount;
        this.marketValue = marketValue;
        this.virtualValue = virtualValue;
    }

    public long getBotId() {
        return botId;
    }

    public int getRank() {
        return rank;
    }

    public String getCode() {
        return code;
    }

    public String getName() {
        return name;
    }

    public String getDescription() {
        return description;
    }

    public String getModelType() {
        return modelType;
    }

    public Double getDailyReturn() {
        return dailyReturn;
    }

    public Double getCumReturn() {
        return cumReturn;
    }

    public LocalDate getTradeStartDate() {
        return tradeStartDate;
    }

    public LocalDate getTradeEndDate() {
        return tradeEndDate;
    }

    public Integer getTradeDays() {
        return tradeDays;
    }

    public Double getVirtualTotalBalance() {
        return virtualTotalBalance;
    }

    public Double getVirtualStartAmount() {
        return virtualStartAmount;
    }

    public Double getTotalBuyAmount() {
        return totalBuyAmount;
    }

    public Double getMarketValue() {
        return marketValue;
    }

    public Double getVirtualValue() {
        return virtualValue;
    }

    public String getDailyDisplay() {
        return formatPercent(dailyReturn);
    }

    public String getCumDisplay() {
        return formatPercent(cumReturn);
    }

    public String getDailyClass() {
        return cssClass(dailyReturn);
    }

    public String getCumClass() {
        return cssClass(cumReturn);
    }

    public String getTradeStartDisplay() {
        return formatDate(tradeStartDate);
    }

    public String getTradeEndDisplay() {
        return formatDate(tradeEndDate);
    }

    public String getTradeDaysDisplay() {
        if (tradeDays == null) {
            return "—";
        }
        return tradeDays + "일";
    }

    public String getVirtualTotalBalanceDisplay() {
        return formatMoney(virtualTotalBalance);
    }

    public String getVirtualStartAmountDisplay() {
        return formatMoney(virtualStartAmount);
    }

    public String getTotalBuyAmountDisplay() {
        return formatMoney(totalBuyAmount);
    }

    public String getMarketValueDisplay() {
        return formatMoney(marketValue);
    }

    public String getVirtualValueDisplay() {
        return formatMoney(virtualValue);
    }

    private static String formatPercent(Double value) {
        if (value == null) {
            return "—";
        }
        return String.format(java.util.Locale.US, "%+.1f%%", value);
    }

    private static String formatDate(LocalDate value) {
        if (value == null) {
            return "—";
        }
        return value.toString();
    }

    private static String formatMoney(Double value) {
        if (value == null) {
            return "—";
        }
        return String.format(java.util.Locale.KOREA, "%,.0f", value);
    }

    private static String cssClass(Double value) {
        if (value == null || value < 0) {
            return "neg";
        }
        return "perf";
    }
}

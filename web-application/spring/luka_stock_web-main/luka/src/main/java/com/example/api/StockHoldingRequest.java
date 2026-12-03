package com.example.api;

import java.math.BigDecimal;

public class StockHoldingRequest {
    private Long holdingId;
    private String brokerName;
    private String accountName;
    private String accountType;
    private String accountDiv;
    private String marketScope;
    private String investmentTerm;
    private String shortCode;
    private String stockName;
    private String currencyCode;
    private BigDecimal quantity;
    private BigDecimal expectedQuantity;
    private BigDecimal avgBuyPrice;
    private BigDecimal currentPrice;
    private BigDecimal exchangeRate;
    private String memo;

    public Long getHoldingId() { return holdingId; }
    public void setHoldingId(Long holdingId) { this.holdingId = holdingId; }
    public String getBrokerName() { return brokerName; }
    public void setBrokerName(String brokerName) { this.brokerName = brokerName; }
    public String getAccountName() { return accountName; }
    public void setAccountName(String accountName) { this.accountName = accountName; }
    public String getAccountType() { return accountType; }
    public void setAccountType(String accountType) { this.accountType = accountType; }
    public String getAccountDiv() { return accountDiv; }
    public void setAccountDiv(String accountDiv) { this.accountDiv = accountDiv; }
    public String getMarketScope() { return marketScope; }
    public void setMarketScope(String marketScope) { this.marketScope = marketScope; }
    public String getInvestmentTerm() { return investmentTerm; }
    public void setInvestmentTerm(String investmentTerm) { this.investmentTerm = investmentTerm; }
    public String getShortCode() { return shortCode; }
    public void setShortCode(String shortCode) { this.shortCode = shortCode; }
    public String getStockName() { return stockName; }
    public void setStockName(String stockName) { this.stockName = stockName; }
    public String getCurrencyCode() { return currencyCode; }
    public void setCurrencyCode(String currencyCode) { this.currencyCode = currencyCode; }
    public BigDecimal getQuantity() { return quantity; }
    public void setQuantity(BigDecimal quantity) { this.quantity = quantity; }
    public BigDecimal getExpectedQuantity() { return expectedQuantity; }
    public void setExpectedQuantity(BigDecimal expectedQuantity) { this.expectedQuantity = expectedQuantity; }
    public BigDecimal getAvgBuyPrice() { return avgBuyPrice; }
    public void setAvgBuyPrice(BigDecimal avgBuyPrice) { this.avgBuyPrice = avgBuyPrice; }
    public BigDecimal getCurrentPrice() { return currentPrice; }
    public void setCurrentPrice(BigDecimal currentPrice) { this.currentPrice = currentPrice; }
    public BigDecimal getExchangeRate() { return exchangeRate; }
    public void setExchangeRate(BigDecimal exchangeRate) { this.exchangeRate = exchangeRate; }
    public String getMemo() { return memo; }
    public void setMemo(String memo) { this.memo = memo; }
}

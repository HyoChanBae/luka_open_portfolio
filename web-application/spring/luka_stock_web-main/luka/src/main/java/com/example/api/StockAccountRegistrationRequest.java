package com.example.api;

import java.math.BigDecimal;

public class StockAccountRegistrationRequest {
    private String brokerName;
    private String accountName;
    private String accountDiv;
    private BigDecimal principalKrw;
    private boolean updatePrincipal;

    public String getBrokerName() { return brokerName; }
    public void setBrokerName(String brokerName) { this.brokerName = brokerName; }
    public String getAccountName() { return accountName; }
    public void setAccountName(String accountName) { this.accountName = accountName; }
    public String getAccountDiv() { return accountDiv; }
    public void setAccountDiv(String accountDiv) { this.accountDiv = accountDiv; }
    public BigDecimal getPrincipalKrw() { return principalKrw; }
    public void setPrincipalKrw(BigDecimal principalKrw) { this.principalKrw = principalKrw; }
    public boolean isUpdatePrincipal() { return updatePrincipal; }
    public void setUpdatePrincipal(boolean updatePrincipal) { this.updatePrincipal = updatePrincipal; }
}

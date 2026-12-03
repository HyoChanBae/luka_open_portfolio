package com.example.service;

import com.example.api.StockHoldingRequest;
import com.example.api.StockAccountRegistrationRequest;
import com.example.model.StockAccountHolding;
import com.example.repository.StockAccountRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Consumer;

@Service
public class StockAccountService {
    private final StockAccountRepository repository;
    @org.springframework.beans.factory.annotation.Autowired
    private StockCurrentPriceService currentPrices;
    @org.springframework.beans.factory.annotation.Autowired(required = false)
    private com.example.repository.StockSaleRepository sales;

    public StockAccountService(StockAccountRepository repository) {
        this.repository = repository;
    }

    public List<StockAccountHolding> findAll(String accountDiv) {
        return repository.findAll(canonicalDiv(accountDiv, false));
    }

    public String findHoldingRegisteredDate(long holdingId) {
        return repository.findHoldingRegisteredDate(holdingId);
    }

    public List<Map<String, Object>> findAccounts(String accountDiv) {
        return repository.findAccounts(canonicalDiv(accountDiv, false));
    }

    /** Read the same planned amounts and valuation basis used by the investment-record cards. */
    public Map<String, Object> findSummary(String accountDiv) {
        String div = canonicalDiv(accountDiv, true);
        BigDecimal planned = repository.findRegisteredPrincipal(div);
        Map<Long, StockAccountHolding> holdings = new LinkedHashMap<>();
        for (StockAccountHolding holding : repository.findAll(div)) {
            StockAccountHolding previous = holdings.putIfAbsent(holding.holdingId(), holding);
            if (previous != null && !previous.equals(holding)) {
                throw new IllegalArgumentException("동일한 보유 종목 ID에 서로 다른 내역이 조회됩니다. 보유 내역을 확인해 주세요.");
            }
        }
        Map<SummaryQuoteKey, BigDecimal> quotes = new LinkedHashMap<>();
        BigDecimal purchase = BigDecimal.ZERO, market = BigDecimal.ZERO;
        boolean complete = true;
        int costFallbackCount = 0, unknownCount = 0;
        for (StockAccountHolding holding : holdings.values()) {
            SummaryQuoteKey key = new SummaryQuoteKey(holding.shortCode(), holding.stockName(), holding.marketScope(), holding.currencyCode());
            if (!quotes.containsKey(key)) {
                BigDecimal price = null;
                if (currentPrices != null) {
                    try {
                        var quote = currentPrices.latest(key.symbol(), key.name(), key.market(), key.currency());
                        if (quote != null && quote.price() != null && quote.price().signum() > 0) price = quote.price();
                    } catch (RuntimeException unavailable) {
                        // An unavailable quote uses the entered acquisition cost, never a stale saved quote.
                    }
                }
                quotes.put(key, price);
            }
            BigDecimal quantity = nonNegativeSummaryAmount(holding.quantity());
            BigDecimal average = nonNegativeSummaryAmount(holding.avgBuyPrice());
            BigDecimal price = quotes.get(key);
            BigDecimal fx = "KRW".equalsIgnoreCase(holding.currencyCode()) ? BigDecimal.ONE : holding.exchangeRate();
            if (price == null && quantity != null && average != null) costFallbackCount++;
            if (quantity == null || average == null || fx == null || fx.signum() <= 0) {
                complete = false;
                unknownCount++;
                continue;
            }
            purchase = purchase.add(quantity.multiply(average).multiply(fx));
            market = market.add(quantity.multiply(price == null ? average : price).multiply(fx));
        }
        BigDecimal profit = complete ? market.subtract(purchase) : null;
        BigDecimal rate = !complete ? null : purchase.signum() == 0 ? BigDecimal.ZERO
                : profit.multiply(BigDecimal.valueOf(100)).divide(purchase, 6, RoundingMode.HALF_UP);
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("accountDiv", div);
        result.put("plannedAmountKrw", planned);
        result.put("purchaseAmountKrw", complete ? purchase : null);
        result.put("remainingPlanKrw", complete && planned != null ? planned.subtract(purchase) : null);
        result.put("marketValueKrw", complete ? market : null);
        result.put("profitKrw", profit);
        result.put("profitRate", rate);
        result.put("costFallbackCount", costFallbackCount);
        result.put("unknownCount", unknownCount);
        result.put("holdingCount", holdings.size());
        return result;
    }

    private record SummaryQuoteKey(String symbol, String name, String market, String currency) {}

    private static BigDecimal nonNegativeSummaryAmount(BigDecimal value) {
        return value == null || value.signum() < 0 ? null : value;
    }

    @Transactional
    public boolean deleteAccount(long accountId, String accountDiv) {
        if (accountId <= 0) throw new IllegalArgumentException("삭제할 증권사를 확인해 주세요.");
        if (sales != null) sales.lockMutations();
        return repository.deactivateAccount(accountId, canonicalDiv(accountDiv, true));
    }

    @Transactional
    public long saveAccount(StockAccountRegistrationRequest request) {
        if (request == null) throw new IllegalArgumentException("저장할 증권사를 입력해 주세요.");
        String broker = clean(request.getBrokerName());
        require(broker, "증권사");
        if (broker.length() > 100) {
            throw new IllegalArgumentException("증권사는 100자 이내로 입력해 주세요.");
        }
        BigDecimal amount = request.getPrincipalKrw();
        if (request.isUpdatePrincipal() && amount != null) {
            if (amount.signum() < 0) throw new IllegalArgumentException("계획금액은 0 이상으로 입력해 주세요.");
            if (amount.stripTrailingZeros().scale() > 2 || amount.precision() - amount.scale() > 16) {
                throw new IllegalArgumentException("계획금액은 정수 16자리, 소수 둘째 자리까지 입력할 수 있습니다.");
            }
        }
        StockHoldingRequest row = new StockHoldingRequest();
        row.setBrokerName(broker);
        row.setAccountName("기본");
        row.setAccountDiv(canonicalDiv(request.getAccountDiv(), true));
        row.setAccountType("GENERAL");
        row.setMarketScope("BOTH");
        row.setCurrencyCode("KRW");
        if (sales != null) sales.lockMutations();
        return repository.saveRegisteredAccount(row, amount, request.isUpdatePrincipal());
    }

    @Transactional
    public long save(StockHoldingRequest row) {
        normalize(row);
        validate(row);
        if (currentPrices != null) {
            try {
                var quote = currentPrices.latest(row.getShortCode(), row.getStockName(), row.getMarketScope(), row.getCurrencyCode());
                row.setCurrentPrice(quote.price());
            } catch (IllegalArgumentException | IllegalStateException ex) { row.setCurrentPrice(null); }
        }
        if (!row.getShortCode().isBlank()) {
            String mappedName = repository.findStockName(row.getShortCode());
            if (mappedName != null) {
                row.setStockName(mappedName);
            } else if (row.getStockName().isBlank()) {
                throw new IllegalArgumentException("STOCK_MASTER에 없는 종목코드입니다: " + row.getShortCode());
            }
        }
        if (sales != null) sales.lockMutations();
        long accountId = repository.upsertAccount(row);
        if (sales != null) sales.assertHoldingCurrent(row.getHoldingId(), row.getExpectedQuantity());
        return repository.upsertHolding(accountId, row);
    }

    @Transactional
    public void delete(long holdingId) {
        if (sales != null) sales.lockMutations();
        repository.deleteHolding(holdingId);
    }

    public BigDecimal findPrincipal(String accountDiv) {
        return repository.findPrincipal(canonicalDiv(accountDiv, true));
    }

    public void savePrincipal(String accountDiv, BigDecimal principal) {
        String div = canonicalDiv(accountDiv, true);
        if (principal == null) {
            repository.deletePrincipal(div);
            return;
        }
        if (principal.signum() < 0) {
            throw new IllegalArgumentException("계획금액은 0 이상으로 입력해 주세요.");
        }
        repository.savePrincipal(div, principal);
    }

    @Transactional
    public void deleteAll(String accountDiv) {
        String div = canonicalDiv(accountDiv, false);
        if (sales != null) sales.lockMutations();
        if (div == null) {
            repository.deleteAllHoldings();
        } else {
            repository.deleteHoldingsByDiv(div);
        }
    }

    public List<Map<String, Object>> findSnapshots(String accountDiv) {
        String div = canonicalDiv(accountDiv, false);
        if (div != null && !repository.snapshotDivReady()) {
            div = null;
        }
        return repository.findSnapshots(div);
    }

    public Map<String, Object> findSnapshot(long snapshotId) {
        Map<String, Object> header = repository.findSnapshot(snapshotId);
        if (header == null) {
            return null;
        }
        Map<String, Object> result = new LinkedHashMap<>(header);
        result.put("lines", repository.findSnapshotLines(snapshotId));
        return result;
    }

    @Transactional
    public boolean deleteSnapshot(long snapshotId) {
        if (snapshotId <= 0) throw new IllegalArgumentException("올바른 스냅샷을 선택해 주세요.");
        if (repository.findSnapshot(snapshotId) == null) return false;
        repository.deleteSnapshot(snapshotId);
        return true;
    }

    @Transactional
    public Map<String, Object> createSnapshot(String note, String accountDiv) {
        return createSnapshot(note, accountDiv, null);
    }

    public record SnapshotProgress(int percent, int completed, int total, String message) {}

    private void reportSnapshotProgress(Consumer<SnapshotProgress> progress, int completed, int total, String message) {
        if (progress != null) progress.accept(new SnapshotProgress(total > 0 ? (int)Math.min(99, (long)completed * 100 / total) : 0, completed, total, message));
    }

    @Transactional
    public Map<String, Object> createSnapshot(String note, String accountDiv, Consumer<SnapshotProgress> progress) {
        reportSnapshotProgress(progress, 0, 0, "보유 내역을 확인하고 있습니다.");
        requireSnapshotDiv();
        if (!repository.snapshotPrincipalReady()) {
            throw new IllegalArgumentException("스냅샷 계획금액 저장 스키마가 준비되지 않았습니다. 서버 시작 로그의 스키마 업데이트 오류를 확인해 주세요.");
        }
        String div = canonicalDiv(accountDiv, true);
        // A snapshot records each physical holding once, even if a joined source repeats it.
        Map<Long, StockAccountHolding> uniqueHoldings = new LinkedHashMap<>();
        for (StockAccountHolding holding : repository.findAll(div)) {
            StockAccountHolding previous = uniqueHoldings.putIfAbsent(holding.holdingId(), holding);
            if (previous != null && !previous.equals(holding)) {
                throw new IllegalArgumentException("동일한 보유 종목 ID에 서로 다른 내역이 조회됩니다. 보유 내역을 확인해 주세요.");
            }
        }
        List<StockAccountHolding> holdings = new java.util.ArrayList<>(uniqueHoldings.values());
        // The final step is transaction confirmation; only the controller reports 100% after this method commits.
        int completed = 0, total = (currentPrices != null ? holdings.size() : 0) + holdings.size() + 2;
        reportSnapshotProgress(progress, completed, total, "보유 내역 " + holdings.size() + "개를 확인했습니다.");
        if (currentPrices != null) {
            for (int i = 0; i < holdings.size(); i++) {
                var h = holdings.get(i);
                BigDecimal price = null;
                try {
                    var quote = currentPrices.latest(h.shortCode(), h.stockName(), h.marketScope(), h.currencyCode());
                    price = quote.price();
                } catch (RuntimeException unavailable) {
                    // A snapshot preserves the holding even when its symbol or quote is unavailable.
                }
                holdings.set(i, new StockAccountHolding(h.holdingId(), h.accountId(), h.brokerName(), h.accountName(), h.accountType(), h.accountDiv(), h.marketScope(), h.investmentTerm(), h.shortCode(), h.stockName(), h.marketName(), h.currencyCode(), h.quantity(), h.avgBuyPrice(), price, h.exchangeRate(), h.memo(), h.registeredDate()));
                reportSnapshotProgress(progress, ++completed, total, "현재가 조회 " + (i + 1) + " / " + holdings.size() + "개");
            }
        }
        BigDecimal principal = repository.findRegisteredPrincipal(div);
        BigDecimal totalValue = BigDecimal.ZERO;
        BigDecimal totalCost = BigDecimal.ZERO;
        BigDecimal domestic = BigDecimal.ZERO;
        BigDecimal overseas = BigDecimal.ZERO;
        int unpricedCount = 0;
        BigDecimal[] marketValues = new BigDecimal[holdings.size()];
        BigDecimal[] marketKrw = new BigDecimal[holdings.size()];
        BigDecimal[] costKrw = new BigDecimal[holdings.size()];
        BigDecimal[] profitKrw = new BigDecimal[holdings.size()];
        for (int i = 0; i < holdings.size(); i++) {
            StockAccountHolding holding = holdings.get(i);
            BigDecimal quantity = nz(holding.quantity());
            BigDecimal average = nz(holding.avgBuyPrice());
            BigDecimal price = holding.currentPrice();
            BigDecimal fx = exchangeRate(holding);
            // Preserve CURRENT_PRICE as null; purchase cost is a valuation fallback, not a quote.
            BigDecimal market = quantity.multiply(price == null ? average : price);
            BigDecimal valueKrw = toKrw(holding, market, fx);
            BigDecimal cost = toKrw(holding, quantity.multiply(average), fx);
            marketValues[i] = money(market);
            marketKrw[i] = money(valueKrw);
            costKrw[i] = money(cost);
            profitKrw[i] = money(valueKrw.subtract(cost));
            if (price == null) unpricedCount++;
            totalValue = totalValue.add(valueKrw);
            totalCost = totalCost.add(cost);
            if ("OVERSEAS".equalsIgnoreCase(holding.marketScope())) {
                overseas = overseas.add(valueKrw);
            } else {
                domestic = domestic.add(valueKrw);
            }
        }
        BigDecimal profit = totalValue.subtract(totalCost);
        BigDecimal rate = totalCost.signum() == 0
                ? null
                : profit.multiply(BigDecimal.valueOf(100)).divide(totalCost, 6, RoundingMode.HALF_UP);
        String savedNote = note == null ? "" : note.trim();
        if (savedNote.length() > 500) {
            savedNote = savedNote.substring(0, 500);
        }
        reportSnapshotProgress(progress, completed, total, "스냅샷 요약을 저장하고 있습니다.");
        long snapshotId = repository.insertSnapshot(
                div,
                savedNote,
                holdings.size(),
                money(totalValue),
                money(totalCost),
                money(profit),
                rate,
                money(domestic),
                money(overseas),
                principal);
        reportSnapshotProgress(progress, ++completed, total, "스냅샷 요약 저장 완료");
        try {
            for (int i = 0; i < holdings.size(); i++) {
                repository.insertSnapshotLine(
                        snapshotId,
                        holdings.get(i),
                        marketValues[i],
                        marketKrw[i],
                        costKrw[i],
                        profitKrw[i]);
                reportSnapshotProgress(progress, ++completed, total, "보유 내역 저장 " + (i + 1) + " / " + holdings.size() + "개");
            }
        } catch (RuntimeException ex) {
            try { repository.deleteSnapshot(snapshotId); } catch (RuntimeException cleanupFailure) { ex.addSuppressed(cleanupFailure); }
            throw ex;
        }
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("snapshotId", snapshotId);
        result.put("accountDiv", div);
        result.put("holdingCount", holdings.size());
        result.put("unpricedCount", unpricedCount);
        result.put("costFallbackCount", unpricedCount);
        result.put("totalValueKrw", money(totalValue));
        result.put("profitKrw", money(profit));
        result.put("principalKrw", principal);
        reportSnapshotProgress(progress, completed, total, "저장 결과를 확인하고 있습니다.");
        return result;
    }

    private void normalize(StockHoldingRequest row) {
        row.setBrokerName(clean(row.getBrokerName()));
        // Account names are retained only on legacy rows and snapshot records.
        row.setAccountName("기본");
        row.setShortCode(clean(row.getShortCode()).toUpperCase());
        row.setStockName(clean(row.getStockName()));
        row.setAccountType(defaultText(row.getAccountType(), "GENERAL").toUpperCase());
        String div = canonicalDiv(row.getAccountDiv(), false);
        row.setAccountDiv(div == null ? "REAL" : div);
        row.setMarketScope(defaultText(row.getMarketScope(), "DOMESTIC").toUpperCase());
        row.setInvestmentTerm(defaultText(row.getInvestmentTerm(), "LONG").toUpperCase());
        row.setCurrencyCode(defaultText(row.getCurrencyCode(),
                "OVERSEAS".equals(row.getMarketScope()) ? "USD" : "KRW").toUpperCase());
        if (row.getExchangeRate() == null || row.getExchangeRate().signum() <= 0) {
            row.setExchangeRate("KRW".equals(row.getCurrencyCode()) ? BigDecimal.ONE : new BigDecimal("1300"));
        }
    }

    private void validate(StockHoldingRequest row) {
        require(row.getBrokerName(), "증권사");
        if (row.getBrokerName().length() > 100)
            throw new IllegalArgumentException("증권사는 100자 이내로 입력해 주세요.");
        if (row.getShortCode().isBlank() && row.getStockName().isBlank())
            throw new IllegalArgumentException("종목코드 또는 종목명 중 하나를 입력해 주세요.");
        if (!List.of("REAL", "SCENARIO").contains(row.getAccountDiv()))
            throw new IllegalArgumentException("계좌 구분은 실제 또는 가상이어야 합니다.");
        if (!List.of("DOMESTIC", "OVERSEAS").contains(row.getMarketScope()))
            throw new IllegalArgumentException("구분은 국내 또는 해외여야 합니다.");
        if (!List.of("LONG", "MEDIUM", "SHORT").contains(row.getInvestmentTerm()))
            throw new IllegalArgumentException("투자 기간은 장기, 중기 또는 단기여야 합니다.");
        if (row.getQuantity() == null || row.getQuantity().signum() < 0)
            throw new IllegalArgumentException("수량을 0 이상으로 입력해 주세요.");
        if (row.getAvgBuyPrice() == null || row.getAvgBuyPrice().signum() < 0)
            throw new IllegalArgumentException("평균단가를 0 이상으로 입력해 주세요.");
        if (row.getCurrentPrice() != null && row.getCurrentPrice().signum() < 0)
            throw new IllegalArgumentException("현재가를 0 이상으로 입력해 주세요.");
    }

    private void require(String value, String label) {
        if (value == null || value.isBlank()) throw new IllegalArgumentException(label + "을(를) 입력해 주세요.");
    }
    private void requireSnapshotDiv() {
        if (!repository.snapshotDivReady()) {
            throw new IllegalArgumentException(
                    "PORTFOLIO_SNAPSHOT에 ACCOUNT_DIV 컬럼이 없습니다. 테이블 소유 권한으로 "
                            + "ALTER TABLE PORTFOLIO_SNAPSHOT ADD COLUMN ACCOUNT_DIV VARCHAR(20) DEFAULT 'REAL' NOT NULL "
                            + "을 실행한 뒤 앱을 다시 시작해 주세요.");
        }
    }

    public static String canonicalDiv(String value, boolean required) {
        String cleaned = value == null ? "" : value.trim();
        if (cleaned.isEmpty()) {
            if (required) throw new IllegalArgumentException("계좌 구분이 필요합니다.");
            return null;
        }
        String upper = cleaned.toUpperCase(Locale.ROOT);
        if ("REAL".equals(upper) || "실제".equals(cleaned)) return "REAL";
        if ("SCENARIO".equals(upper) || "SENARIO".equals(upper) || "가상".equals(cleaned) || "시나리오".equals(cleaned)) return "SCENARIO";
        throw new IllegalArgumentException("계좌 구분은 실제 또는 가상이어야 합니다.");
    }

    private String clean(String value) { return value == null ? "" : value.trim(); }
    private String defaultText(String value, String fallback) {
        String cleaned = clean(value);
        return cleaned.isEmpty() ? fallback : cleaned;
    }

    private static BigDecimal nz(BigDecimal value) {
        return value == null ? BigDecimal.ZERO : value;
    }

    private static BigDecimal exchangeRate(StockAccountHolding holding) {
        if (holding.exchangeRate() != null && holding.exchangeRate().signum() > 0) {
            return holding.exchangeRate();
        }
        return "KRW".equalsIgnoreCase(holding.currencyCode()) ? BigDecimal.ONE : new BigDecimal("1300");
    }

    private static BigDecimal toKrw(StockAccountHolding holding, BigDecimal amount, BigDecimal rate) {
        if ("KRW".equalsIgnoreCase(holding.currencyCode())) {
            return amount;
        }
        return amount.multiply(rate);
    }

    private static BigDecimal money(BigDecimal value) {
        return value == null ? null : value.setScale(4, RoundingMode.HALF_UP);
    }
}

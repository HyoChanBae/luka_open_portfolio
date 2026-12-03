package com.example.service;

import com.example.model.StockAccountHolding;
import com.example.repository.LongInvestmentRepository;
import com.example.repository.StockAccountRepository;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.text.Normalizer;
import java.util.*;
import java.util.logging.Level;
import java.util.logging.Logger;

/** Owner-scoped, read-only view of actual holdings classified as long-term investments. */
@Service
public class LongInvestmentService {
    private static final Logger LOG = Logger.getLogger(LongInvestmentService.class.getName());
    private static final ObjectMapper JSON = new ObjectMapper();
    private static final BigDecimal MAX_TARGET = new BigDecimal("1000000000000");
    private static final String GOAL_UNAVAILABLE = "목표 저장 테이블이 준비되지 않았습니다. 제공된 DDL을 반영한 후 새로고침해 주세요.";
    private final StockAccountRepository accounts;
    private final StockCurrentPriceService prices;
    private final LongInvestmentRepository repository;

    public LongInvestmentService(StockAccountRepository accounts, StockCurrentPriceService prices,
                                 LongInvestmentRepository repository) {
        this.accounts = accounts;
        this.prices = prices;
        this.repository = repository;
    }

    public record StockGoalRequest(String stockKey, BigDecimal targetQuantity, BigDecimal targetYears,
                                  String sector, String memo) {}
    public record PortfolioGoalRequest(BigDecimal targetQuantity, BigDecimal targetYears) {}
    public record PortfolioGoal(BigDecimal targetQuantity, Integer targetYears) {}
    public record Holding(String stockKey, long holdingId, String stockName, String shortCode,
                          String marketScope, String currencyCode, BigDecimal quantity, BigDecimal averagePrice,
                          BigDecimal currentPrice, BigDecimal marketValue, BigDecimal marketValueKrw, BigDecimal costValue,
                          BigDecimal profit, BigDecimal profitRate, String quoteAsOf, int fallbackCount,
                          BigDecimal maxQuantity, String maxQuantityAt, String maxQuantitySource,
                          BigDecimal targetQuantity, Integer targetYears, String sector, String memo,
                          List<String> memos, List<String> brokers) {}
    public record Summary(String accountDiv, String investmentTerm, boolean goalSchemaReady, String goalMessage,
                          List<Holding> holdings, PortfolioGoal goal, BigDecimal totalQuantity,
                          boolean maxHistoryAvailable, String maxHistoryMessage) {}

    public Summary findSummary() {
        List<StockAccountHolding> rows = currentRows();
        NameResolver names = NameResolver.fromHoldings(rows);
        LinkedHashMap<String, Group> groups = groupCurrent(rows, names);
        Map<String, LongInvestmentRepository.Goal> goals = Map.of();
        PortfolioGoal portfolioGoal = new PortfolioGoal(null, null);
        boolean goalReady = false;
        String goalMessage = GOAL_UNAVAILABLE;
        try {
            goalReady = repository.goalsReady();
            if (goalReady) {
                goals = repository.stockGoals();
                LongInvestmentRepository.PortfolioGoal saved = repository.portfolioGoal();
                if (saved != null) portfolioGoal = new PortfolioGoal(saved.targetQuantity(), saved.targetYears());
                goalMessage = "";
            }
        } catch (RuntimeException ex) {
            LOG.log(Level.WARNING, "Long-investment goals could not be read", ex);
            goalReady = false;
            goals = Map.of();
            portfolioGoal = new PortfolioGoal(null, null);
            goalMessage = "목표 정보를 불러오지 못했습니다. 잠시 후 새로고침해 주세요.";
        }

        boolean historyAvailable = true;
        String historyMessage = "현재 보유 내역과 저장된 스냅샷에서 확인한 최대 수량입니다.";
        Map<String, Maximum> maxima = new HashMap<>();
        AliasLookup aliases = new AliasLookup(groups, names);
        for (Group group : groups.values()) {
            if (group.quantityKnown) maxima.put(group.key, new Maximum(group.quantity, null, "current"));
        }
        try {
            List<LongInvestmentRepository.SnapshotQuantity> snapshots = repository.snapshotQuantities();
            NameResolver historicalNames = names.copy();
            for (var row : snapshots) historicalNames.add(row.marketScope(), row.stockName(), row.shortCode());
            aliases = new AliasLookup(groups, historicalNames);
            addSnapshotMaxima(snapshots, aliases, maxima);
        } catch (RuntimeException ex) {
            LOG.log(Level.WARNING, "Long-investment snapshot quantities could not be read", ex);
            historyAvailable = false;
            historyMessage = "스냅샷 이력을 불러오지 못해 현재 보유 수량만 표시합니다.";
        }

        List<Holding> holdings = new ArrayList<>();
        BigDecimal totalQuantity = BigDecimal.ZERO;
        for (Group group : groups.values()) {
            BigDecimal quantity = group.quantityKnown ? group.quantity : null;
            BigDecimal cost = group.costKnown ? group.cost : null;
            BigDecimal average = quantity != null && quantity.signum() > 0 && cost != null
                    ? cost.divide(quantity, 12, RoundingMode.HALF_UP) : null;
            BigDecimal currentPrice = null;
            String quoteAsOf = null;
            try {
                StockCurrentPriceService.Quote quote = prices.latest(group.code, group.name, group.market, group.currency);
                if (quote != null && quote.price() != null && quote.price().signum() > 0
                        && group.currency.equals(text(quote.currency())) && quote.asOf() != null && !quote.asOf().isBlank()) {
                    currentPrice = quote.price();
                    quoteAsOf = quote.asOf();
                }
            } catch (RuntimeException ex) {
                // A missing quote must not hide holdings or reuse an old stored current price.
                LOG.log(Level.FINE, "Current quote unavailable for " + group.key, ex);
            }
            BigDecimal marketValue = currentPrice != null && quantity != null ? currentPrice.multiply(quantity) : cost;
            BigDecimal marketValueKrw = currentPrice != null
                    ? (group.quantityFxKnown ? currentPrice.multiply(group.quantityFx) : null)
                    : (group.costKrwKnown ? group.costKrw : null);
            BigDecimal profit = marketValue != null && cost != null ? marketValue.subtract(cost) : null;
            BigDecimal profitRate = profit != null && cost.signum() > 0
                    ? profit.multiply(new BigDecimal("100")).divide(cost, 8, RoundingMode.HALF_UP) : null;
            LongInvestmentRepository.Goal goal = aliases.goalFor(group, goals);
            Maximum maximum = maxima.get(group.key);
            holdings.add(new Holding(group.key, group.firstId, group.name, group.code, group.market, group.currency,
                    quantity, average, currentPrice, marketValue, marketValueKrw, cost, profit, profitRate, quoteAsOf,
                    currentPrice == null ? group.rowCount : 0,
                    maximum == null ? null : maximum.quantity, maximum == null ? null : maximum.at,
                    maximum == null ? null : maximum.source,
                    goal == null ? null : goal.targetQuantity(), goal == null ? null : goal.targetYears(),
                    goal == null ? null : goal.sector(), goal == null ? null : goal.memo(),
                    List.copyOf(group.memos), List.copyOf(group.brokers)));
            totalQuantity = totalQuantity != null && quantity != null ? totalQuantity.add(quantity) : null;
        }
        return new Summary("REAL", "LONG", goalReady, goalMessage, List.copyOf(holdings), portfolioGoal,
                totalQuantity, historyAvailable, historyMessage);
    }

    public void saveStockGoal(StockGoalRequest request) {
        if (request == null) throw new GoalValidationException("저장할 목표를 입력해 주세요.");
        BigDecimal target = targetQuantity(request.targetQuantity());
        Integer years = targetYears(request.targetYears());
        String sector = boundedText(request.sector(), 100, "섹터");
        String memo = boundedText(request.memo(), 2000, "메모");
        List<StockAccountHolding> rows = currentRows();
        String key = request.stockKey();
        if (key == null || !key.matches("[a-f0-9]{64}") || !groupCurrent(rows, NameResolver.fromHoldings(rows)).containsKey(key)) {
            throw new GoalValidationException("현재 실제계좌의 장기 보유 종목을 선택해 주세요.");
        }
        requireGoalsReady();
        repository.saveStockGoal(key, target, years, sector, memo);
    }

    public void savePortfolioGoal(PortfolioGoalRequest request) {
        if (request == null) throw new GoalValidationException("저장할 목표를 입력해 주세요.");
        BigDecimal target = targetQuantity(request.targetQuantity());
        Integer years = targetYears(request.targetYears());
        requireGoalsReady();
        repository.savePortfolioGoal(target, years);
    }

    private void requireGoalsReady() {
        if (!repository.goalsReady()) throw new GoalSchemaUnavailableException();
    }
    public static class GoalSchemaUnavailableException extends IllegalStateException {
        public GoalSchemaUnavailableException() { super(GOAL_UNAVAILABLE); }
    }
    public static class GoalValidationException extends IllegalArgumentException {
        public GoalValidationException(String message) { super(message); }
    }

    private static BigDecimal targetQuantity(BigDecimal value) {
        if (value == null) return null;
        if (value.signum() < 0 || value.compareTo(MAX_TARGET) > 0 || value.stripTrailingZeros().scale() > 8)
            throw new GoalValidationException("목표 주식 수는 0 이상 1조 이하, 소수점 8자리까지 입력해 주세요.");
        return value;
    }
    private static Integer targetYears(BigDecimal value) {
        if (value == null) return null;
        try {
            int years = value.intValueExact();
            if (years < 0 || years > 100) throw new ArithmeticException();
            return years;
        } catch (ArithmeticException ex) {
            throw new GoalValidationException("장기 투자 연수는 0부터 100까지의 정수로 입력해 주세요.");
        }
    }
    private static String boundedText(String value, int limit, String label) {
        if (value == null) return null;
        String trimmed = value.trim();
        if (trimmed.length() > limit) throw new GoalValidationException(label + "는 " + limit + "자 이내로 입력해 주세요.");
        return trimmed.isEmpty() ? null : trimmed;
    }

    private List<StockAccountHolding> currentRows() {
        LinkedHashMap<Long, StockAccountHolding> unique = new LinkedHashMap<>();
        for (StockAccountHolding row : accounts.findAll("REAL")) {
            if (row == null || !"REAL".equals(text(row.accountDiv())) || !"LONG".equals(text(row.investmentTerm()))) continue;
            StockAccountHolding previous = unique.putIfAbsent(row.holdingId(), row);
            if (previous != null && !previous.equals(row)) throw new IllegalStateException("중복 보유 내역의 값이 서로 다릅니다.");
        }
        return new ArrayList<>(unique.values());
    }

    private static LinkedHashMap<String, Group> groupCurrent(List<StockAccountHolding> rows, NameResolver names) {
        LinkedHashMap<String, Group> groups = new LinkedHashMap<>();
        for (StockAccountHolding row : rows) {
            Identity identity = identity(row.marketScope(), row.shortCode(), row.stockName(), row.currencyCode(), names);
            String key = identity.key();
            Group group = groups.computeIfAbsent(key, ignored -> new Group(identity, row));
            group.rowCount++;
            BigDecimal quantity = row.quantity(), average = row.avgBuyPrice();
            // Match the investment-record cards' entered exchange-rate basis, without another FX lookup.
            BigDecimal fx = "KRW".equals(identity.currency) ? BigDecimal.ONE : row.exchangeRate();
            if (quantity == null || quantity.signum() < 0) {
                group.quantityKnown = false;
                group.costKnown = false;
                group.quantityFxKnown = false;
                group.costKrwKnown = false;
            } else {
                group.quantity = group.quantity.add(quantity);
                if (average == null || average.signum() < 0) group.costKnown = false;
                else group.cost = group.cost.add(quantity.multiply(average));
                if (fx == null || fx.signum() <= 0) {
                    group.quantityFxKnown = false;
                    group.costKrwKnown = false;
                } else {
                    BigDecimal convertedQuantity = quantity.multiply(fx);
                    group.quantityFx = group.quantityFx.add(convertedQuantity);
                    if (average == null || average.signum() < 0) group.costKrwKnown = false;
                    else group.costKrw = group.costKrw.add(convertedQuantity.multiply(average));
                }
            }
            addText(group.memos, row.memo());
            addText(group.brokers, row.brokerName());
            if (!name(row.stockName()).isEmpty()) group.names.add(name(row.stockName()));
        }
        return groups;
    }

    private static void addSnapshotMaxima(List<LongInvestmentRepository.SnapshotQuantity> rows,
                                          AliasLookup aliases, Map<String, Maximum> maxima) {
        Map<Long, Map<String, SnapshotTotal>> snapshots = new LinkedHashMap<>();
        for (var row : rows) {
            Group current = aliases.match(row.marketScope(), row.shortCode(), row.stockName(), row.currencyCode());
            if (current == null) continue;
            String key = current.key;
            SnapshotTotal total = snapshots.computeIfAbsent(row.snapshotId(), ignored -> new LinkedHashMap<>())
                    .computeIfAbsent(key, ignored -> new SnapshotTotal(row.snapshotAt()));
            if (row.quantity() == null || row.quantity().signum() < 0) total.known = false;
            else total.quantity = total.quantity.add(row.quantity());
        }
        for (Map<String, SnapshotTotal> snapshot : snapshots.values()) for (var entry : snapshot.entrySet()) {
            SnapshotTotal total = entry.getValue();
            if (!total.known) continue;
            Maximum old = maxima.get(entry.getKey());
            int comparison = old == null ? 1 : total.quantity.compareTo(old.quantity);
            boolean datedTie = comparison == 0 && total.at != null && !total.at.isBlank()
                    && (old.at == null || total.at.compareTo(old.at) < 0);
            if (comparison > 0 || datedTie) maxima.put(entry.getKey(), new Maximum(total.quantity, total.at, "snapshot"));
        }
    }

    private static void addText(Set<String> values, String value) {
        if (value != null && !value.isBlank()) values.add(value.trim());
    }
    private static String text(String value) {
        return Normalizer.normalize(value == null ? "" : value, Normalizer.Form.NFKC).strip().toUpperCase(Locale.ROOT);
    }
    private static String name(String value) { return text(value).replaceAll("(?U)\\s+", ""); }
    private static String code(String market, String value) {
        String result = text(value).replaceAll("(?U)\\s+", "");
        if ("DOMESTIC".equals(text(market))) {
            result = result.replaceFirst("^(?:KRX|KOSPI|KOSDAQ):", "");
            if (result.matches("A?\\d{6}(?:\\.KS|\\.KQ)?")) return result.replaceFirst("^A", "").replaceFirst("\\.(?:KS|KQ)$", "");
        } else result = result.replaceFirst("^(?:NASDAQ|NYSE|AMEX|BATS|NYSEARCA|ARCA|CBOE):", "");
        return result;
    }
    private static Identity identity(String market, String rawCode, String rawName, String currency, NameResolver names) {
        String normalizedMarket = text(market), normalizedCode = code(market, rawCode), normalizedName = name(rawName);
        if (normalizedCode.isEmpty()) normalizedCode = names.resolve(normalizedMarket, normalizedName);
        return new Identity(normalizedMarket, normalizedCode, normalizedName, text(currency));
    }
    private record Identity(String market, String code, String name, String currency) {
        String key() {
            try {
                String canonical = JSON.writeValueAsString(List.of("REAL", "LONG", market,
                        code.isEmpty() ? "name" : "code", code.isEmpty() ? name : code, currency));
                return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(canonical.getBytes(StandardCharsets.UTF_8)));
            } catch (JsonProcessingException | NoSuchAlgorithmException ex) { throw new IllegalStateException(ex); }
        }
    }
    private static class NameResolver {
        private final Map<String, Set<String>> codes = new HashMap<>();
        static NameResolver fromHoldings(List<StockAccountHolding> rows) {
            NameResolver result = new NameResolver();
            rows.forEach(row -> result.add(row.marketScope(), row.stockName(), row.shortCode()));
            return result;
        }
        void add(String market, String rawName, String rawCode) {
            String code = code(market, rawCode), name = name(rawName);
            if (!code.isEmpty() && !name.isEmpty()) codes.computeIfAbsent(text(market) + "\u0000" + name, ignored -> new HashSet<>()).add(code);
        }
        String resolve(String market, String name) {
            Set<String> found = codes.get(market + "\u0000" + name);
            return found != null && found.size() == 1 ? found.iterator().next() : "";
        }
        boolean ambiguous(String market, String name) {
            Set<String> found = codes.get(market + "\u0000" + name);
            return found != null && found.size() > 1;
        }
        NameResolver copy() {
            NameResolver copy = new NameResolver();
            codes.forEach((key, value) -> copy.codes.put(key, new HashSet<>(value)));
            return copy;
        }
    }
    private static class Group {
        final String key, code, name, market, currency;
        final long firstId;
        final Set<String> memos = new LinkedHashSet<>(), brokers = new LinkedHashSet<>();
        final Set<String> names = new LinkedHashSet<>();
        BigDecimal quantity = BigDecimal.ZERO, cost = BigDecimal.ZERO;
        BigDecimal quantityFx = BigDecimal.ZERO, costKrw = BigDecimal.ZERO;
        boolean quantityKnown = true, costKnown = true;
        boolean quantityFxKnown = true, costKrwKnown = true;
        int rowCount;
        Group(Identity identity, StockAccountHolding first) {
            key = identity.key(); code = identity.code; market = identity.market; currency = identity.currency;
            name = first.stockName() == null || first.stockName().isBlank() ? code : first.stockName().trim();
            firstId = first.holdingId();
        }
    }
    private record AliasName(String market, String name, String currency) {}

    /** Links recorded aliases to the current row identity without merging ambiguous names. */
    private static class AliasLookup {
        final Map<String, Group> groups;
        final NameResolver names;
        final Map<AliasName, Set<Group>> namedGroups = new HashMap<>();
        AliasLookup(Map<String, Group> groups, NameResolver names) {
            this.groups = groups;
            this.names = names;
            for (Group group : groups.values()) for (String name : group.names)
                namedGroups.computeIfAbsent(new AliasName(group.market, name, group.currency), ignored -> new HashSet<>()).add(group);
        }
        boolean unambiguous(Group group, String name) {
            Set<Group> found = namedGroups.get(new AliasName(group.market, name, group.currency));
            return found != null && found.size() == 1 && found.contains(group) && !names.ambiguous(group.market, name);
        }
        Group match(String market, String rawCode, String rawName, String currency) {
            Identity identity = identity(market, rawCode, rawName, currency, names);
            Group direct = groups.get(identity.key());
            if (direct != null) return direct;
            Set<Group> candidates = namedGroups.get(new AliasName(identity.market, identity.name, identity.currency));
            if (candidates == null || candidates.size() != 1) return null;
            Group candidate = candidates.iterator().next();
            if (!unambiguous(candidate, identity.name)) return null;
            String knownCode = names.resolve(identity.market, identity.name);
            if (!knownCode.equals(identity.code) || (!candidate.code.isEmpty() && !candidate.code.equals(identity.code))) return null;
            return candidate;
        }
        LongInvestmentRepository.Goal goalFor(Group group, Map<String, LongInvestmentRepository.Goal> saved) {
            Map<String, Boolean> keys = new LinkedHashMap<>();
            keys.put(group.key, !group.code.isEmpty());
            for (String name : group.names) {
                if (!unambiguous(group, name)) continue;
                keys.put(new Identity(group.market, "", name, group.currency).key(), false);
                String knownCode = names.resolve(group.market, name);
                if (!knownCode.isEmpty() && (group.code.isEmpty() || group.code.equals(knownCode)))
                    keys.put(new Identity(group.market, knownCode, name, group.currency).key(), true);
            }
            LongInvestmentRepository.Goal selected = null;
            boolean selectedCode = false;
            for (var candidate : keys.entrySet()) {
                LongInvestmentRepository.Goal goal = saved.get(candidate.getKey());
                if (goal == null) continue;
                int age = selected == null ? 1 : safeTime(goal.updatedAt()).compareTo(safeTime(selected.updatedAt()));
                boolean winsTie = age == 0 && ((candidate.getValue() && !selectedCode)
                        || (candidate.getValue() == selectedCode && goal.stockKey().compareTo(selected.stockKey()) < 0));
                if (age > 0 || winsTie) { selected = goal; selectedCode = candidate.getValue(); }
            }
            return selected;
        }
        private static String safeTime(String value) { return value == null ? "" : value; }
    }
    private record Maximum(BigDecimal quantity, String at, String source) {}
    private static class SnapshotTotal {
        final String at;
        BigDecimal quantity = BigDecimal.ZERO;
        boolean known = true;
        SnapshotTotal(String at) { this.at = at == null || at.isBlank() ? null : at; }
    }
}

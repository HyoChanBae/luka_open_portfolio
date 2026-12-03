package com.example.service;

import com.example.api.StockSaleRequest;
import com.example.model.StockSale;
import com.example.repository.StockSaleRepository;
import com.example.repository.StockSaleRepository.Lot;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.annotation.JsonFormat;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.security.MessageDigest;
import java.text.Normalizer;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.*;
import java.util.regex.Pattern;

@Service
public class StockSaleService {
    private static final ZoneId KOREA = ZoneId.of("Asia/Seoul");
    private static final Pattern DOMESTIC = Pattern.compile("^(?:(?:KRX|KOSPI|KOSDAQ):)?A?(\\d{6})(?:\\.K[QS])?$");
    private static final Comparator<Lot> NEWEST = Comparator.comparing(Lot::createdAt,
            Comparator.nullsLast(Comparator.reverseOrder())).thenComparing(Comparator.comparingLong(Lot::holdingId).reversed());
    private final StockSaleRepository repository;
    public StockSaleService(StockSaleRepository repository) { this.repository = repository; }

    public record LotOption(long holdingId, String brokerName, @JsonFormat(shape=JsonFormat.Shape.STRING) BigDecimal quantity,
            BigDecimal avgBuyPrice, BigDecimal exchangeRate, String registeredDate) {}
    public record Group(long holdingId, String stockName, String shortCode, String currencyCode,
            String marketScope, String accountDiv, @JsonFormat(shape=JsonFormat.Shape.STRING) BigDecimal quantity, List<LotOption> lots) {}
    private record Identity(Lot lot, String market, String code, String name, String currency) {}
    private record Instrument(String market, String kind, String identity, String currency) {}

    public Map<String, Object> options(String div) {
        String division = StockAccountService.canonicalDiv(div, true);
        List<Group> groups = group(repository.lots(division)).values().stream().map(lots -> option(lots, division)).toList();
        return Map.of("groups", groups);
    }
    public Map<String, Object> history(String div) {
        return Map.of("sales", repository.history(StockAccountService.canonicalDiv(div, true)));
    }

    @Transactional
    public StockSale sell(StockSaleRequest input) {
        StockSaleRequest request = normalize(input);
        String fingerprint = fingerprint(request);
        repository.lockMutations();
        var saved = repository.byRequest(request.requestId());
        if (saved != null) {
            if (!fingerprint.equals(saved.fingerprint())) throw new IllegalArgumentException("동일 요청 번호로 다른 매도를 실행할 수 없습니다. 다시 입력해 주세요.");
            return saved.sale();
        }
        if (LocalDateTime.parse(request.executedAt()).isAfter(LocalDateTime.now(KOREA).plusMinutes(1)))
            throw new IllegalArgumentException("미래 시각의 매도는 기록할 수 없습니다.");
        var groups = group(repository.lots(request.accountDiv()));
        List<Lot> lots = groups.values().stream().filter(items -> items.stream()
                .anyMatch(lot -> lot.holdingId() == request.holdingId())).findFirst()
                .orElseThrow(() -> new IllegalArgumentException("매도할 보유 종목이 없거나 변경되었습니다. 새로고침해 주세요."));
        Group instrument = option(lots, request.accountDiv());
        if (request.quantity().compareTo(instrument.quantity()) > 0)
            throw new IllegalArgumentException("매도 수량이 보유 수량 " + instrument.quantity().stripTrailingZeros().toPlainString() + "주를 초과합니다.");
        if ("KRW".equals(instrument.currencyCode()) && request.exchangeRate().compareTo(BigDecimal.ONE) != 0)
            throw new IllegalArgumentException("KRW 거래의 환율은 1이어야 합니다.");

        BigDecimal needed = request.quantity(), nativeGain = BigDecimal.ZERO, krwGain = BigDecimal.ZERO;
        List<StockSale.Allocation> allocations = new ArrayList<>();
        // Complete all validation/calculation before issuing the first business write.
        for (Lot lot : lots) {
            if (needed.signum() == 0) break;
            if (lot.avgBuyPrice() == null || lot.avgBuyPrice().signum() < 0
                    || (!"KRW".equals(instrument.currencyCode()) && (lot.exchangeRate() == null || lot.exchangeRate().signum() <= 0)))
                throw new IllegalArgumentException("보유 내역의 구매가와 매수 환율을 먼저 확인해 주세요: " + lot.stockName());
            BigDecimal sold = needed.min(lot.quantity()), remaining = lot.quantity().subtract(sold);
            BigDecimal buyFx = "KRW".equals(instrument.currencyCode()) ? BigDecimal.ONE : lot.exchangeRate();
            BigDecimal proceeds = sold.multiply(request.price()), cost = sold.multiply(lot.avgBuyPrice());
            BigDecimal gain = proceeds.subtract(cost), converted = proceeds.multiply(request.exchangeRate()).subtract(cost.multiply(buyFx));
            allocations.add(new StockSale.Allocation(lot.holdingId(), lot.accountId(), lot.brokerName(), lot.registeredDate(),
                    lot.quantity(), sold, remaining, remaining.signum() == 0, lot.avgBuyPrice(), buyFx, gain, converted));
            nativeGain = nativeGain.add(gain); krwGain = krwGain.add(converted); needed = needed.subtract(sold);
        }
        if (needed.signum() != 0) throw new IllegalStateException("보유 수량이 변경되었습니다. 새로고침해 주세요.");
        StockSale sale = new StockSale(UUID.randomUUID().toString(), request.requestId(), request.accountDiv(),
                instrument.stockName(), instrument.shortCode(), instrument.marketScope(), instrument.currencyCode(),
                request.quantity(), request.price(), request.exchangeRate(), request.executedAt(), LocalDateTime.now(KOREA).toString(),
                instrument.quantity().subtract(request.quantity()), nativeGain,
                "USD".equals(instrument.currencyCode()) ? nativeGain : null, krwGain, List.copyOf(allocations));
        for (int index = 0; index < allocations.size(); index++) repository.consume(lots.get(index), allocations.get(index).remainingQuantity());
        repository.save(fingerprint, sale);
        return sale;
    }

    private static Map<Instrument, List<Lot>> group(List<Lot> source) {
        List<Identity> identities = new ArrayList<>();
        Map<List<String>, Set<String>> names = new HashMap<>();
        Set<Long> ids = new HashSet<>();
        for (Lot lot : source) {
            if (!ids.add(lot.holdingId())) throw new IllegalStateException("중복된 보유 번호를 확인해 주세요.");
            if (lot.quantity() == null || lot.quantity().signum() < 0) throw new IllegalArgumentException("보유 수량을 확인해 주세요: " + lot.stockName());
            if (lot.quantity().signum() == 0) continue;
            if (lot.quantity().stripTrailingZeros().scale() > 8)
                throw new IllegalArgumentException("보유 수량은 소수 8자리까지 매도할 수 있습니다. 아래 보유 내역을 확인해 주세요: " + lot.stockName());
            String market = "OVERSEAS".equals(lot.marketScope()) ? "OVERSEAS" : "DOMESTIC";
            String currency = text(lot.currencyCode());
            if (!Set.of("KRW", "USD", "JPY", "CNY", "EUR").contains(currency))
                throw new IllegalArgumentException("보유 내역의 통화를 확인해 주세요: " + lot.stockName());
            String code = text(lot.shortCode()), name = text(lot.stockName()).replaceAll("\\s+", "");
            if ("DOMESTIC".equals(market)) {
                var match = DOMESTIC.matcher(code); if (match.matches()) code = match.group(1);
            } else code = code.replaceFirst("^(?:NASDAQ|NYSE|AMEX|BATS|NYSEARCA|ARCA|CBOE):", "");
            if (code.isEmpty() && name.isEmpty()) continue;
            if (!code.isEmpty() && !name.isEmpty()) names.computeIfAbsent(List.of(market, name), key -> new HashSet<>()).add(code);
            identities.add(new Identity(lot, market, code, name, currency));
        }
        Map<Instrument, List<Lot>> result = new LinkedHashMap<>();
        for (Identity identity : identities) {
            String code = identity.code(); var known = names.get(List.of(identity.market(), identity.name()));
            if (code.isEmpty() && known != null && known.size() == 1) code = known.iterator().next();
            Instrument key = new Instrument(identity.market(), code.isEmpty() ? "name" : "code", code.isEmpty() ? identity.name() : code, identity.currency());
            result.computeIfAbsent(key, ignored -> new ArrayList<>()).add(identity.lot());
        }
        result.values().forEach(lots -> lots.sort(NEWEST));
        return result;
    }
    private static Group option(List<Lot> lots, String div) {
        Lot newest = lots.get(0);
        String name = lots.stream().map(Lot::stockName).filter(value -> value != null && !value.isBlank()).findFirst().orElse(newest.shortCode());
        String code = lots.stream().map(Lot::shortCode).filter(value -> value != null && !value.isBlank()).findFirst().orElse("");
        return new Group(newest.holdingId(), name, code, text(newest.currencyCode()), "OVERSEAS".equals(newest.marketScope()) ? "OVERSEAS" : "DOMESTIC", div,
                lots.stream().map(Lot::quantity).reduce(BigDecimal.ZERO, BigDecimal::add),
                lots.stream().map(lot -> new LotOption(lot.holdingId(), lot.brokerName(), lot.quantity(), lot.avgBuyPrice(), lot.exchangeRate(), lot.registeredDate())).toList());
    }
    private static StockSaleRequest normalize(StockSaleRequest value) {
        if (value == null) throw new IllegalArgumentException("매도 내용을 입력해 주세요.");
        String id = value.requestId() == null ? "" : value.requestId().trim();
        try { if (!UUID.fromString(id).toString().equalsIgnoreCase(id)) throw new IllegalArgumentException(); }
        catch (Exception e) { throw new IllegalArgumentException("매도 요청 번호가 올바르지 않습니다. 새로고침해 주세요."); }
        if (value.holdingId() == null || value.holdingId() <= 0 || value.holdingId() > 9007199254740991L)
            throw new IllegalArgumentException("매도할 종목을 선택해 주세요.");
        LocalDateTime time;
        try { time = LocalDateTime.parse(value.executedAt().trim().replace(' ', 'T')); }
        catch (Exception e) { throw new IllegalArgumentException("체결일시를 한국시간으로 입력해 주세요."); }
        return new StockSaleRequest(id.toLowerCase(Locale.ROOT), value.holdingId(), StockAccountService.canonicalDiv(value.accountDiv(), true),
                number(value.quantity(), "매도 수량", true), number(value.price(), "매도가", false),
                number(value.exchangeRate(), "매도 환율", true), time.toString());
    }
    private static BigDecimal number(BigDecimal value, String name, boolean positive) {
        if (value == null || (positive ? value.signum() <= 0 : value.signum() < 0))
            throw new IllegalArgumentException(name + "을(를) " + (positive ? "0보다 크게" : "0 이상으로") + " 입력해 주세요.");
        BigDecimal canonical = value.stripTrailingZeros();
        if (canonical.scale() > 8 || canonical.precision() - canonical.scale() > 12)
            throw new IllegalArgumentException(name + "은 정수 12자리, 소수 8자리까지 입력할 수 있습니다.");
        return canonical;
    }
    private static String fingerprint(StockSaleRequest value) {
        try { return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(new ObjectMapper().writeValueAsBytes(value))); }
        catch (Exception e) { throw new IllegalStateException("매도 요청을 확인하지 못했습니다.", e); }
    }
    private static String text(String value) { return Normalizer.normalize(value == null ? "" : value, Normalizer.Form.NFKC).trim().toUpperCase(Locale.ROOT); }
}

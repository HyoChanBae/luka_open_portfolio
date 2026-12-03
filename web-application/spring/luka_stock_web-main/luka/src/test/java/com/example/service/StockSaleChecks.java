package com.example.service;

import com.example.api.StockSaleRequest;
import com.example.model.StockSale;
import com.example.repository.StockSaleRepository;
import com.example.repository.StockSaleRepository.Lot;
import java.math.BigDecimal;
import java.time.Instant;
import java.util.*;

/** Exercises multi-lot LIFO, currency costs and durable retries without any real database. */
public class StockSaleChecks {
    private static BigDecimal d(String value) { return new BigDecimal(value); }
    private static void check(boolean value, String reason) { if (!value) throw new AssertionError(reason); }
    private static void eq(String expected, BigDecimal actual) { check(d(expected).compareTo(actual) == 0, expected + " != " + actual); }
    private static void reject(Runnable work, String reason) {
        try { work.run(); throw new AssertionError("Expected: " + reason); }
        catch (IllegalArgumentException expected) { check(expected.getMessage().contains(reason), expected.getMessage()); }
    }
    private static Lot lot(long id, String code, String name, String qty, String price, String fx, String at) {
        return new Lot(id, 100 + id, "증권사" + id, "REAL", name, code, "OVERSEAS", "USD", d(qty), d(price), d(fx), at == null ? null : Instant.parse(at));
    }
    private static StockSaleRequest request(long anchor, String qty) {
        return new StockSaleRequest(UUID.randomUUID().toString(), anchor, "REAL", d(qty), d("40"), d("1600"), "2026-11-05T12:00:00");
    }
    private static class Memory extends StockSaleRepository {
        final List<Lot> lots = new ArrayList<>(); final List<Long> consumed = new ArrayList<>();
        final Map<String, Saved> saved = new LinkedHashMap<>(); int locks;
        Memory(Lot... source) { super(null); lots.addAll(List.of(source)); }
        @Override public void lockMutations() { locks++; }
        @Override public List<Lot> lots(String div) { return lots.stream().filter(lot -> lot.accountDiv().equals(div)).toList(); }
        @Override public Saved byRequest(String id) { return saved.get(id); }
        @Override public void save(String fingerprint, StockSale sale) { saved.put(sale.requestId(), new Saved(fingerprint, sale)); }
        @Override public List<StockSale> history(String div) { return saved.values().stream().map(Saved::sale).filter(sale -> sale.accountDiv().equals(div)).toList(); }
        @Override public void consume(Lot lot, BigDecimal remaining) {
            consumed.add(lot.holdingId()); lots.remove(lot);
            if (remaining.signum() > 0) lots.add(new Lot(lot.holdingId(), lot.accountId(), lot.brokerName(), lot.accountDiv(), lot.stockName(), lot.shortCode(), lot.marketScope(), lot.currencyCode(), remaining, lot.avgBuyPrice(), lot.exchangeRate(), lot.createdAt()));
        }
    }
    @SuppressWarnings("unchecked") private static List<StockSaleService.Group> options(StockSaleService service) { return (List<StockSaleService.Group>) service.options("REAL").get("groups"); }
    public static void main(String[] args) throws Exception {
        Memory db = new Memory(lot(11,"IONQ","아이온큐","10","10","1300","2026-11-01T00:00:00Z"),
                lot(21,"NYSE:IONQ","아이온큐","4","30","1500","2026-11-04T00:00:00Z"),
                lot(22,"","아이 온 큐","3","20","1400","2026-11-04T00:00:00Z"));
        StockSaleService service = new StockSaleService(db);
        var grouped = options(service);
        check(grouped.size() == 1, "name-only and exchange-prefixed lots join one unambiguous instrument");
        eq("17", grouped.get(0).quantity()); check(grouped.get(0).holdingId() == 22, "equal timestamps choose larger ID first");
        check(grouped.get(0).lots().stream().map(StockSaleService.LotOption::holdingId).toList().equals(List.of(22L,21L,11L)), "options and execution share newest-first order");
        reject(() -> service.sell(request(22,"18")), "초과"); check(db.consumed.isEmpty() && db.saved.isEmpty(), "oversell never changes holdings or audit");
        var request = request(22,"5"); var sold = service.sell(request);
        check(db.consumed.equals(List.of(22L,21L)), "newest lot is deleted then preceding lot is partially consumed");
        eq("12",sold.remainingQuantity()); eq("80",sold.realizedUsd()); eq("146000",sold.realizedKrw());
        check(sold.allocations().get(0).deleted() && !sold.allocations().get(1).deleted(), "physical deletion flags match remaining quantities");
        eq("3",sold.allocations().get(0).originalQuantity()); eq("2",sold.allocations().get(1).soldQuantity());
        check(db.lots.stream().noneMatch(lot -> lot.holdingId()==22), "fully sold lot no longer appears in grid source");
        var partial = db.lots.stream().filter(lot -> lot.holdingId()==21).findFirst().orElseThrow();
        eq("2", partial.quantity()); check(partial.createdAt().equals(Instant.parse("2026-11-04T00:00:00Z")), "partial sale preserves original registration time");
        check(service.sell(request) == sold && db.consumed.size()==2, "same request returns durable sale after original anchor was deleted");
        reject(() -> service.sell(new StockSaleRequest(request.requestId(),22L,"REAL",d("4"),d("40"),d("1600"),request.executedAt())), "동일 요청");
        reject(() -> service.sell(request(22,"1")), "없거나 변경");
        var close = request(21,"12"); var closed=service.sell(close);
        eq("0", closed.remainingQuantity()); check(db.lots.isEmpty(), "full sale removes every input row");
        check(service.sell(close)==closed && db.saved.size()==2, "full-stock deletion is retry-safe");
        check(((List<?>)service.history("REAL").get("sales")).size()==2, "audits survive all holding deletions");

        Memory subsecond = new Memory(lot(99,"IONQ","아이온큐","1","10","1300","2026-11-04T00:00:00.100Z"), lot(1,"IONQ","아이온큐","1","10","1300","2026-11-04T00:00:00.200Z"),lot(100,"IONQ","아이온큐","1","10","1300",null));
        var subsecondService=new StockSaleService(subsecond);
        check(options(subsecondService).get(0).lots().stream().map(StockSaleService.LotOption::holdingId).toList().equals(List.of(1L,99L,100L)), "raw timestamp precision wins before ID; unknown dates last");
        var fractional=subsecondService.sell(request(1,"0.125"));eq("2.875",fractional.remainingQuantity());eq("0.875",fractional.allocations().get(0).remainingQuantity());

        Memory ambiguous=new Memory(lot(1,"AAA","동명","1","1","1",null),lot(2,"BBB","동명","1","1","1",null),lot(3,"","동명","1","1","1",null));
        check(options(new StockSaleService(ambiguous)).size()==3,"ambiguous name-only lots never join a different ticker");
        Memory domestic=new Memory(new Lot(1,1,"증권사","REAL","삼성전자","KRX:005930","DOMESTIC","KRW",d("2"),d("1000"),d("1"),null),new Lot(2,2,"증권사","REAL","삼성전자","005930.KS","DOMESTIC","KRW",d("1"),d("1200"),d("1"),null));
        StockSaleService domesticService=new StockSaleService(domestic);
        check(options(domesticService).size()==1,"domestic symbol forms join");
        var won=new StockSaleRequest(UUID.randomUUID().toString(),2L,"REAL",d("2"),d("1500"),d("1"),"2026-11-05T12:00:00");
        var domesticSale=domesticService.sell(won);eq("800",domesticSale.realizedKrw());check(domesticSale.realizedUsd()==null,"KRW sale never invents a USD conversion");
        reject(() -> domesticService.sell(new StockSaleRequest(UUID.randomUUID().toString(),1L,"REAL",d("1"),d("1"),d("1300"),won.executedAt())),"환율은 1");
        reject(() -> domesticService.sell(new StockSaleRequest(UUID.randomUUID().toString(),1L,"SCENARIO",d("1"),d("1"),d("1"),won.executedAt())),"없거나 변경");

        Memory invalid=new Memory(lot(2,"IONQ","아이온큐","1","10","1300","2026-11-04T00:00:00Z"),lot(1,"IONQ","아이온큐","2","10","0",null));
        reject(() -> new StockSaleService(invalid).sell(request(2,"2")),"매수 환율");check(invalid.consumed.isEmpty()&&invalid.saved.isEmpty(),"invalid later lot cost rejected before first business mutation");
        reject(() -> new StockSaleService(invalid).sell(request(2,"0.000000001")),"소수 8자리");
        Memory overprecise=new Memory(lot(1,"IONQ","아이온큐","1.000000001","10","1300",null));
        reject(() -> options(new StockSaleService(overprecise)),"소수 8자리");
        var exactOptions=new StockSaleService(new Memory(lot(1,"IONQ","아이온큐","123456789012.12345678","10","1300",null))).options("REAL");
        var mapper=new com.fasterxml.jackson.databind.ObjectMapper();
        var encoded=mapper.readTree(mapper.writeValueAsString(exactOptions)).get("groups").get(0);
        check(encoded.get("quantity").isTextual() && encoded.get("quantity").asText().equals("123456789012.12345678"),"large fractional group quantities reach JavaScript without Number rounding");
        check(encoded.get("lots").get(0).get("quantity").isTextual(),"lot quantities also preserve decimal strings");
        var saleJson=mapper.writeValueAsString(sold);
        check(mapper.readTree(saleJson).get("allocations").get(0).get("soldQuantity").isTextual(),"allocation quantities are exact decimal strings");
        eq("5",mapper.readValue(saleJson,StockSale.class).quantity());
        Memory yen=new Memory(new Lot(1,1,"증권사","REAL","일본주식","7203.T","OVERSEAS","JPY",d("2"),d("1000"),d("9"),null));
        var yenSale=new StockSaleService(yen).sell(new StockSaleRequest(UUID.randomUUID().toString(),1L,"REAL",d("1"),d("1200"),d("10"),"2026-11-05T12:00:00"));
        eq("3000",yenSale.realizedKrw());eq("200",yenSale.realizedNative());check(yenSale.realizedUsd()==null,"existing non-USD currencies remain sellable with their own execution FX");
        System.out.println("StockSaleChecks passed: LIFO partial/full deletion, exact timestamp order, fractional shares, USD/KRW costs, grouping, retries, ownership/division and oversell guards");
    }
}

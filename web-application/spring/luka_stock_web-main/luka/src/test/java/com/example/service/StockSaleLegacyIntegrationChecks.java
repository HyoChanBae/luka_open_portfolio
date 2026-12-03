package com.example.service;

import com.example.api.StockHoldingRequest;
import com.example.controller.StockAccountApiController;
import com.example.repository.StockAccountRepository;
import com.example.repository.StockSaleRepository;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;

import java.lang.reflect.Field;
import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.List;

/** Exercises legacy grid saves around a sale without a database or Spring server. */
public class StockSaleLegacyIntegrationChecks {
    static final List<String> calls = new ArrayList<>();
    static void check(boolean condition,String message) { if(!condition)throw new AssertionError(message); }
    static class Sales extends StockSaleRepository {
        Long checkedId;BigDecimal checkedQuantity;
        Sales(){super(null);}
        @Override public void lockMutations(){calls.add("lock");}
        @Override public void assertHoldingCurrent(Long id,BigDecimal expected){
            calls.add("guard");checkedId=id;checkedQuantity=expected;
            if(id!=null&&(expected==null||expected.compareTo(new BigDecimal("3"))!=0))
                throw new IllegalStateException("보유 수량이 변경되었습니다. 새로고침 후 다시 저장해 주세요.");
        }
    }
    static class Holdings extends StockAccountRepository {
        int writes;
        Holdings(){super(null);}
        @Override public long upsertAccount(StockHoldingRequest row){calls.add("resolve");row.setHoldingId(42L);return 7;}
        @Override public long upsertHolding(long accountId,StockHoldingRequest row){calls.add("write");writes++;return 42;}
        @Override public String findHoldingRegisteredDate(long id){return "2026-11-01 12:00:00";}
    }
    static class FallbackJdbc extends JdbcTemplate {
        int writes;
        @Override public <T> List<T> query(String sql,RowMapper<T> mapper,Object...args){
            check(sql.contains("SELECT HOLDING_ID"),"the secondary repository match resolves a holding");
            @SuppressWarnings("unchecked") T id=(T)Long.valueOf(42);return List.of(id);
        }
        @Override public int update(String sql,Object...args){writes++;return 1;}
    }
    static StockHoldingRequest row(String expected){
        StockHoldingRequest r=new StockHoldingRequest();r.setBrokerName("토스");r.setStockName("아이온큐");
        r.setAccountDiv("REAL");r.setMarketScope("OVERSEAS");r.setInvestmentTerm("LONG");r.setCurrencyCode("USD");
        r.setQuantity(new BigDecimal("5"));r.setAvgBuyPrice(new BigDecimal("20"));r.setExchangeRate(new BigDecimal("1300"));
        r.setExpectedQuantity(expected==null?null:new BigDecimal(expected));return r;
    }
    public static void main(String[] args)throws Exception{
        Holdings holdings=new Holdings();Sales sales=new Sales();StockAccountService service=new StockAccountService(holdings);
        Field field=StockAccountService.class.getDeclaredField("sales");field.setAccessible(true);field.set(service,sales);
        StockAccountApiController api=new StockAccountApiController(service);
        var stale=row("5");var rejected=api.save(stale);
        check(rejected.getStatusCode().value()==409,"a stale post-sale grid save returns conflict instead of success");
        check(Boolean.FALSE.equals(rejected.getBody().get("ok"))&&rejected.getBody().get("message").toString().contains("새로고침"),"conflict response retains corrective feedback");
        check(calls.equals(List.of("lock","resolve","guard"))&&holdings.writes==0,"guard runs after duplicate holding resolution and before mutation");
        check(Long.valueOf(42).equals(sales.checkedId)&&sales.checkedQuantity.compareTo(new BigDecimal("5"))==0,"matched ID and original quantity reach the guard");
        calls.clear();var accepted=api.save(row("3.00000000"));
        check(accepted.getStatusCode().value()==200&&Boolean.TRUE.equals(accepted.getBody().get("ok")),"an edit based on the current post-sale quantity still saves");
        check(calls.equals(List.of("lock","resolve","guard","write"))&&holdings.writes==1,"current rows retain normal legacy editing");

        FallbackJdbc jdbc=new FallbackJdbc();StockAccountRepository fallback=new StockAccountRepository(jdbc);
        Field repositoryField=StockAccountRepository.class.getDeclaredField("sales");repositoryField.setAccessible(true);repositoryField.set(fallback,sales);
        calls.clear();
        try{fallback.upsertHolding(7,row("5"));throw new AssertionError("stale fallback must reject");}
        catch(IllegalStateException expected){check(expected.getMessage().contains("보유 수량"),expected.getMessage());}
        check(calls.equals(List.of("guard"))&&jdbc.writes==0,"secondary matched-row fallback cannot bypass the stale quantity guard");
        check(fallback.upsertHolding(7,row("3"))==42&&jdbc.writes==1,"valid fallback editing remains available");
        System.out.println("StockSaleLegacyIntegrationChecks passed: post-resolution guard, current edits, fallback protection and HTTP 409");
    }
}

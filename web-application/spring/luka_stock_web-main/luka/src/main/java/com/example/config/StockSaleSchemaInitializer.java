package com.example.config;

import com.example.repository.StockSaleRepository;
import org.springframework.beans.factory.InitializingBean;
import org.springframework.stereotype.Component;
import java.util.logging.Level;
import java.util.logging.Logger;

@Component
public class StockSaleSchemaInitializer implements InitializingBean {
    private final StockSaleRepository repository;
    public StockSaleSchemaInitializer(StockSaleRepository repository) { this.repository = repository; }
    @Override public void afterPropertiesSet() {
        try { repository.ensureSchema(); }
        catch (Exception e) {
            Logger.getLogger(getClass().getName()).log(Level.SEVERE,
                    "매도 원장 초기화 실패: 테이블 소유자에게 sql/stock_sale_ledger.sql 구조 설정과 "
                            + "앱 역할의 테이블 권한을 확인해 달라고 요청해 주세요.", e);
        }
    }
}

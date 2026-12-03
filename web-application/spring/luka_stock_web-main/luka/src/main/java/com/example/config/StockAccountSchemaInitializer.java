package com.example.config;

import com.example.repository.StockAccountRepository;
import org.springframework.beans.factory.InitializingBean;
import org.springframework.stereotype.Component;

import java.util.logging.Level;
import java.util.logging.Logger;

@Component
public class StockAccountSchemaInitializer implements InitializingBean {
    private static final Logger LOG = Logger.getLogger(StockAccountSchemaInitializer.class.getName());
    private final StockAccountRepository repository;

    public StockAccountSchemaInitializer(StockAccountRepository repository) {
        this.repository = repository;
    }

    @Override
    public void afterPropertiesSet() {
        try {
            repository.ensureOptionalStockCodeSchema();
        } catch (Exception ex) {
            LOG.log(Level.SEVERE, "계좌 보유 종목 스키마 업데이트 실패", ex);
        }
        try {
            repository.ensureAccountDivSchema();
        } catch (Exception ex) {
            LOG.log(Level.SEVERE, "계좌 구분 스키마 업데이트 실패", ex);
        }
        try {
            repository.ensureAccountPrincipalSchema();
        } catch (Exception ex) {
            LOG.log(Level.SEVERE, "계좌별 원금 스키마 업데이트 실패", ex);
        }
        try {
            repository.ensureSnapshotPrincipalSchema();
        } catch (Exception ex) {
            LOG.log(Level.SEVERE, "스냅샷 원금 기록 테이블 초기화 실패", ex);
        }
    }
}

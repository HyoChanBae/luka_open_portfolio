package com.example.config;

import com.example.repository.BotConnectionRepository;
import org.springframework.beans.factory.InitializingBean;
import org.springframework.stereotype.Component;

import java.util.logging.Level;
import java.util.logging.Logger;

@Component
public class BotConnectionSchemaInitializer implements InitializingBean {
    private static final Logger LOG = Logger.getLogger(BotConnectionSchemaInitializer.class.getName());
    private final BotConnectionRepository repository;

    public BotConnectionSchemaInitializer(BotConnectionRepository repository) { this.repository = repository; }

    @Override
    public void afterPropertiesSet() {
        try { repository.ensureSchema(); }
        catch (Exception ex) { LOG.log(Level.SEVERE, "봇 연결 테이블 초기화 실패", ex); }
    }
}

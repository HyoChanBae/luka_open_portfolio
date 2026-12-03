package com.example.service;

import com.example.api.BotConnectionRequest;
import com.example.model.BotConnection;
import com.example.model.ConnectedBotTradeHistory;
import com.example.model.PaperAccount;
import com.example.repository.BotConnectionRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.List;
import java.util.logging.Level;
import java.util.logging.Logger;

@Service
public class BotConnectionService {
    private static final Logger LOG = Logger.getLogger(BotConnectionService.class.getName());
    private static final DateTimeFormatter QUOTE_TIME = DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm");
    private final BotConnectionRepository repository;

    public BotConnectionService(BotConnectionRepository repository) {
        this.repository = repository;
    }

    public List<PaperAccount> accounts() { return repository.findAccounts(); }
    public List<BotConnection> connections() { return repository.findConnections(); }
    public ConnectedBotTradeHistory tradeHistory() {
        String updatedAt = null;
        try {
            LocalDateTime value = repository.findLatestCurrentPriceUpdateDt();
            if (value != null) updatedAt = value.format(QUOTE_TIME);
        } catch (Exception ex) {
            LOG.log(Level.SEVERE, "현재가 업데이트 시각 조회 실패", ex);
        }
        return new ConnectedBotTradeHistory(repository.findConnectedTrades(), updatedAt);
    }

    @Transactional
    public long connect(BotConnectionRequest request) {
        if (request == null || request.getBotId() == null || request.getBotId() <= 0) {
            throw new IllegalArgumentException("연결할 AI 봇을 선택해 주세요.");
        }
        BigDecimal amount = request.getAllocatedAmount();
        if (amount == null || amount.signum() <= 0) {
            throw new IllegalArgumentException("배정 투자금은 0원보다 커야 합니다.");
        }
        if (amount.scale() > 2) amount = amount.setScale(2, java.math.RoundingMode.DOWN);
        if (!repository.activeBotExists(request.getBotId())) {
            throw new IllegalArgumentException("사용할 수 없는 봇입니다.");
        }
        String mode = request.getExecutionMode() == null || request.getExecutionMode().isBlank()
                ? "PAPER" : request.getExecutionMode().trim().toUpperCase(java.util.Locale.ROOT);
        if (!"PAPER".equals(mode)) {
            throw new IllegalArgumentException("현재는 모의 투자만 연결할 수 있습니다.");
        }

        long accountId;
        PaperAccount account;
        if (request.getAccountId() == null) {
            String name = request.getAccountName() == null ? "" : request.getAccountName().trim();
            if (name.isEmpty()) name = "가상계좌 " + (repository.findAccounts().size() + 1);
            if (name.length() > 100) throw new IllegalArgumentException("계좌 이름은 100자 이내로 입력해 주세요.");
            accountId = repository.createAccount(name, amount);
            account = repository.findOwnedAccount(accountId);
        } else {
            accountId = request.getAccountId();
            account = repository.findOwnedAccount(accountId);
            if (account == null) throw new IllegalArgumentException("본인의 활성 가상계좌만 연결할 수 있습니다.");
        }
        if (repository.activeConnectionExists(accountId, request.getBotId())) {
            throw new IllegalArgumentException("이 계좌에는 선택한 봇이 이미 연결되어 있습니다.");
        }
        if (account == null || account.availableToAllocate().compareTo(amount) < 0) {
            throw new IllegalArgumentException("계좌의 배정 가능 금액을 초과했습니다.");
        }
        return repository.createConnection(accountId, request.getBotId(), mode, amount);
    }

    public void disconnect(long instanceId) {
        if (repository.disconnect(instanceId) == 0) {
            throw new IllegalArgumentException("활성 연결을 찾을 수 없습니다.");
        }
    }
}

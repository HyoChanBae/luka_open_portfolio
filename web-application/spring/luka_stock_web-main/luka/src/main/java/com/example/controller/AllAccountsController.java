package com.example.controller;

import com.example.service.BotScenarioService;
import com.example.service.StockAccountService;
import com.example.web.PageAttributes;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;

@Controller
public class AllAccountsController {
    private final BotScenarioService botScenarioService;

    public AllAccountsController(BotScenarioService botScenarioService) {
        this.botScenarioService = botScenarioService;
    }

    @GetMapping("/all-accounts")
    public String allAccounts(
            @RequestParam(value = "div", required = false) String div,
            @RequestParam(value = "bot", required = false) String bot,
            Model model
    ) {
        String accountDiv = "";
        try {
            if (div != null && !div.isBlank()) {
                accountDiv = StockAccountService.canonicalDiv(div, true);
            }
        } catch (IllegalArgumentException ex) {
            accountDiv = "";
        }
        if (accountDiv.isEmpty()) {
            return "redirect:/all-accounts?div=REAL";
        }
        if ("SCENARIO".equals(accountDiv)) {
            PageAttributes.apply(model, "all-accounts", "가상 계좌");
            model.addAttribute("pageSubtitle", "전략 테스트용 가상 보유를 입력하고 관리하세요.");
        } else {
            PageAttributes.apply(model, "all-accounts", "실제 계좌");
            model.addAttribute("pageSubtitle", "국내·해외 실제 보유를 입력하고 관리하세요.");
        }
        model.addAttribute("accountDiv", accountDiv);
        model.addAttribute("openBot", "1".equals(bot));
        model.addAttribute("botLeague", botScenarioService.league());
        return "all-accounts";
    }
}

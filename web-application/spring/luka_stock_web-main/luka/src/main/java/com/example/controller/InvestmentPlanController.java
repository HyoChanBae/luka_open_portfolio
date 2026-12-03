package com.example.controller;

import com.example.web.PageAttributes;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;

@Controller
@RequestMapping("/investment-plan")
public class InvestmentPlanController {

    @GetMapping
    public String investmentPlan(Model model) {
        PageAttributes.apply(model, "investment-plan", "투자 플랜");
        model.addAttribute("pageSubtitle", "내 생각과 시장을 연결하는 공간.");
        return "investment-plan";
    }
}

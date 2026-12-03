package com.example.controller;

import com.example.web.PageAttributes;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;

@Controller
@RequestMapping("/calendar")
public class CalendarController {
    @GetMapping
    public String calendar(Model model) {
        PageAttributes.apply(model, "calendar", "경제지표 캘린더");
        model.addAttribute("pageSubtitle", "주요 경제지표 발표 일정을 한눈에 확인하세요.");
        return "calendar";
    }
}

package com.example.service;

import com.example.controller.PersonalExpenseApiController.ExpenseRequest;
import java.math.BigDecimal;
import java.util.UUID;

public class PersonalExpenseChecks {
    private static ExpenseRequest request(String description, String amount, String date) {
        return new ExpenseRequest(UUID.randomUUID().toString(), description,
                amount == null ? null : new BigDecimal(amount), date);
    }
    private static void invalid(String description, String amount, String date) {
        try { request(description, amount, date); }
        catch (IllegalArgumentException expected) { return; }
        throw new AssertionError("Invalid expense accepted");
    }
    public static void main(String[] args) {
        var expense = request("  식비  ", "15000", "2026-11-03");
        if (!expense.description().equals("식비")) throw new AssertionError("Description normalization");
        request("교통비", "1", "2024-02-29");
        request("기타", "999999999999", "2026-11-03");
        invalid("", "1000", "2026-11-03");
        invalid("x".repeat(501), "1000", "2026-11-03");
        for (String amount : new String[] {null, "0", "-1", "1.5", "1000000000000"}) invalid("지출", amount, "2026-11-03");
        for (String date : new String[] {null, "", "2026-02-30", "2026/11/03", "1899-01-01"}) invalid("지출", "1000", date);
        System.out.println("PersonalExpenseChecks passed");
    }
}

package com.example.model;

public record MacroReleaseEvent(String eventKey, String indicatorCode, String indicatorName,
        String category, String source, String referencePeriod, String releaseAtUtc,
        int importance, String eventUrl, String status) {
}

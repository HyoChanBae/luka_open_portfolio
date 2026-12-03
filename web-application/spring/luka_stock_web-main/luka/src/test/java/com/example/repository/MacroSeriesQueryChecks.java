package com.example.repository;

public class MacroSeriesQueryChecks {
    public static void main(String[] args) {
        require("CPIAUCSL".equals(MacroSeriesQuery.seriesId("CPI")), "CPI uses the FRED CPI series");
        require("CPIAUCSL".equals(MacroSeriesQuery.seriesId(" cpi ")), "match indicator codes ignoring case and space");
        require("PAYEMS".equals(MacroSeriesQuery.seriesId("NFP")), "nonfarm payrolls use PAYEMS");
        require("JOLTS".equals(MacroSeriesQuery.seriesId("JOLTS")), "unknown codes stay as series ids");
        require(MacroSeriesQuery.SQL.contains("O_API_FRED"), "read the FRED observation table");
        require(MacroSeriesQuery.SQL.contains("SERIES_ID = ?"), "filter by the FRED series id");
        require(MacroSeriesQuery.SQL.contains("OBS_VALUE IS NOT NULL"), "skip missing observations");
        require(MacroSeriesQuery.SQL.contains("ORDER BY OBS_DATE"), "return points from oldest to newest");
        System.out.println("MacroSeriesQueryChecks passed");
    }

    private static void require(boolean condition, String message) {
        if (!condition) {
            throw new AssertionError(message);
        }
    }
}

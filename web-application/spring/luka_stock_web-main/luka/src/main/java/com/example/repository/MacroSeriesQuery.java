package com.example.repository;

import java.util.Locale;

/** Maps a calendar indicator to observations in O_API_FRED. */
public final class MacroSeriesQuery {
    public static final String SQL = """
            SELECT TO_VARCHAR(OBS_DATE, 'YYYY-MM-DD') AS PERIOD_LABEL,
                   TO_VARCHAR(OBS_DATE, 'YYYY-MM-DD') AS RELEASED_AT,
                   OBS_VALUE AS SERIES_VALUE,
                   SERIES_NAME
            FROM O_API_FRED
            WHERE SERIES_ID = ?
              AND OBS_VALUE IS NOT NULL
            QUALIFY ROW_NUMBER() OVER (
                PARTITION BY OBS_DATE ORDER BY LOADED_AT DESC NULLS LAST) = 1
            ORDER BY OBS_DATE
            """;

    private MacroSeriesQuery() {
    }

    public static String seriesId(String indicatorCode) {
        String code = indicatorCode == null ? "" : indicatorCode.trim().toUpperCase(Locale.ROOT);
        return switch (code) {
            case "CPI" -> "CPIAUCSL";
            case "NFP" -> "PAYEMS";
            default -> code;
        };
    }
}

package com.example.repository;

import com.example.model.MacroIndicatorSeries;
import com.example.model.MacroReleaseEvent;
import com.example.model.MacroSeriesPoint;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowCallbackHandler;
import org.springframework.stereotype.Repository;

import java.util.ArrayList;
import java.util.List;

@Repository
public class MacroReleaseCalendarRepository {
    private final JdbcTemplate jdbcTemplate;

    public MacroReleaseCalendarRepository(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public List<MacroReleaseEvent> findBetween(String startUtc, String endUtc) {
        return jdbcTemplate.query("""
                SELECT EVENT_KEY, INDICATOR_CODE, INDICATOR_NAME, CATEGORY, SOURCE,
                       REFERENCE_PERIOD,
                       TO_VARCHAR(RELEASE_AT_UTC, 'YYYY-MM-DD\"T\"HH24:MI:SS.FF3TZH:TZM') AS RELEASE_AT,
                       COALESCE(IMPORTANCE, 3) AS IMPORTANCE, EVENT_URL, STATUS
                FROM MACRO_RELEASE_CALENDAR
                WHERE RELEASE_AT_UTC >= TO_TIMESTAMP_TZ(?) AND RELEASE_AT_UTC < TO_TIMESTAMP_TZ(?)
                ORDER BY RELEASE_AT_UTC, IMPORTANCE DESC, INDICATOR_NAME
                """, (rs, rowNum) -> new MacroReleaseEvent(
                rs.getString("EVENT_KEY"), rs.getString("INDICATOR_CODE"),
                rs.getString("INDICATOR_NAME"), rs.getString("CATEGORY"),
                rs.getString("SOURCE"), rs.getString("REFERENCE_PERIOD"),
                rs.getString("RELEASE_AT"), rs.getInt("IMPORTANCE"),
                rs.getString("EVENT_URL"), rs.getString("STATUS")), startUtc, endUtc);
    }

    public MacroIndicatorSeries findSeries(String indicatorCode) {
        List<MacroSeriesPoint> points = new ArrayList<>();
        String[] label = new String[1];
        jdbcTemplate.query(MacroSeriesQuery.SQL, (RowCallbackHandler) rs -> {
            double value = rs.getDouble("SERIES_VALUE");
            if (rs.wasNull() || Double.isNaN(value) || Double.isInfinite(value)) {
                return;
            }
            if (label[0] == null) {
                label[0] = rs.getString("SERIES_NAME");
            }
            points.add(new MacroSeriesPoint(
                    null,
                    rs.getString("PERIOD_LABEL"),
                    rs.getString("RELEASED_AT"),
                    value));
        }, MacroSeriesQuery.seriesId(indicatorCode));
        return new MacroIndicatorSeries(indicatorCode, label[0] == null ? "FRED" : label[0], List.copyOf(points));
    }
}

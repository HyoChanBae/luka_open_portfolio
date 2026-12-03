package com.example.model;

import java.util.List;

public record MacroIndicatorSeries(String indicatorCode, String valueLabel, List<MacroSeriesPoint> points) {
}

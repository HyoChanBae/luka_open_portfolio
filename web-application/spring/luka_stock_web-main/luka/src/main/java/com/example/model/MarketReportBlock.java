package com.example.model;

import java.util.List;

public class MarketReportBlock {

    private final String heading;
    private final List<String> items;
    private final MarketReportTable table;
    private final String paragraph;
    private final Integer listStart;
    private final boolean divider;

    public MarketReportBlock(String heading, List<String> items, MarketReportTable table) {
        this(heading, items, table, null, null, false);
    }

    private MarketReportBlock(String heading, List<String> items, MarketReportTable table,
                              String paragraph, Integer listStart, boolean divider) {
        this.heading = heading;
        this.items = items == null ? List.of() : List.copyOf(items);
        this.table = table;
        this.paragraph = paragraph;
        this.listStart = listStart;
        this.divider = divider;
    }

    static MarketReportBlock paragraph(String text) {
        return new MarketReportBlock(null, List.of(), null, text, null, false);
    }

    static MarketReportBlock list(List<String> items, Integer start) {
        return new MarketReportBlock(null, items, null, null, start, false);
    }

    static MarketReportBlock divider() {
        return new MarketReportBlock(null, List.of(), null, null, null, true);
    }

    public boolean isDivider() {
        return divider;
    }

    public String getHeading() {
        return heading;
    }

    public String getHeadingHtml() {
        return MarketReportText.toHtml(heading);
    }

    public String getParagraph() {
        return paragraph;
    }

    public String getParagraphHtml() {
        return MarketReportText.toHtml(paragraph);
    }

    public List<String> getItems() {
        return items;
    }

    public List<String> getItemsHtml() {
        return items.stream().map(MarketReportText::toHtml).toList();
    }

    public boolean isOrderedList() {
        return listStart != null;
    }

    public Integer getListStart() {
        return listStart;
    }

    public MarketReportTable getTable() {
        return table;
    }
}

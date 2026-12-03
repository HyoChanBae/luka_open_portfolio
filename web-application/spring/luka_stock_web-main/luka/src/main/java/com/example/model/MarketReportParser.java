package com.example.model;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

final class MarketReportParser {

    private static final Pattern SOURCE_TIME = Pattern.compile("^기준 시각:\\s*(.+)$");
    private static final Pattern MARKDOWN_HEADING = Pattern.compile("^(#{1,6})(?!#)\\s*(.+)$");
    private static final Pattern BULLET = Pattern.compile("^(?:[-*]\\s+|[•·ㆍ]\\s*)(\\S.*)$");
    private static final Pattern ORDERED_ITEM = Pattern.compile("^(\\d{1,9})[.)]\\s+(\\S.*)$");
    private static final Pattern DIVIDER = Pattern.compile("^(?:(?:-\\s*){3,}|(?:\\*\\s*){3,}|(?:_\\s*){3,}|[─━—―]{3,})$");

    private MarketReportParser() {
    }

    static Parsed parse(String raw) {
        if (raw == null || raw.isBlank()) {
            return new Parsed(null, List.of());
        }
        List<String> lines = raw.replace("\r\n", "\n").replace('\r', '\n').lines()
                .map(String::trim).toList();
        boolean structured = lines.stream().anyMatch(line -> MARKDOWN_HEADING.matcher(line).matches()
                || DIVIDER.matcher(line).matches());
        for (int i = 0; !structured && i < lines.size(); i++) {
            structured = isNumberedHeading(lines, i);
        }
        String sourceTime = null;
        Builder builder = new Builder();
        for (int i = 0; i < lines.size(); i++) {
            String text = lines.get(i);
            if (text.isEmpty()) {
                builder.flushContent();
                continue;
            }
            Matcher time = SOURCE_TIME.matcher(text);
            if (sourceTime == null && time.matches()) {
                sourceTime = time.group(1).trim();
                continue;
            }
            if (DIVIDER.matcher(text).matches()) {
                builder.addDivider();
                continue;
            }
            Matcher heading = MARKDOWN_HEADING.matcher(text);
            if (heading.matches()) {
                builder.startSection(heading.group(2).trim(), heading.group(1).length());
                continue;
            }
            if (isTableRow(text) && i + 1 < lines.size() && isTableSeparator(lines.get(i + 1))) {
                List<String> headers = parseTableCells(text);
                List<List<MarketReportTableCell>> rows = new ArrayList<>();
                i++; // Only consume a separator when it belongs to a table header.
                while (i + 1 < lines.size() && isTableRow(lines.get(i + 1))) {
                    rows.add(parseTableCells(lines.get(++i)).stream().map(MarketReportTableCell::new).toList());
                }
                builder.addTable(new MarketReportTable(headers, List.copyOf(rows)));
                continue;
            }
            Matcher bullet = BULLET.matcher(text);
            if (bullet.matches()) {
                builder.addItem(bullet.group(1), null);
                continue;
            }
            Matcher ordered = ORDERED_ITEM.matcher(text);
            if (ordered.matches()) {
                if (isNumberedHeading(lines, i)) {
                    builder.startSection(text, 2);
                } else {
                    builder.addItem(ordered.group(2), Integer.parseInt(ordered.group(1)));
                }
                continue;
            }
            // Retain the old "title followed by bullets" layout without discarding other prose.
            if (isFollowedByList(lines, i)) {
                if (structured) {
                    builder.addHeading(text);
                } else {
                    builder.startSection(text, 2);
                }
                continue;
            }
            if (isPlainHeading(lines, i, builder.isAwaitingBody())) {
                if (!builder.hasContent()) {
                    builder.startSection(text, 1);
                } else if (DIVIDER.matcher(previousContentLine(lines, i)).matches()) {
                    builder.startSection(text, 2);
                } else {
                    builder.addHeading(text);
                }
                continue;
            }
            // Unknown formatting is readable text, never a reason to omit a line.
            builder.addParagraphLine(text);
        }
        return new Parsed(sourceTime, builder.build());
    }

    private static boolean isFollowedByList(List<String> lines, int index) {
        int nextIndex = nextContentIndex(lines, index);
        if (nextIndex < 0) return false;
        String next = lines.get(nextIndex);
        return BULLET.matcher(next).matches()
                || (ORDERED_ITEM.matcher(next).matches() && !isNumberedHeading(lines, nextIndex));
    }

    private static boolean isNumberedHeading(List<String> lines, int index) {
        Matcher item = ORDERED_ITEM.matcher(lines.get(index));
        if (!item.matches() || !isHeadingLabel(item.group(2))) return false;
        if (index > 0 && !lines.get(index - 1).isEmpty()
                && !DIVIDER.matcher(lines.get(index - 1)).matches()) return false;
        String previous = previousContentLine(lines, index);
        if (ORDERED_ITEM.matcher(previous).matches() || BULLET.matcher(previous).matches()) return false;
        int nextIndex = nextContentIndex(lines, index);
        if (nextIndex < 0) return false;
        String next = lines.get(nextIndex);
        return !ORDERED_ITEM.matcher(next).matches() && !BULLET.matcher(next).matches()
                && !DIVIDER.matcher(next).matches();
    }

    private static boolean isPlainHeading(List<String> lines, int index, boolean awaitingBody) {
        String text = lines.get(index);
        if (!isHeadingLabel(text) || text.startsWith(">") || text.startsWith("<")
                || text.startsWith("`") || text.startsWith("-") || text.startsWith("_")
                || (text.startsWith("*") && !text.startsWith("**")) || isTableRow(text)) return false;
        int nextIndex = nextContentIndex(lines, index);
        if (nextIndex < 0 || DIVIDER.matcher(lines.get(nextIndex)).matches()) return false;
        // A standalone bold line is explicit emphasis; otherwise require a paragraph boundary.
        return (text.startsWith("**") && text.endsWith("**")) || awaitingBody || index == 0
                || lines.get(index - 1).isEmpty() || DIVIDER.matcher(lines.get(index - 1)).matches();
    }

    private static boolean isHeadingLabel(String text) {
        String label = text.replace("**", "").trim();
        return !label.isEmpty() && label.length() <= 100
                && !label.matches(".*(?:[.!。]|(?:다|요)[.!?]?)$");
    }

    private static int nextContentIndex(List<String> lines, int index) {
        for (int i = index + 1; i < lines.size(); i++) {
            if (!lines.get(i).isEmpty()) return i;
        }
        return -1;
    }

    private static String previousContentLine(List<String> lines, int index) {
        for (int i = index - 1; i >= 0; i--) {
            if (!lines.get(i).isEmpty()) return lines.get(i);
        }
        return "";
    }

    private static boolean isTableRow(String text) {
        return text.contains("|");
    }

    private static boolean isTableSeparator(String text) {
        return isTableRow(text) && parseTableCells(text).stream().allMatch(cell -> cell.matches(":?-+:?"));
    }

    private static List<String> parseTableCells(String text) {
        String body = text;
        if (body.startsWith("|")) body = body.substring(1);
        if (body.endsWith("|") && !body.endsWith("\\|")) body = body.substring(0, body.length() - 1);
        List<String> cells = new ArrayList<>();
        StringBuilder cell = new StringBuilder();
        for (int i = 0; i < body.length(); i++) {
            char character = body.charAt(i);
            if (character == '\\' && i + 1 < body.length() && body.charAt(i + 1) == '|') {
                cell.append('|');
                i++;
            } else if (character == '|') {
                cells.add(cell.toString().trim());
                cell.setLength(0);
            } else {
                cell.append(character);
            }
        }
        cells.add(cell.toString().trim());
        return List.copyOf(cells);
    }

    private static final class Builder {
        private final List<MarketReportSection> sections = new ArrayList<>();
        private String title;
        private int level = 2;
        private final List<MarketReportBlock> blocks = new ArrayList<>();
        private final List<String> paragraphLines = new ArrayList<>();
        private final List<String> items = new ArrayList<>();
        private Integer listStart;

        private boolean hasContent() {
            return title != null || !sections.isEmpty() || !blocks.isEmpty()
                    || !paragraphLines.isEmpty() || !items.isEmpty();
        }

        private boolean isAwaitingBody() {
            return title != null && blocks.isEmpty() && paragraphLines.isEmpty() && items.isEmpty();
        }

        private void startSection(String nextTitle, int nextLevel) {
            flushSection();
            title = nextTitle;
            level = nextLevel;
        }

        private void addHeading(String heading) {
            flushContent();
            blocks.add(new MarketReportBlock(heading, List.of(), null));
        }

        private void addDivider() {
            flushContent();
            blocks.add(MarketReportBlock.divider());
        }

        private void addParagraphLine(String text) {
            flushItems();
            paragraphLines.add(text);
        }

        private void addItem(String text, Integer number) {
            flushParagraph();
            if (!items.isEmpty() && ((number == null) != (listStart == null)
                    || (number != null && number != listStart + items.size()))) {
                flushItems();
            }
            if (items.isEmpty()) listStart = number;
            items.add(text);
        }

        private void addTable(MarketReportTable table) {
            flushContent();
            blocks.add(new MarketReportBlock(null, List.of(), table));
        }

        private void flushParagraph() {
            if (!paragraphLines.isEmpty()) {
                blocks.add(MarketReportBlock.paragraph(String.join("\n", paragraphLines)));
                paragraphLines.clear();
            }
        }

        private void flushItems() {
            if (!items.isEmpty()) {
                blocks.add(MarketReportBlock.list(items, listStart));
                items.clear();
            }
            listStart = null;
        }

        private void flushContent() {
            flushParagraph();
            flushItems();
        }

        private void flushSection() {
            flushContent();
            if (title != null || !blocks.isEmpty()) {
                sections.add(new MarketReportSection(title, level, List.copyOf(blocks)));
            }
            title = null;
            level = 2;
            blocks.clear();
        }

        private List<MarketReportSection> build() {
            flushSection();
            return List.copyOf(sections);
        }
    }

    record Parsed(String sourceTime, List<MarketReportSection> sections) {
    }
}

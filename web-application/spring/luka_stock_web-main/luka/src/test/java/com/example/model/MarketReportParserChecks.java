package com.example.model;

import java.util.ArrayList;
import java.util.List;

public class MarketReportParserChecks {
    public static void main(String[] args) {
        preservesProseBeforeTheLastEvent();
        preservesMarkdownPreambleAndParagraphs();
        preservesLegacyTitleAndBulletLayout();
        distinguishesBoldTextFromBullets();
        preservesOrphanAndNumberedLists();
        preservesTablesAndSurroundingText();
        preservesUnknownFormattingAndNegativeValues();
        handlesSourceTimeAndLineEndings();
        escapesSourceHtmlInEveryFormattedField();
        preservesLongReports();
        handlesEmptyAndSingleLineReports();
        distinguishesArticleHeadingsFromNumberedLists();
        preservesExplicitDividers();
        formatsInlineCodeSafely();
        System.out.println("MarketReportParserChecks passed");
    }

    private static void preservesProseBeforeTheLastEvent() {
        String report = """
                시장 동향
                첫 번째 시장 설명입니다.
                두 번째 시장 설명입니다.

                오늘 밤 중요한 이벤트
                **11월 4일 오후 10시 30분(KST)**에는 국채 발행계획 발표가 예정돼 있습니다.
                발표 이후 확인할 내용입니다.
                """;
        String rendered = content(MarketReportParser.parse(report));
        assertInOrder(rendered, "시장 동향", "첫 번째 시장 설명입니다.", "두 번째 시장 설명입니다.",
                "오늘 밤 중요한 이벤트", "11월 4일 오후 10시 30분(KST)", "발표 이후 확인할 내용입니다.");
    }

    private static void preservesMarkdownPreambleAndParagraphs() {
        var report = MarketReportParser.parse("""
                제목 앞의 안내문입니다.
                두 번째 안내문입니다.

                # 전체 전망
                첫 문단입니다.
                이어지는 설명입니다.

                ## 세부 동향
                - 첫 항목
                목록 뒤의 설명입니다.
                ### 확인 사항
                마지막 설명입니다.
                """);
        assertInOrder(content(report), "제목 앞의 안내문입니다.", "두 번째 안내문입니다.", "전체 전망",
                "첫 문단입니다.", "이어지는 설명입니다.", "세부 동향", "첫 항목", "목록 뒤의 설명입니다.",
                "확인 사항", "마지막 설명입니다.");
        check(report.sections().get(0).getTitle() == null, "Preamble must not acquire a sector title");
        check(report.sections().get(3).isSubsection(), "Markdown subsection style must be retained");
    }

    private static void preservesLegacyTitleAndBulletLayout() {
        var report = MarketReportParser.parse("""
                시장 동향
                - 첫 항목입니다. 추가 설명입니다.
                • 두 번째 항목
                다음 일정
                * 세 번째 항목
                """);
        equal(2, report.sections().size(), "Legacy section count");
        equal("시장 동향", report.sections().get(0).getTitle(), "Legacy heading");
        equal(List.of("첫 항목입니다. 추가 설명입니다.", "두 번째 항목"),
                report.sections().get(0).getItems(), "Complete list text");
        equal("다음 일정", report.sections().get(1).getTitle(), "Second legacy heading");
    }

    private static void distinguishesBoldTextFromBullets() {
        var report = MarketReportParser.parse("**11월 4일 오후 10시 30분(KST)**에는 발표가 있습니다.");
        var block = report.sections().get(0).getBlocks().get(0);
        check(block.getItems().isEmpty(), "Bold text must not become a bullet");
        equal("<strong>11월 4일 오후 10시 30분(KST)</strong>에는 발표가 있습니다.",
                block.getParagraphHtml(), "Bold paragraph rendering");
        var bullet = MarketReportParser.parse("* **발표 시간**을 확인합니다.")
                .sections().get(0).getBlocks().get(0);
        equal(List.of("<strong>발표 시간</strong>을 확인합니다."), bullet.getItemsHtml(), "Bold within a bullet");
        equal("<strong>A</strong>와 <strong>B</strong>", MarketReportText.toHtml("**A**와 **B**"), "Multiple bold spans");
        equal("닫히지 않은 **강조", MarketReportText.toHtml("닫히지 않은 **강조"), "Unmatched markers");
    }

    private static void preservesOrphanAndNumberedLists() {
        var report = MarketReportParser.parse("""
                - 제목 없는 첫 항목
                * 제목 없는 둘째 항목
                3. 세 번째 순서
                4) 네 번째 순서
                8. 여덟 번째 순서
                • 다시 일반 목록
                """);
        var blocks = report.sections().get(0).getBlocks();
        equal(4, blocks.size(), "List style and numbering changes must remain distinct");
        equal(3, blocks.get(1).getListStart(), "Ordered list start");
        equal(2, blocks.get(1).getItems().size(), "Consecutive ordered items");
        equal(8, blocks.get(2).getListStart(), "Nonconsecutive numbering");
        check(!blocks.get(0).isOrderedList() && !blocks.get(3).isOrderedList(), "Unordered list styles");
        assertInOrder(content(report), "제목 없는 첫 항목", "제목 없는 둘째 항목", "세 번째 순서",
                "네 번째 순서", "여덟 번째 순서", "다시 일반 목록");
    }

    private static void preservesTablesAndSurroundingText() {
        var report = MarketReportParser.parse("""
                표 앞의 설명입니다.
                ## 섹터
                | **종목** | 변화 | 설명 |
                | --- | ---: | --- |
                | A | +1.2% | **강세** |
                | B | -0.8% | A\\|B 비교 |
                표 뒤의 설명입니다.
                ### 다음 제목
                후속 설명입니다.
                """);
        assertInOrder(content(report), "표 앞의 설명입니다.", "섹터", "종목", "변화", "설명", "A",
                "+1.2%", "강세", "B", "-0.8%", "A|B 비교", "표 뒤의 설명입니다.", "다음 제목", "후속 설명입니다.");
        var table = report.sections().get(1).getBlocks().get(0).getTable();
        equal("<strong>종목</strong>", table.getHeadersHtml().get(0), "Bold table header");
        equal("pos", table.getRows().get(0).get(1).getTone(), "Positive table tone");
        equal("neg", table.getRows().get(1).get(1).getTone(), "Negative table tone");
        equal("<strong>강세</strong>", table.getRows().get(0).get(2).getTextHtml(), "Bold table cell");
        var noOuterPipes = MarketReportParser.parse("항목 | 값\n--- | ---\nA | B");
        equal(List.of("항목", "값"), noOuterPipes.sections().get(0).getBlocks().get(0).getTable().getHeaders(),
                "Table with optional outer pipes");
    }

    private static void preservesUnknownFormattingAndNegativeValues() {
        String text = """
                -0.75% 변화
                -공백 없는 원문
                > 인용문 원문
                | 표가 아닌 줄 | 원문 보존 |
                닫히지 않은 **강조
                ```알 수 없는 형식
                마지막 원문
                """;
        var report = MarketReportParser.parse(text);
        assertInOrder(content(report), "-0.75% 변화", "-공백 없는 원문", "> 인용문 원문",
                "| 표가 아닌 줄 | 원문 보존 |", "닫히지 않은 **강조", "```알 수 없는 형식", "마지막 원문");
        equal("| --- | --- |", content(MarketReportParser.parse("| --- | --- |")), "Orphan table separator");
    }

    private static void handlesSourceTimeAndLineEndings() {
        var report = MarketReportParser.parse("기준 시각: 2026-11-04 20:01\r\n첫 문장\r둘째 문장\r\n"
                + "기준 시각: 추가 시각\r\n마지막 문장");
        equal("2026-11-04 20:01", report.sourceTime(), "Source time metadata");
        assertInOrder(content(report), "첫 문장", "둘째 문장", "기준 시각: 추가 시각", "마지막 문장");
    }

    private static void escapesSourceHtmlInEveryFormattedField() {
        String source = "**<img src=x onerror=alert(1)>** & <script>alert('x')</script>";
        String expected = "<strong>&lt;img src=x onerror=alert(1)&gt;</strong> &amp; &lt;script&gt;alert(&#39;x&#39;)&lt;/script&gt;";
        equal(expected, MarketReportText.toHtml(source), "Only generated strong tags are allowed");
        equal(expected, new MarketReportSection(source, List.of()).getTitleHtml(), "Escaped section heading");
        equal(expected, new MarketReportBlock(source, List.of(source), null).getHeadingHtml(), "Escaped block heading");
        equal(expected, MarketReportBlock.paragraph(source).getParagraphHtml(), "Escaped paragraph");
        equal(expected, MarketReportBlock.list(List.of(source), null).getItemsHtml().get(0), "Escaped list item");
        equal(expected, new MarketReportTable(List.of(source), List.of()).getHeadersHtml().get(0), "Escaped table header");
        equal(expected, new MarketReportTableCell(source).getTextHtml(), "Escaped table cell");
        equal("&amp;lt;script&amp;gt; &quot;x&quot;", MarketReportText.toHtml("&lt;script&gt; \"x\""), "Entities and quotes");
    }

    private static void preservesLongReports() {
        StringBuilder source = new StringBuilder();
        List<String> expected = new ArrayList<>();
        for (int i = 0; i < 500; i++) {
            String text = "본문 " + i + "의 고유한 설명입니다.";
            source.append(text).append("\n\n");
            expected.add(text);
        }
        source.append("오늘 밤 중요한 이벤트\n- 마지막 이벤트");
        expected.add("오늘 밤 중요한 이벤트");
        expected.add("마지막 이벤트");
        assertInOrder(content(MarketReportParser.parse(source.toString())), expected.toArray(String[]::new));
    }

    private static void handlesEmptyAndSingleLineReports() {
        check(MarketReportParser.parse(null).sections().isEmpty(), "Null report");
        check(MarketReportParser.parse("  \r\n ").sections().isEmpty(), "Blank report");
        equal("한 줄짜리 리포트", content(MarketReportParser.parse("한 줄짜리 리포트")), "Single line report");
        equal("제목만 있는 리포트", content(MarketReportParser.parse("## 제목만 있는 리포트")), "Heading-only report");
    }

    private static void distinguishesArticleHeadingsFromNumberedLists() {
        var report = MarketReportParser.parse("""
                🌐 글로벌 금융시장 브리핑

                오늘 시장의 주요 변화를 확인합니다.

                오늘의 핵심 변화 3가지
                1. **국채:** 금리 변화를 확인합니다.
                2. **환율:** 달러 흐름을 확인합니다.
                3. **주식:** 주요 지수 흐름을 확인합니다.

                ---

                1. 전체 금융시장 흐름

                11월 4일 주요 시장 현황

                | 시장 지표 | 최근 확인 수준 |
                | --- | --- |
                | 지수 A | 100 |

                한국 증시 — 오늘 가장 인상적인 움직임
                지수와 수급을 함께 확인합니다.

                ---

                2. 연준 인사 발언 및 통화정책 방향

                미국 기준금리: 3.75~4.00%
                금리와 정책 방향을 확인합니다.

                **오늘 새롭게 달라진 점**
                새로운 변화를 설명합니다.
                """);
        equal(3, report.sections().size(), "Document title and two major article sections");
        equal(1, report.sections().get(0).getLevel(), "Document heading level");
        equal("1. 전체 금융시장 흐름", report.sections().get(1).getTitle(), "Numbered section heading");
        equal("2. 연준 인사 발언 및 통화정책 방향", report.sections().get(2).getTitle(), "Second section heading");
        var list = report.sections().get(0).getBlocks().stream().filter(MarketReportBlock::isOrderedList).findFirst().orElseThrow();
        equal(3, list.getItems().size(), "Summary must stay a numbered list");
        check(report.sections().get(1).getBlocks().stream().anyMatch(block -> "11월 4일 주요 시장 현황".equals(block.getHeading())),
                "Plain table subtitle");
        check(report.sections().get(1).getBlocks().stream().anyMatch(block -> "한국 증시 — 오늘 가장 인상적인 움직임".equals(block.getHeading())),
                "Plain article subtitle");
        check(report.sections().get(2).getBlocks().stream().anyMatch(block -> "**오늘 새롭게 달라진 점**".equals(block.getHeading())),
                "Standalone bold subtitle");
        assertInOrder(content(report), "글로벌 금융시장 브리핑", "국채", "환율", "주식", "1. 전체 금융시장 흐름",
                "주요 시장 현황", "지수 A", "한국 증시", "2. 연준", "미국 기준금리", "오늘 새롭게 달라진 점", "새로운 변화를 설명합니다.");
        var spacedList = MarketReportParser.parse("1. 첫 항목\n\n2. 둘째 항목\n\n3. 마지막 항목");
        check(spacedList.sections().stream().allMatch(section -> section.getTitle() == null),
                "Blank lines between ordered items must not create section headings");
    }

    private static void preservesExplicitDividers() {
        var report = MarketReportParser.parse("""
                ## 첫 번째 단락
                첫 번째 설명입니다.

                ---

                ### 작은 제목
                두 번째 설명입니다.
                _ _ _
                세 번째 설명입니다.
                * * *
                마지막 설명입니다.
                ──────
                """);
        long dividers = report.sections().stream().flatMap(section -> section.getBlocks().stream())
                .filter(MarketReportBlock::isDivider).count();
        equal(4L, dividers, "Every source divider must be represented, including a trailing divider");
        check(report.sections().get(0).getBlocks().get(1).isDivider(), "Divider before subsection retains its position");
        assertInOrder(content(report), "첫 번째 단락", "첫 번째 설명입니다.", "작은 제목", "두 번째 설명입니다.",
                "세 번째 설명입니다.", "마지막 설명입니다.");
        var table = MarketReportParser.parse("| 항목 | 값 |\n| --- | --- |\n| A | 100 |");
        check(table.sections().get(0).getBlocks().stream().noneMatch(MarketReportBlock::isDivider),
                "Table separators are not paragraph dividers");
    }

    private static void formatsInlineCodeSafely() {
        equal("<code>미국 국채 → 달러 → 주식</code>", MarketReportText.toHtml("`미국 국채 → 달러 → 주식`"), "Inline emphasis strip");
        equal("<code>&lt;script&gt;**원문**&lt;/script&gt;</code>", MarketReportText.toHtml("`<script>**원문**</script>`"),
                "Inline code is escaped and does not parse nested bold");
        equal("<strong>핵심</strong> <code>$100 → $200</code>", MarketReportText.toHtml("**핵심** `$100 → $200`"),
                "Mixed bold and inline code preserve currency symbols");
    }

    private static void check(boolean condition, String description) {
        if (!condition) throw new AssertionError(description);
    }

    private static void equal(Object expected, Object actual, String description) {
        if (!expected.equals(actual)) throw new AssertionError(description + ": expected " + expected + ", got " + actual);
    }

    private static String content(MarketReportParser.Parsed report) {
        List<String> text = new ArrayList<>();
        for (MarketReportSection section : report.sections()) {
            if (section.getTitle() != null) text.add(section.getTitle());
            for (MarketReportBlock block : section.getBlocks()) {
                if (block.getHeading() != null) text.add(block.getHeading());
                if (block.getParagraph() != null) text.add(block.getParagraph());
                text.addAll(block.getItems());
                if (block.getTable() != null) {
                    text.addAll(block.getTable().getHeaders());
                    for (List<MarketReportTableCell> row : block.getTable().getRows()) {
                        for (MarketReportTableCell cell : row) text.add(cell.getText());
                    }
                }
            }
        }
        return String.join("\n", text);
    }

    private static void assertInOrder(String actual, String... expected) {
        int position = 0;
        for (String part : expected) {
            int found = actual.indexOf(part, position);
            if (found < 0) throw new AssertionError("Missing or reordered text: " + part + "\nActual: " + actual);
            position = found + part.length();
        }
    }
}

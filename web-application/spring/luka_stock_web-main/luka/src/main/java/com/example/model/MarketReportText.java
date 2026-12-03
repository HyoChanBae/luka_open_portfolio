package com.example.model;

import java.util.regex.Pattern;
import java.util.regex.Matcher;

final class MarketReportText {
    private static final Pattern INLINE = Pattern.compile("`([^`\\r\\n]+)`|\\*\\*(?=\\S)(.+?)(?<=\\S)\\*\\*", Pattern.DOTALL);

    private MarketReportText() {
    }

    // Escape all source text first; only the formatter may introduce HTML tags.
    static String toHtml(String text) {
        if (text == null) return "";
        String escaped = text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace("\"", "&quot;")
                .replace("'", "&#39;");
        Matcher matcher = INLINE.matcher(escaped);
        StringBuilder html = new StringBuilder();
        while (matcher.find()) {
            String formatted = matcher.group(1) != null
                    ? "<code>" + matcher.group(1) + "</code>"
                    : "<strong>" + matcher.group(2) + "</strong>";
            matcher.appendReplacement(html, Matcher.quoteReplacement(formatted));
        }
        matcher.appendTail(html);
        return html.toString();
    }
}

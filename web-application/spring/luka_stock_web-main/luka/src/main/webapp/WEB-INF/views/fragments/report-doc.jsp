<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<div class="card span12 report-doc${reportWide ? ' report-wide' : ''}" id="${reportDomId}">
    <h3 class="report-card-title"><c:out value="${reportTitle}"/></h3>
    <c:if test="${not empty reportData and (not empty reportData.createdAtDisplay or not empty reportData.marketContextLabel)}">
        <p class="report-date">
            <c:if test="${not empty reportData.createdAtDisplay}"><c:out value="${reportData.createdAtDisplay}"/></c:if>
            <c:if test="${not empty reportData.marketContextLabel}">
                <span class="report-context-group">
                    <span class="report-context"><c:out value="${reportData.marketContextLabel}"/></span>
                    <c:if test="${not empty reportData.marketContextSummary}">
                        <span class="report-help">
                            <button type="button"
                                    class="report-help-btn"
                                    aria-label="국면 설명"
                                    aria-describedby="${reportDomId}-context-tip">?</button>
                            <span id="${reportDomId}-context-tip" class="report-help-tip" role="tooltip">
                                <b><c:out value="${reportData.marketContextLabel}"/></b>
                                <span><c:out value="${reportData.marketContextSummary}"/></span>
                            </span>
                        </span>
                    </c:if>
                </span>
            </c:if>
        </p>
    </c:if>
    <c:choose>
        <c:when test="${empty reportData}">
            <p class="small mt-16"><c:out value="${empty reportEmptyMessage ? '아직 등록된 리포트가 없습니다.' : reportEmptyMessage}"/></p>
        </c:when>
        <c:when test="${empty reportData.sections}">
            <div class="report-body mt-16"><c:out value="${reportData.report}"/></div>
        </c:when>
        <c:otherwise>
            <div class="report-sections">
                <c:forEach items="${reportData.sections}" var="section">
                    <article class="report-section report-level-${section.level}${section.subsection ? ' report-sub' : ' report-main'}">
                        <%-- Only *Html properties contain escaped source text with generated formatting tags. --%>
                        <c:if test="${not empty section.title}">
                            <c:choose>
                                <c:when test="${section.subsection}">
                                    <h5 class="report-heading"><c:out value="${section.titleHtml}" escapeXml="false"/></h5>
                                </c:when>
                                <c:otherwise>
                                    <h4 class="report-heading"><c:out value="${section.titleHtml}" escapeXml="false"/></h4>
                                </c:otherwise>
                            </c:choose>
                        </c:if>
                        <c:forEach items="${section.blocks}" var="block">
                            <c:if test="${block.divider}">
                                <hr class="report-divider"/>
                            </c:if>
                            <c:if test="${not empty block.heading}">
                                <h5 class="report-block-title"><c:out value="${block.headingHtml}" escapeXml="false"/></h5>
                            </c:if>
                            <c:if test="${not empty block.paragraph}">
                                <p class="report-paragraph"><c:out value="${block.paragraphHtml}" escapeXml="false"/></p>
                            </c:if>
                            <c:if test="${not empty block.table}">
                                <div class="report-table-wrap">
                                    <table class="report-table">
                                        <thead>
                                        <tr>
                                            <c:forEach items="${block.table.headersHtml}" var="columnHtml">
                                                <th><c:out value="${columnHtml}" escapeXml="false"/></th>
                                            </c:forEach>
                                        </tr>
                                        </thead>
                                        <tbody>
                                        <c:forEach items="${block.table.rows}" var="row">
                                            <tr>
                                                <c:forEach items="${row}" var="cell">
                                                    <td class="${cell.tone}"><c:out value="${cell.textHtml}" escapeXml="false"/></td>
                                                </c:forEach>
                                            </tr>
                                        </c:forEach>
                                        </tbody>
                                    </table>
                                </div>
                            </c:if>
                            <c:choose>
                                <c:when test="${block.orderedList}">
                                    <ol class="report-ordered-list" start="${block.listStart}">
                                        <c:forEach items="${block.itemsHtml}" var="itemHtml">
                                            <li><c:out value="${itemHtml}" escapeXml="false"/></li>
                                        </c:forEach>
                                    </ol>
                                </c:when>
                                <c:otherwise>
                                    <c:forEach items="${block.itemsHtml}" var="itemHtml">
                                        <p class="report-item"><span><c:out value="${itemHtml}" escapeXml="false"/></span></p>
                                    </c:forEach>
                                </c:otherwise>
                            </c:choose>
                        </c:forEach>
                    </article>
                </c:forEach>
            </div>
        </c:otherwise>
    </c:choose>
</div>

package com.generated.app.report;

import java.util.List;

/**
 * A report's resolved definition together with the rows it returned.
 */
public record ReportData(ReportDefinition definition, List<ReportRow> rows) {

    public int rowCount() {
        return rows.size();
    }

    /** Compute one of the report's declared totals across all rows. */
    public java.math.BigDecimal total(ReportDefinition.Total total) {
        java.math.BigDecimal sum = java.math.BigDecimal.ZERO;
        java.math.BigDecimal min = null;
        java.math.BigDecimal max = null;
        long count = 0;
        for (ReportRow row : rows) {
            java.math.BigDecimal v = row.number(total.key());
            if (v == null) {
                continue;
            }
            count++;
            sum = sum.add(v);
            min = (min == null || v.compareTo(min) < 0) ? v : min;
            max = (max == null || v.compareTo(max) > 0) ? v : max;
        }
        return switch (total.function()) {
            case "COUNT" -> java.math.BigDecimal.valueOf(count);
            case "MIN" -> min == null ? java.math.BigDecimal.ZERO : min;
            case "MAX" -> max == null ? java.math.BigDecimal.ZERO : max;
            case "AVG" -> count == 0
                    ? java.math.BigDecimal.ZERO
                    : sum.divide(java.math.BigDecimal.valueOf(count), 4,
                                 java.math.RoundingMode.HALF_UP);
            default -> sum;
        };
    }
}

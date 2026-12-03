package com.generated.app.report;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * One row of report output, preserving column order.
 */
public final class ReportRow {

    private final Map<String, Object> values;

    public ReportRow(Map<String, Object> values) {
        this.values = new LinkedHashMap<>(values);
    }

    public Object get(String key) {
        return values.get(key);
    }

    /** Column value as display text; {@code null} becomes an empty string. */
    public String text(String key) {
        Object v = values.get(key);
        return v == null ? "" : String.valueOf(v);
    }

    /** Column value as a number, or {@code null} when absent/non-numeric. */
    public java.math.BigDecimal number(String key) {
        Object v = values.get(key);
        if (v == null) {
            return null;
        }
        if (v instanceof java.math.BigDecimal bd) {
            return bd;
        }
        if (v instanceof Number n) {
            return new java.math.BigDecimal(n.toString());
        }
        try {
            return new java.math.BigDecimal(String.valueOf(v).trim());
        } catch (NumberFormatException ex) {
            return null;
        }
    }

    public Map<String, Object> asMap() {
        return Map.copyOf(values);
    }
}

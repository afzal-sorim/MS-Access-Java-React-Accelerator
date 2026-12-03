package com.generated.app.report;

import java.io.IOException;
import java.io.Writer;

/**
 * Writes report data as RFC 4180 CSV.
 *
 * <p>Fields containing a comma, quote, CR or LF are quoted, and embedded
 * quotes are doubled. A leading {@code =}, {@code +}, {@code -} or
 * {@code @} is prefixed with a single quote so spreadsheet software does not
 * evaluate exported data as a formula.
 */
public final class CsvReportWriter {

    private CsvReportWriter() {
    }

    public static void write(ReportData data, Writer out) throws IOException {
        ReportDefinition definition = data.definition();
        var keys = definition.columnKeys();

        // Header row uses the report's display labels.
        for (int i = 0; i < definition.columns().size(); i++) {
            if (i > 0) {
                out.write(',');
            }
            out.write(escape(definition.columns().get(i).label()));
        }
        out.write("\r\n");

        for (ReportRow row : data.rows()) {
            for (int i = 0; i < keys.size(); i++) {
                if (i > 0) {
                    out.write(',');
                }
                out.write(escape(row.text(keys.get(i))));
            }
            out.write("\r\n");
        }

        // Report-level totals, matching what the PDF renders.
        if (!definition.totals().isEmpty()) {
            out.write("\r\n");
            for (ReportDefinition.Total total : definition.totals()) {
                out.write(escape(total.function() + " of " + total.label()));
                out.write(',');
                out.write(escape(data.total(total).stripTrailingZeros().toPlainString()));
                out.write("\r\n");
            }
        }

        out.flush();
    }

    static String escape(String value) {
        if (value == null || value.isEmpty()) {
            return "";
        }
        String v = value;
        char first = v.charAt(0);
        if (first == '=' || first == '+' || first == '-' || first == '@') {
            v = "'" + v;
        }
        boolean mustQuote = v.indexOf(',') >= 0 || v.indexOf('"') >= 0
                || v.indexOf('\n') >= 0 || v.indexOf('\r') >= 0;
        if (!mustQuote) {
            return v;
        }
        return '"' + v.replace("\"", "\"\"") + '"';
    }
}

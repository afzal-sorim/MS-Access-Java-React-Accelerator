package com.generated.app.report;

import java.io.OutputStream;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.List;

import org.openpdf.text.Document;
import org.openpdf.text.DocumentException;
import org.openpdf.text.Element;
import org.openpdf.text.Font;
import org.openpdf.text.FontFactory;
import org.openpdf.text.PageSize;
import org.openpdf.text.Paragraph;
import org.openpdf.text.Phrase;
import org.openpdf.text.pdf.PdfPCell;
import org.openpdf.text.pdf.PdfPTable;
import org.openpdf.text.pdf.PdfWriter;

/**
 * Renders report data as a tabular PDF with group breaks and totals.
 *
 * <p>Scope follows spec section 20: a clean modern tabular report, not a
 * pixel reproduction of the Access report layout.
 */
public final class PdfReportWriter {

    private static final Font TITLE_FONT =
            FontFactory.getFont(FontFactory.HELVETICA_BOLD, 14);
    private static final Font GROUP_FONT =
            FontFactory.getFont(FontFactory.HELVETICA_BOLD, 10);
    private static final Font HEADER_FONT =
            FontFactory.getFont(FontFactory.HELVETICA_BOLD, 9);
    private static final Font BODY_FONT =
            FontFactory.getFont(FontFactory.HELVETICA, 9);
    private static final Font TOTAL_FONT =
            FontFactory.getFont(FontFactory.HELVETICA_BOLD, 9);

    private PdfReportWriter() {
    }

    public static void write(ReportData data, OutputStream out) throws DocumentException {
        ReportDefinition definition = data.definition();
        List<String> keys = definition.columnKeys();

        // Landscape once a report gets wide enough to need it.
        Document document = new Document(
                keys.size() > 6 ? PageSize.A4.rotate() : PageSize.A4,
                36, 36, 42, 42);
        PdfWriter.getInstance(document, out);
        document.open();
        try {
            Paragraph title = new Paragraph(definition.title(), TITLE_FONT);
            title.setSpacingAfter(10f);
            document.add(title);

            if (data.rows().isEmpty()) {
                document.add(new Paragraph("No data for the selected criteria.", BODY_FONT));
                return;
            }

            List<ReportDefinition.Group> groups = definition.groups();
            if (groups.isEmpty()) {
                document.add(table(definition, data.rows(), keys));
            } else {
                writeGrouped(document, data, definition, keys, groups);
            }

            if (!definition.totals().isEmpty()) {
                Paragraph spacer = new Paragraph(" ", BODY_FONT);
                document.add(spacer);
                for (ReportDefinition.Total total : definition.totals()) {
                    document.add(new Paragraph(
                            total.function() + " of " + total.label() + ": "
                                    + format(data.total(total)),
                            TOTAL_FONT));
                }
            }
        } finally {
            document.close();
        }
    }

    /** Emit one table per group value, with a heading and per-group subtotals. */
    private static void writeGrouped(
            Document document,
            ReportData data,
            ReportDefinition definition,
            List<String> keys,
            List<ReportDefinition.Group> groups) throws DocumentException {

        // Rows arrive pre-sorted by the report's grouping levels, so a single
        // pass is enough to find the breaks.
        ReportDefinition.Group group = groups.get(0);
        List<String> detailKeys = keys.stream()
                .filter(k -> !k.equals(group.key()))
                .toList();

        int start = 0;
        List<ReportRow> rows = data.rows();
        while (start < rows.size()) {
            String current = rows.get(start).text(group.key());
            int end = start;
            while (end < rows.size() && rows.get(end).text(group.key()).equals(current)) {
                end++;
            }
            List<ReportRow> slice = rows.subList(start, end);

            Paragraph heading = new Paragraph(
                    group.label() + ": " + (current.isEmpty() ? "(none)" : current),
                    GROUP_FONT);
            heading.setSpacingBefore(8f);
            heading.setSpacingAfter(4f);
            document.add(heading);

            document.add(table(definition, slice, detailKeys));

            for (ReportDefinition.Total total : definition.totals()) {
                if (total.key().equals(group.key())) {
                    continue;
                }
                ReportData sub = new ReportData(definition, slice);
                Paragraph subtotal = new Paragraph(
                        "    " + total.label() + " subtotal: " + format(sub.total(total)),
                        TOTAL_FONT);
                subtotal.setSpacingAfter(4f);
                document.add(subtotal);
            }

            start = end;
        }
    }

    private static PdfPTable table(
            ReportDefinition definition,
            List<ReportRow> rows,
            List<String> keys) throws DocumentException {

        PdfPTable table = new PdfPTable(Math.max(keys.size(), 1));
        table.setWidthPercentage(100f);
        table.setHeaderRows(1);

        for (String key : keys) {
            ReportDefinition.Column column = definition.column(key);
            String label = column == null ? key : column.label();
            PdfPCell cell = new PdfPCell(new Phrase(label, HEADER_FONT));
            cell.setHorizontalAlignment(Element.ALIGN_LEFT);
            cell.setPaddingBottom(4f);
            table.addCell(cell);
        }

        for (ReportRow row : rows) {
            for (String key : keys) {
                ReportDefinition.Column column = definition.column(key);
                boolean numeric = column != null && column.numeric();
                String text = numeric
                        ? formatNullable(row.number(key), row.text(key))
                        : row.text(key);
                PdfPCell cell = new PdfPCell(new Phrase(text, BODY_FONT));
                cell.setHorizontalAlignment(
                        numeric ? Element.ALIGN_RIGHT : Element.ALIGN_LEFT);
                table.addCell(cell);
            }
        }
        return table;
    }

    private static String formatNullable(BigDecimal value, String fallback) {
        return value == null ? fallback : format(value);
    }

    private static String format(BigDecimal value) {
        if (value == null) {
            return "";
        }
        return value.setScale(2, RoundingMode.HALF_UP)
                .stripTrailingZeros()
                .toPlainString();
    }
}

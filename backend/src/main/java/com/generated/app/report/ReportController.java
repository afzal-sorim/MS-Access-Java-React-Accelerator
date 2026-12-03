package com.generated.app.report;

import java.io.IOException;
import java.io.StringWriter;
import java.util.List;
import java.util.Map;

import org.openpdf.text.DocumentException;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * Report endpoints: JSON metadata, JSON data, CSV and PDF exports.
 */
@RestController
@RequestMapping("/api/reports")
public class ReportController {

    private final ReportService reportService;

    public ReportController(ReportService reportService) {
        this.reportService = reportService;
    }

    /** List available reports and the parameters each one needs. */
    @GetMapping
    public List<ReportSummary> list() {
        return reportService.list().stream()
                .map(d -> new ReportSummary(
                        d.name(),
                        d.title(),
                        d.endpoint(),
                        d.supportStatus(),
                        d.columns(),
                        d.parameters(),
                        d.notes()))
                .toList();
    }

    /** Run a report and return its rows as JSON. */
    @GetMapping("/{endpoint}")
    public ReportResponse json(
            @PathVariable String endpoint,
            @RequestParam(required = false) Map<String, String> params) {

        ReportData data = reportService.run(endpoint, params);
        return new ReportResponse(
                data.definition().name(),
                data.definition().title(),
                data.definition().columns(),
                data.rows().stream().map(ReportRow::asMap).toList(),
                data.rowCount());
    }

    /** Export a report as CSV. */
    @GetMapping("/{endpoint}/csv")
    public ResponseEntity<String> csv(
            @PathVariable String endpoint,
            @RequestParam(required = false) Map<String, String> params) {

        ReportData data = reportService.run(endpoint, params);
        StringWriter writer = new StringWriter();
        try {
            CsvReportWriter.write(data, writer);
        } catch (IOException ex) {
            throw new ReportRenderingException("Failed to render CSV for " + endpoint, ex);
        }

        return ResponseEntity.ok()
                .contentType(new MediaType("text", "csv", java.nio.charset.StandardCharsets.UTF_8))
                .header(HttpHeaders.CONTENT_DISPOSITION,
                        attachment(data.definition().endpoint() + ".csv"))
                .body(writer.toString());
    }

    /** Render a report as PDF. */
    @GetMapping("/{endpoint}/pdf")
    public ResponseEntity<byte[]> pdf(
            @PathVariable String endpoint,
            @RequestParam(required = false) Map<String, String> params) {

        ReportData data = reportService.run(endpoint, params);
        java.io.ByteArrayOutputStream buffer = new java.io.ByteArrayOutputStream();
        try {
            PdfReportWriter.write(data, buffer);
        } catch (DocumentException ex) {
            throw new ReportRenderingException("Failed to render PDF for " + endpoint, ex);
        }

        return ResponseEntity.ok()
                .contentType(MediaType.APPLICATION_PDF)
                .header(HttpHeaders.CONTENT_DISPOSITION,
                        attachment(data.definition().endpoint() + ".pdf"))
                .body(buffer.toByteArray());
    }

    private static String attachment(String filename) {
        return "attachment; filename=\"" + filename.replace("\"", "") + "\"";
    }

    @ExceptionHandler(ReportService.ReportNotFoundException.class)
    public ResponseEntity<Map<String, String>> notFound(
            ReportService.ReportNotFoundException ex) {
        return ResponseEntity.status(404).body(Map.of("error", ex.getMessage()));
    }

    @ExceptionHandler(IllegalArgumentException.class)
    public ResponseEntity<Map<String, String>> badRequest(IllegalArgumentException ex) {
        return ResponseEntity.badRequest().body(Map.of("error", ex.getMessage()));
    }

    /** Report metadata for the frontend's parameter form. */
    public record ReportSummary(
            String name,
            String title,
            String endpoint,
            String supportStatus,
            List<ReportDefinition.Column> columns,
            List<ReportDefinition.Parameter> parameters,
            List<String> notes) {}

    /** Report rows plus the column metadata needed to render them. */
    public record ReportResponse(
            String name,
            String title,
            List<ReportDefinition.Column> columns,
            List<Map<String, Object>> rows,
            int rowCount) {}

    /** Thrown when a report's bytes could not be produced. */
    public static class ReportRenderingException extends RuntimeException {
        public ReportRenderingException(String message, Throwable cause) {
            super(message, cause);
        }
    }
}

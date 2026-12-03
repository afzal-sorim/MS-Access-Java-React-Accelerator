package com.generated.app.report;

import java.util.List;
import java.util.Map;

import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Executes converted Access reports.
 *
 * <p>SQL comes from {@link ReportRegistry} (generated, fixed at build time)
 * and request values are always bound by name, so no request input can reach
 * the statement text.
 */
@Service
public class ReportService {

    private final NamedParameterJdbcTemplate jdbc;

    public ReportService(NamedParameterJdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    /** All registered reports. */
    public List<ReportDefinition> list() {
        return ReportRegistry.all();
    }

    /**
     * Run a report.
     *
     * @param endpoint the report's URL slug
     * @param params raw request parameters, resolved against the report's
     *        declared parameter list
     * @throws ReportNotFoundException if no report has that slug
     * @throws IllegalArgumentException if a required parameter is missing or
     *         has the wrong type
     */
    @Transactional(readOnly = true)
    public ReportData run(String endpoint, Map<String, String> params) {
        ReportDefinition definition = ReportRegistry.find(endpoint)
                .orElseThrow(() -> new ReportNotFoundException(endpoint));

        Map<String, Object> bound = definition.bind(params);
        List<ReportRow> rows = jdbc.query(
                definition.sql(),
                bound,
                (rs, rowNum) -> {
                    var meta = rs.getMetaData();
                    int columns = meta.getColumnCount();
                    Map<String, Object> values = new java.util.LinkedHashMap<>();
                    for (int i = 1; i <= columns; i++) {
                        String label = meta.getColumnLabel(i);
                        values.put(label == null ? meta.getColumnName(i) : label,
                                   rs.getObject(i));
                    }
                    return new ReportRow(values);
                });

        return new ReportData(definition, rows);
    }

    /** Thrown when a report slug does not exist. */
    public static class ReportNotFoundException extends RuntimeException {
        public ReportNotFoundException(String endpoint) {
            super("No such report: " + endpoint);
        }
    }
}

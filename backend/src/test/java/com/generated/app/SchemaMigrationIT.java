package com.generated.app;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Point TEST_DB_URL / TEST_DB_USER / TEST_DB_PASSWORD at an EMPTY PostgreSQL
 * database. Context startup itself proves Flyway ran and Hibernate
 * ddl-auto=validate accepted every entity mapping.
 */
@SpringBootTest
@EnabledIfEnvironmentVariable(named = "TEST_DB_URL", matches = ".+")
class SchemaMigrationIT {

    @DynamicPropertySource
    static void db(DynamicPropertyRegistry r) {
        r.add("spring.datasource.url", () -> System.getenv("TEST_DB_URL"));
        r.add("spring.datasource.username", () -> System.getenv().getOrDefault("TEST_DB_USER", "postgres"));
        r.add("spring.datasource.password", () -> System.getenv().getOrDefault("TEST_DB_PASSWORD", "postgres"));
    }

    @Autowired
    JdbcTemplate jdbc;

    @Test
    void flywayCreatedEveryEntityTable() {
        for (String t : List.of("tbladdresses_eoc", "tbladdresstypes_eoc", "tblappointments_eoc", "tblauditlog_eoc", "tblcities_eoc", "tblcountries_eoc", "tbldepartments_eoc", "tbldocuments_eoc", "tblemails_eoc", "tblemailtypes_eoc", "tblemergencycontacts_eoc", "tblemploymenthistory_eoc", "tblgroupmembers_eoc", "tblgroups_eoc", "tblinteractions_eoc", "tbllanguages_eoc", "tblnotes_eoc", "tblorganizations_eoc", "tblpeople_eoc", "tblpersonlanguages_eoc", "tblpersonrelationships_eoc", "tblpersonskills_eoc", "tblphonenumbers_eoc", "tblphonetypes_eoc", "tblpositions_eoc", "tblskills_eoc", "tblstates_eoc", "tblsystemsettings_eoc", "tbltaskpriorities_eoc", "tbltasks_eoc", "tbltaskstatuses_eoc", "tblusers_eoc")) {
            Integer n = jdbc.queryForObject(
                "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
                Integer.class, "fe_rv", t);
            assertEquals(1, n, "missing table fe_rv." + t);
        }
    }
}

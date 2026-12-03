package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblEmploymentHistory: verifies field mapping round-trips. */
class TblEmploymentHistoryTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblEmploymentHistory());
    }

    @Test
    void fieldsRoundTrip() {
        TblEmploymentHistory entity = new TblEmploymentHistory();
        Long v0 = 1L;
        entity.setEmploymentHistoryID(v0);
        assertEquals(v0, entity.getEmploymentHistoryID());
        LocalDateTime v5 = LocalDateTime.of(2024, 1, 6, 10, 0);
        entity.setStartDate(v5);
        assertEquals(v5, entity.getStartDate());
        LocalDateTime v6 = LocalDateTime.of(2024, 1, 7, 10, 0);
        entity.setEndDate(v6);
        assertEquals(v6, entity.getEndDate());
        String v7 = "value7";
        entity.setEmploymentType(v7);
        assertEquals(v7, entity.getEmploymentType());
        BigDecimal v8 = new BigDecimal("9.25");
        entity.setSalary(v8);
        assertEquals(v8, entity.getSalary());
        String v9 = "value9";
        entity.setTerminationReason(v9);
        assertEquals(v9, entity.getTerminationReason());
    }
}

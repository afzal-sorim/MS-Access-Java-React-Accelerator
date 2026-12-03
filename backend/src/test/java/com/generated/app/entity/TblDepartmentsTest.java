package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblDepartments: verifies field mapping round-trips. */
class TblDepartmentsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblDepartments());
    }

    @Test
    void fieldsRoundTrip() {
        TblDepartments entity = new TblDepartments();
        Long v0 = 1L;
        entity.setDepartmentID(v0);
        assertEquals(v0, entity.getDepartmentID());
        String v2 = "value2";
        entity.setDepartmentName(v2);
        assertEquals(v2, entity.getDepartmentName());
        BigDecimal v4 = new BigDecimal("5.25");
        entity.setBudget(v4);
        assertEquals(v4, entity.getBudget());
        Boolean v5 = Boolean.TRUE;
        entity.setIsActive(v5);
        assertEquals(v5, entity.getIsActive());
    }
}

package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblPositions: verifies field mapping round-trips. */
class TblPositionsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblPositions());
    }

    @Test
    void fieldsRoundTrip() {
        TblPositions entity = new TblPositions();
        Long v0 = 1L;
        entity.setPositionID(v0);
        assertEquals(v0, entity.getPositionID());
        String v2 = "value2";
        entity.setPositionTitle(v2);
        assertEquals(v2, entity.getPositionTitle());
        BigDecimal v3 = new BigDecimal("4.25");
        entity.setMinSalary(v3);
        assertEquals(v3, entity.getMinSalary());
        BigDecimal v4 = new BigDecimal("5.25");
        entity.setMaxSalary(v4);
        assertEquals(v4, entity.getMaxSalary());
        Boolean v5 = Boolean.TRUE;
        entity.setIsActive(v5);
        assertEquals(v5, entity.getIsActive());
    }
}

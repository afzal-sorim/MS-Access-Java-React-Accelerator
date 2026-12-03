package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblTaskPriorities: verifies field mapping round-trips. */
class TblTaskPrioritiesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblTaskPriorities());
    }

    @Test
    void fieldsRoundTrip() {
        TblTaskPriorities entity = new TblTaskPriorities();
        Long v0 = 1L;
        entity.setPriorityID(v0);
        assertEquals(v0, entity.getPriorityID());
        String v1 = "value1";
        entity.setPriorityName(v1);
        assertEquals(v1, entity.getPriorityName());
        String v2 = "value2";
        entity.setColor(v2);
        assertEquals(v2, entity.getColor());
    }
}

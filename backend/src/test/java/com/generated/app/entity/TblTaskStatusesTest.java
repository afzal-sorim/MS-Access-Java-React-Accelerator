package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblTaskStatuses: verifies field mapping round-trips. */
class TblTaskStatusesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblTaskStatuses());
    }

    @Test
    void fieldsRoundTrip() {
        TblTaskStatuses entity = new TblTaskStatuses();
        Long v0 = 1L;
        entity.setStatusID(v0);
        assertEquals(v0, entity.getStatusID());
        String v1 = "value1";
        entity.setStatusName(v1);
        assertEquals(v1, entity.getStatusName());
    }
}

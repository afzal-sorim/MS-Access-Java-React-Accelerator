package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblStates: verifies field mapping round-trips. */
class TblStatesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblStates());
    }

    @Test
    void fieldsRoundTrip() {
        TblStates entity = new TblStates();
        Long v0 = 1L;
        entity.setStateID(v0);
        assertEquals(v0, entity.getStateID());
        String v2 = "value2";
        entity.setStateName(v2);
        assertEquals(v2, entity.getStateName());
        String v3 = "value3";
        entity.setStateCode(v3);
        assertEquals(v3, entity.getStateCode());
    }
}

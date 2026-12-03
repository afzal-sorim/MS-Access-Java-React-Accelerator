package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblEmailTypes: verifies field mapping round-trips. */
class TblEmailTypesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblEmailTypes());
    }

    @Test
    void fieldsRoundTrip() {
        TblEmailTypes entity = new TblEmailTypes();
        Long v0 = 1L;
        entity.setEmailTypeID(v0);
        assertEquals(v0, entity.getEmailTypeID());
        String v1 = "value1";
        entity.setTypeName(v1);
        assertEquals(v1, entity.getTypeName());
    }
}

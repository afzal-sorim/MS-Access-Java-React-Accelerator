package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblPhoneTypes: verifies field mapping round-trips. */
class TblPhoneTypesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblPhoneTypes());
    }

    @Test
    void fieldsRoundTrip() {
        TblPhoneTypes entity = new TblPhoneTypes();
        Long v0 = 1L;
        entity.setPhoneTypeID(v0);
        assertEquals(v0, entity.getPhoneTypeID());
        String v1 = "value1";
        entity.setTypeName(v1);
        assertEquals(v1, entity.getTypeName());
    }
}

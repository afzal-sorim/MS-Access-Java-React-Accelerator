package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblPhoneNumbers: verifies field mapping round-trips. */
class TblPhoneNumbersTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblPhoneNumbers());
    }

    @Test
    void fieldsRoundTrip() {
        TblPhoneNumbers entity = new TblPhoneNumbers();
        Long v0 = 1L;
        entity.setPhoneID(v0);
        assertEquals(v0, entity.getPhoneID());
        String v3 = "value3";
        entity.setPhoneNumber(v3);
        assertEquals(v3, entity.getPhoneNumber());
        String v4 = "value4";
        entity.setExtension(v4);
        assertEquals(v4, entity.getExtension());
        Boolean v5 = Boolean.TRUE;
        entity.setIsPrimary(v5);
        assertEquals(v5, entity.getIsPrimary());
    }
}

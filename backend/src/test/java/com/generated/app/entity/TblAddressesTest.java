package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblAddresses: verifies field mapping round-trips. */
class TblAddressesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblAddresses());
    }

    @Test
    void fieldsRoundTrip() {
        TblAddresses entity = new TblAddresses();
        Long v0 = 1L;
        entity.setAddressID(v0);
        assertEquals(v0, entity.getAddressID());
        String v3 = "value3";
        entity.setAddressLine1(v3);
        assertEquals(v3, entity.getAddressLine1());
        String v4 = "value4";
        entity.setAddressLine2(v4);
        assertEquals(v4, entity.getAddressLine2());
        String v8 = "value8";
        entity.setPostalCode(v8);
        assertEquals(v8, entity.getPostalCode());
        Boolean v9 = Boolean.TRUE;
        entity.setIsPrimary(v9);
        assertEquals(v9, entity.getIsPrimary());
    }
}

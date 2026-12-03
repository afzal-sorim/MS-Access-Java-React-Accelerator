package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblAddressTypes: verifies field mapping round-trips. */
class TblAddressTypesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblAddressTypes());
    }

    @Test
    void fieldsRoundTrip() {
        TblAddressTypes entity = new TblAddressTypes();
        Long v0 = 1L;
        entity.setAddressTypeID(v0);
        assertEquals(v0, entity.getAddressTypeID());
        String v1 = "value1";
        entity.setTypeName(v1);
        assertEquals(v1, entity.getTypeName());
    }
}

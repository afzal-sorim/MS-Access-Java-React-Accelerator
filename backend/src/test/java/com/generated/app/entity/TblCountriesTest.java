package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblCountries: verifies field mapping round-trips. */
class TblCountriesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblCountries());
    }

    @Test
    void fieldsRoundTrip() {
        TblCountries entity = new TblCountries();
        Long v0 = 1L;
        entity.setCountryID(v0);
        assertEquals(v0, entity.getCountryID());
        String v1 = "value1";
        entity.setCountryName(v1);
        assertEquals(v1, entity.getCountryName());
        String v2 = "value2";
        entity.setCountryCode(v2);
        assertEquals(v2, entity.getCountryCode());
        Boolean v3 = Boolean.TRUE;
        entity.setIsActive(v3);
        assertEquals(v3, entity.getIsActive());
    }
}

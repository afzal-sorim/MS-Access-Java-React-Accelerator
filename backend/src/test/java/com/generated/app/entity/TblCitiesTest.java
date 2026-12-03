package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblCities: verifies field mapping round-trips. */
class TblCitiesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblCities());
    }

    @Test
    void fieldsRoundTrip() {
        TblCities entity = new TblCities();
        Long v0 = 1L;
        entity.setCityID(v0);
        assertEquals(v0, entity.getCityID());
        String v2 = "value2";
        entity.setCityName(v2);
        assertEquals(v2, entity.getCityName());
    }
}

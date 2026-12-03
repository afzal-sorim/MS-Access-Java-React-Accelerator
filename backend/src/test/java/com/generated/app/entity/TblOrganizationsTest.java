package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblOrganizations: verifies field mapping round-trips. */
class TblOrganizationsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblOrganizations());
    }

    @Test
    void fieldsRoundTrip() {
        TblOrganizations entity = new TblOrganizations();
        Long v0 = 1L;
        entity.setOrganizationID(v0);
        assertEquals(v0, entity.getOrganizationID());
        String v1 = "value1";
        entity.setOrganizationName(v1);
        assertEquals(v1, entity.getOrganizationName());
        String v2 = "value2";
        entity.setIndustry(v2);
        assertEquals(v2, entity.getIndustry());
        String v3 = "value3";
        entity.setWebsite(v3);
        assertEquals(v3, entity.getWebsite());
        Boolean v5 = Boolean.TRUE;
        entity.setIsActive(v5);
        assertEquals(v5, entity.getIsActive());
        LocalDateTime v6 = LocalDateTime.of(2024, 1, 7, 10, 0);
        entity.setCreatedDate(v6);
        assertEquals(v6, entity.getCreatedDate());
    }
}

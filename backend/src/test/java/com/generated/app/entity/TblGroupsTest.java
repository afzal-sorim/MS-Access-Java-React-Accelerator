package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblGroups: verifies field mapping round-trips. */
class TblGroupsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblGroups());
    }

    @Test
    void fieldsRoundTrip() {
        TblGroups entity = new TblGroups();
        Long v0 = 1L;
        entity.setGroupID(v0);
        assertEquals(v0, entity.getGroupID());
        String v1 = "value1";
        entity.setGroupName(v1);
        assertEquals(v1, entity.getGroupName());
        String v2 = "value2";
        entity.setDescription(v2);
        assertEquals(v2, entity.getDescription());
        Boolean v3 = Boolean.TRUE;
        entity.setIsActive(v3);
        assertEquals(v3, entity.getIsActive());
        LocalDateTime v4 = LocalDateTime.of(2024, 1, 5, 10, 0);
        entity.setCreatedDate(v4);
        assertEquals(v4, entity.getCreatedDate());
    }
}

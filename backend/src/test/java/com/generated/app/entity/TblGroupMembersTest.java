package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblGroupMembers: verifies field mapping round-trips. */
class TblGroupMembersTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblGroupMembers());
    }

    @Test
    void fieldsRoundTrip() {
        TblGroupMembers entity = new TblGroupMembers();
        Long v0 = 1L;
        entity.setGroupMemberID(v0);
        assertEquals(v0, entity.getGroupMemberID());
        LocalDateTime v3 = LocalDateTime.of(2024, 1, 4, 10, 0);
        entity.setJoinedDate(v3);
        assertEquals(v3, entity.getJoinedDate());
        String v4 = "value4";
        entity.setRole(v4);
        assertEquals(v4, entity.getRole());
    }
}

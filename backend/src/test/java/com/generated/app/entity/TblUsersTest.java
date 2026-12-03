package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblUsers: verifies field mapping round-trips. */
class TblUsersTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblUsers());
    }

    @Test
    void fieldsRoundTrip() {
        TblUsers entity = new TblUsers();
        Long v0 = 1L;
        entity.setUserID(v0);
        assertEquals(v0, entity.getUserID());
        String v1 = "value1";
        entity.setUserName(v1);
        assertEquals(v1, entity.getUserName());
        String v2 = "value2";
        entity.setFullName(v2);
        assertEquals(v2, entity.getFullName());
        String v3 = "value3";
        entity.setEmailAddress(v3);
        assertEquals(v3, entity.getEmailAddress());
        String v4 = "value4";
        entity.setRole(v4);
        assertEquals(v4, entity.getRole());
        Boolean v5 = Boolean.TRUE;
        entity.setIsActive(v5);
        assertEquals(v5, entity.getIsActive());
    }
}

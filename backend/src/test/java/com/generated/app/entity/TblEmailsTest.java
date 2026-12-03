package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblEmails: verifies field mapping round-trips. */
class TblEmailsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblEmails());
    }

    @Test
    void fieldsRoundTrip() {
        TblEmails entity = new TblEmails();
        Long v0 = 1L;
        entity.setEmailID(v0);
        assertEquals(v0, entity.getEmailID());
        String v3 = "value3";
        entity.setEmailAddress(v3);
        assertEquals(v3, entity.getEmailAddress());
        Boolean v4 = Boolean.TRUE;
        entity.setIsPrimary(v4);
        assertEquals(v4, entity.getIsPrimary());
    }
}

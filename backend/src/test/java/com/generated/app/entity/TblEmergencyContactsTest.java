package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblEmergencyContacts: verifies field mapping round-trips. */
class TblEmergencyContactsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblEmergencyContacts());
    }

    @Test
    void fieldsRoundTrip() {
        TblEmergencyContacts entity = new TblEmergencyContacts();
        Long v0 = 1L;
        entity.setEmergencyContactID(v0);
        assertEquals(v0, entity.getEmergencyContactID());
        String v2 = "value2";
        entity.setContactName(v2);
        assertEquals(v2, entity.getContactName());
        String v3 = "value3";
        entity.setRelationship(v3);
        assertEquals(v3, entity.getRelationship());
        String v4 = "value4";
        entity.setPhoneNumber(v4);
        assertEquals(v4, entity.getPhoneNumber());
        String v5 = "value5";
        entity.setEmailAddress(v5);
        assertEquals(v5, entity.getEmailAddress());
    }
}

package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblPersonRelationships: verifies field mapping round-trips. */
class TblPersonRelationshipsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblPersonRelationships());
    }

    @Test
    void fieldsRoundTrip() {
        TblPersonRelationships entity = new TblPersonRelationships();
        Long v0 = 1L;
        entity.setRelationshipID(v0);
        assertEquals(v0, entity.getRelationshipID());
        String v3 = "value3";
        entity.setRelationshipType(v3);
        assertEquals(v3, entity.getRelationshipType());
        String v4 = "value4";
        entity.setNotes(v4);
        assertEquals(v4, entity.getNotes());
    }
}

package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblInteractions: verifies field mapping round-trips. */
class TblInteractionsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblInteractions());
    }

    @Test
    void fieldsRoundTrip() {
        TblInteractions entity = new TblInteractions();
        Long v0 = 1L;
        entity.setInteractionID(v0);
        assertEquals(v0, entity.getInteractionID());
        LocalDateTime v2 = LocalDateTime.of(2024, 1, 3, 10, 0);
        entity.setInteractionDate(v2);
        assertEquals(v2, entity.getInteractionDate());
        String v3 = "value3";
        entity.setInteractionType(v3);
        assertEquals(v3, entity.getInteractionType());
        String v4 = "value4";
        entity.setSummary(v4);
        assertEquals(v4, entity.getSummary());
        String v5 = "value5";
        entity.setDetails(v5);
        assertEquals(v5, entity.getDetails());
        Boolean v6 = Boolean.TRUE;
        entity.setFollowUpRequired(v6);
        assertEquals(v6, entity.getFollowUpRequired());
    }
}

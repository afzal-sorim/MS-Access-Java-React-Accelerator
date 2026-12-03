package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblNotes: verifies field mapping round-trips. */
class TblNotesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblNotes());
    }

    @Test
    void fieldsRoundTrip() {
        TblNotes entity = new TblNotes();
        Long v0 = 1L;
        entity.setNoteID(v0);
        assertEquals(v0, entity.getNoteID());
        String v2 = "value2";
        entity.setSubject(v2);
        assertEquals(v2, entity.getSubject());
        String v3 = "value3";
        entity.setNoteText(v3);
        assertEquals(v3, entity.getNoteText());
        LocalDateTime v5 = LocalDateTime.of(2024, 1, 6, 10, 0);
        entity.setCreatedDate(v5);
        assertEquals(v5, entity.getCreatedDate());
    }
}

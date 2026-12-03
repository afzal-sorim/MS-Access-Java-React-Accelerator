package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblAppointments: verifies field mapping round-trips. */
class TblAppointmentsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblAppointments());
    }

    @Test
    void fieldsRoundTrip() {
        TblAppointments entity = new TblAppointments();
        Long v0 = 1L;
        entity.setAppointmentID(v0);
        assertEquals(v0, entity.getAppointmentID());
        String v2 = "value2";
        entity.setTitle(v2);
        assertEquals(v2, entity.getTitle());
        String v3 = "value3";
        entity.setLocation(v3);
        assertEquals(v3, entity.getLocation());
        LocalDateTime v4 = LocalDateTime.of(2024, 1, 5, 10, 0);
        entity.setStartDateTime(v4);
        assertEquals(v4, entity.getStartDateTime());
        LocalDateTime v5 = LocalDateTime.of(2024, 1, 6, 10, 0);
        entity.setEndDateTime(v5);
        assertEquals(v5, entity.getEndDateTime());
        String v6 = "value6";
        entity.setNotes(v6);
        assertEquals(v6, entity.getNotes());
    }
}

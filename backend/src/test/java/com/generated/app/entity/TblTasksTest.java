package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblTasks: verifies field mapping round-trips. */
class TblTasksTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblTasks());
    }

    @Test
    void fieldsRoundTrip() {
        TblTasks entity = new TblTasks();
        Long v0 = 1L;
        entity.setTaskID(v0);
        assertEquals(v0, entity.getTaskID());
        String v2 = "value2";
        entity.setTitle(v2);
        assertEquals(v2, entity.getTitle());
        String v3 = "value3";
        entity.setDescription(v3);
        assertEquals(v3, entity.getDescription());
        LocalDateTime v4 = LocalDateTime.of(2024, 1, 5, 10, 0);
        entity.setDueDate(v4);
        assertEquals(v4, entity.getDueDate());
        LocalDateTime v8 = LocalDateTime.of(2024, 1, 9, 10, 0);
        entity.setCreatedDate(v8);
        assertEquals(v8, entity.getCreatedDate());
        LocalDateTime v9 = LocalDateTime.of(2024, 1, 10, 10, 0);
        entity.setCompletedDate(v9);
        assertEquals(v9, entity.getCompletedDate());
    }
}

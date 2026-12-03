package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblAuditLog: verifies field mapping round-trips. */
class TblAuditLogTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblAuditLog());
    }

    @Test
    void fieldsRoundTrip() {
        TblAuditLog entity = new TblAuditLog();
        Long v0 = 1L;
        entity.setAuditID(v0);
        assertEquals(v0, entity.getAuditID());
        String v1 = "value1";
        entity.setTableName(v1);
        assertEquals(v1, entity.getTableName());
        Long v2 = 3L;
        entity.setRecordID(v2);
        assertEquals(v2, entity.getRecordID());
        String v3 = "value3";
        entity.setAction(v3);
        assertEquals(v3, entity.getAction());
        LocalDateTime v5 = LocalDateTime.of(2024, 1, 6, 10, 0);
        entity.setChangeDate(v5);
        assertEquals(v5, entity.getChangeDate());
        String v6 = "value6";
        entity.setOldValue(v6);
        assertEquals(v6, entity.getOldValue());
        String v7 = "value7";
        entity.setNewValue(v7);
        assertEquals(v7, entity.getNewValue());
    }
}

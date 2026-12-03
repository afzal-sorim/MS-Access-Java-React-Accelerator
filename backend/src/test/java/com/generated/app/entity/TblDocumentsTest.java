package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblDocuments: verifies field mapping round-trips. */
class TblDocumentsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblDocuments());
    }

    @Test
    void fieldsRoundTrip() {
        TblDocuments entity = new TblDocuments();
        Long v0 = 1L;
        entity.setDocumentID(v0);
        assertEquals(v0, entity.getDocumentID());
        String v2 = "value2";
        entity.setDocumentName(v2);
        assertEquals(v2, entity.getDocumentName());
        String v3 = "value3";
        entity.setCategory(v3);
        assertEquals(v3, entity.getCategory());
        String v4 = "value4";
        entity.setFilePath(v4);
        assertEquals(v4, entity.getFilePath());
        LocalDateTime v5 = LocalDateTime.of(2024, 1, 6, 10, 0);
        entity.setUploadDate(v5);
        assertEquals(v5, entity.getUploadDate());
        LocalDateTime v6 = LocalDateTime.of(2024, 1, 7, 10, 0);
        entity.setExpiryDate(v6);
        assertEquals(v6, entity.getExpiryDate());
    }
}

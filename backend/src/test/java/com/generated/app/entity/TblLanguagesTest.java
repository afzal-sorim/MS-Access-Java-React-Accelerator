package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblLanguages: verifies field mapping round-trips. */
class TblLanguagesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblLanguages());
    }

    @Test
    void fieldsRoundTrip() {
        TblLanguages entity = new TblLanguages();
        Long v0 = 1L;
        entity.setLanguageID(v0);
        assertEquals(v0, entity.getLanguageID());
        String v1 = "value1";
        entity.setLanguageName(v1);
        assertEquals(v1, entity.getLanguageName());
        String v2 = "value2";
        entity.setNativeName(v2);
        assertEquals(v2, entity.getNativeName());
    }
}

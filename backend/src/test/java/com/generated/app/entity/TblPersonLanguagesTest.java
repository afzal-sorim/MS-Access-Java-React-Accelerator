package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblPersonLanguages: verifies field mapping round-trips. */
class TblPersonLanguagesTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblPersonLanguages());
    }

    @Test
    void fieldsRoundTrip() {
        TblPersonLanguages entity = new TblPersonLanguages();
        Long v0 = 1L;
        entity.setPersonLanguageID(v0);
        assertEquals(v0, entity.getPersonLanguageID());
        String v3 = "value3";
        entity.setFluency(v3);
        assertEquals(v3, entity.getFluency());
    }
}

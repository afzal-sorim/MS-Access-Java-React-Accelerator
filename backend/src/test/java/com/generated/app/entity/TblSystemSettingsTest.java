package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblSystemSettings: verifies field mapping round-trips. */
class TblSystemSettingsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblSystemSettings());
    }

    @Test
    void fieldsRoundTrip() {
        TblSystemSettings entity = new TblSystemSettings();
        Long v0 = 1L;
        entity.setSettingID(v0);
        assertEquals(v0, entity.getSettingID());
        String v1 = "value1";
        entity.setSettingName(v1);
        assertEquals(v1, entity.getSettingName());
        String v2 = "value2";
        entity.setSettingValue(v2);
        assertEquals(v2, entity.getSettingValue());
        String v3 = "value3";
        entity.setDescription(v3);
        assertEquals(v3, entity.getDescription());
    }
}

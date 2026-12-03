package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblSkills: verifies field mapping round-trips. */
class TblSkillsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblSkills());
    }

    @Test
    void fieldsRoundTrip() {
        TblSkills entity = new TblSkills();
        Long v0 = 1L;
        entity.setSkillID(v0);
        assertEquals(v0, entity.getSkillID());
        String v1 = "value1";
        entity.setSkillName(v1);
        assertEquals(v1, entity.getSkillName());
        String v2 = "value2";
        entity.setSkillCategory(v2);
        assertEquals(v2, entity.getSkillCategory());
        String v3 = "value3";
        entity.setDescription(v3);
        assertEquals(v3, entity.getDescription());
    }
}

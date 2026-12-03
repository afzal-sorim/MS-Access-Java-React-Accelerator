package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblPersonSkills: verifies field mapping round-trips. */
class TblPersonSkillsTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblPersonSkills());
    }

    @Test
    void fieldsRoundTrip() {
        TblPersonSkills entity = new TblPersonSkills();
        Long v0 = 1L;
        entity.setPersonSkillID(v0);
        assertEquals(v0, entity.getPersonSkillID());
        String v3 = "value3";
        entity.setProficiencyLevel(v3);
        assertEquals(v3, entity.getProficiencyLevel());
        Float v4 = 5.5f;
        entity.setYearsExperience(v4);
        assertEquals(v4, entity.getYearsExperience());
        Boolean v5 = Boolean.TRUE;
        entity.setCertified(v5);
        assertEquals(v5, entity.getCertified());
    }
}

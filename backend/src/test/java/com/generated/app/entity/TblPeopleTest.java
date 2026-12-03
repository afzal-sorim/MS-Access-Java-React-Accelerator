package com.generated.app.entity;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.*;

/** Generated from Access table tblPeople: verifies field mapping round-trips. */
class TblPeopleTest {

    @Test
    void createsEmptyEntity() {
        assertNotNull(new TblPeople());
    }

    @Test
    void fieldsRoundTrip() {
        TblPeople entity = new TblPeople();
        Long v0 = 1L;
        entity.setPersonID(v0);
        assertEquals(v0, entity.getPersonID());
        String v1 = "value1";
        entity.setFirstName(v1);
        assertEquals(v1, entity.getFirstName());
        String v2 = "value2";
        entity.setLastName(v2);
        assertEquals(v2, entity.getLastName());
        String v3 = "value3";
        entity.setMiddleName(v3);
        assertEquals(v3, entity.getMiddleName());
        String v4 = "value4";
        entity.setPreferredName(v4);
        assertEquals(v4, entity.getPreferredName());
        LocalDateTime v5 = LocalDateTime.of(2024, 1, 6, 10, 0);
        entity.setDateOfBirth(v5);
        assertEquals(v5, entity.getDateOfBirth());
        String v6 = "value6";
        entity.setGender(v6);
        assertEquals(v6, entity.getGender());
        String v7 = "value7";
        entity.setNationalID(v7);
        assertEquals(v7, entity.getNationalID());
        String v8 = "value8";
        entity.setMaritalStatus(v8);
        assertEquals(v8, entity.getMaritalStatus());
        String v9 = "value9";
        entity.setPhotoPath(v9);
        assertEquals(v9, entity.getPhotoPath());
        String v10 = "value10";
        entity.setJobTitle(v10);
        assertEquals(v10, entity.getJobTitle());
        LocalDateTime v11 = LocalDateTime.of(2024, 1, 12, 10, 0);
        entity.setHireDate(v11);
        assertEquals(v11, entity.getHireDate());
        Boolean v12 = Boolean.TRUE;
        entity.setIsActive(v12);
        assertEquals(v12, entity.getIsActive());
        String v17 = "value17";
        entity.setNotes(v17);
        assertEquals(v17, entity.getNotes());
        LocalDateTime v18 = LocalDateTime.of(2024, 1, 19, 10, 0);
        entity.setCreatedDate(v18);
        assertEquals(v18, entity.getCreatedDate());
        LocalDateTime v19 = LocalDateTime.of(2024, 1, 20, 10, 0);
        entity.setModifiedDate(v19);
        assertEquals(v19, entity.getModifiedDate());
    }
}

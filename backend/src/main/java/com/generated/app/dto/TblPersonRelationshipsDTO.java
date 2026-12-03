package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblPersonRelationships. Constraints come from the Access column metadata only. */
public class TblPersonRelationshipsDTO {
    private Long relationshipID;
    @NotNull(message = "PersonID is required")
    private Long personID;
    @NotNull(message = "RelatedPersonID is required")
    private Long relatedPersonID;
    @Size(max = 50, message = "RelationshipType must be at most 50 characters")
    private String relationshipType;
    private String notes;

    public Long getRelationshipID() { return relationshipID; }
    public void setRelationshipID(Long relationshipID) { this.relationshipID = relationshipID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public Long getRelatedPersonID() { return relatedPersonID; }
    public void setRelatedPersonID(Long relatedPersonID) { this.relatedPersonID = relatedPersonID; }

    public String getRelationshipType() { return relationshipType; }
    public void setRelationshipType(String relationshipType) { this.relationshipType = relationshipType; }

    public String getNotes() { return notes; }
    public void setNotes(String notes) { this.notes = notes; }

}
package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblPersonRelationships. */
@Entity
@Table(name = "tblpersonrelationships_eoc", schema = "fe_rv")
public class TblPersonRelationships {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "relationship_id")
    private Long relationshipID;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople person;

    @ManyToOne
    @JoinColumn(name = "related_person_id")
    private TblPeople relatedPerson;

    @Column(name = "relationship_type")
    private String relationshipType;

    @Column
    private String notes;

    public TblPersonRelationships() {}

    public Long getRelationshipID() { return relationshipID; }
    public void setRelationshipID(Long relationshipID) { this.relationshipID = relationshipID; }

    public TblPeople getPerson() { return person; }
    public void setPerson(TblPeople person) { this.person = person; }

    public TblPeople getRelatedPerson() { return relatedPerson; }
    public void setRelatedPerson(TblPeople relatedPerson) { this.relatedPerson = relatedPerson; }

    public String getRelationshipType() { return relationshipType; }
    public void setRelationshipType(String relationshipType) { this.relationshipType = relationshipType; }

    public String getNotes() { return notes; }
    public void setNotes(String notes) { this.notes = notes; }

}
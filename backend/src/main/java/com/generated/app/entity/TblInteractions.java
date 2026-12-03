package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblInteractions. */
@Entity
@Table(name = "tblinteractions_eoc", schema = "fe_rv")
public class TblInteractions {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "interaction_id")
    private Long interactionID;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople tblPeople;

    @Column(name = "interaction_date")
    private LocalDateTime interactionDate;

    @Column(name = "interaction_type")
    private String interactionType;

    @Column
    private String summary;

    @Column
    private String details;

    @Column(name = "follow_up_required")
    private Boolean followUpRequired;

    public TblInteractions() {}

    public Long getInteractionID() { return interactionID; }
    public void setInteractionID(Long interactionID) { this.interactionID = interactionID; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public LocalDateTime getInteractionDate() { return interactionDate; }
    public void setInteractionDate(LocalDateTime interactionDate) { this.interactionDate = interactionDate; }

    public String getInteractionType() { return interactionType; }
    public void setInteractionType(String interactionType) { this.interactionType = interactionType; }

    public String getSummary() { return summary; }
    public void setSummary(String summary) { this.summary = summary; }

    public String getDetails() { return details; }
    public void setDetails(String details) { this.details = details; }

    public Boolean getFollowUpRequired() { return followUpRequired; }
    public void setFollowUpRequired(Boolean followUpRequired) { this.followUpRequired = followUpRequired; }

}
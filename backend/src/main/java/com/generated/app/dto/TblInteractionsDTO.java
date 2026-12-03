package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblInteractions. Constraints come from the Access column metadata only. */
public class TblInteractionsDTO {
    private Long interactionID;
    private Long personID;
    private LocalDateTime interactionDate;
    @Size(max = 50, message = "InteractionType must be at most 50 characters")
    private String interactionType;
    @Size(max = 255, message = "Summary must be at most 255 characters")
    private String summary;
    private String details;
    private Boolean followUpRequired;

    public Long getInteractionID() { return interactionID; }
    public void setInteractionID(Long interactionID) { this.interactionID = interactionID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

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
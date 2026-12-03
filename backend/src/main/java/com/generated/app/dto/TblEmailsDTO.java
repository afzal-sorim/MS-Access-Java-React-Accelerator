package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblEmails. Constraints come from the Access column metadata only. */
public class TblEmailsDTO {
    private Long emailID;
    @NotNull(message = "PersonID is required")
    private Long personID;
    private Long emailTypeID;
    @Size(max = 255, message = "EmailAddress must be at most 255 characters")
    private String emailAddress;
    private Boolean isPrimary;

    public Long getEmailID() { return emailID; }
    public void setEmailID(Long emailID) { this.emailID = emailID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public Long getEmailTypeID() { return emailTypeID; }
    public void setEmailTypeID(Long emailTypeID) { this.emailTypeID = emailTypeID; }

    public String getEmailAddress() { return emailAddress; }
    public void setEmailAddress(String emailAddress) { this.emailAddress = emailAddress; }

    public Boolean getIsPrimary() { return isPrimary; }
    public void setIsPrimary(Boolean isPrimary) { this.isPrimary = isPrimary; }

}
package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblEmergencyContacts. Constraints come from the Access column metadata only. */
public class TblEmergencyContactsDTO {
    private Long emergencyContactID;
    @NotNull(message = "PersonID is required")
    private Long personID;
    @Size(max = 100, message = "ContactName must be at most 100 characters")
    private String contactName;
    @Size(max = 50, message = "Relationship must be at most 50 characters")
    private String relationship;
    @Size(max = 30, message = "PhoneNumber must be at most 30 characters")
    private String phoneNumber;
    @Size(max = 255, message = "EmailAddress must be at most 255 characters")
    private String emailAddress;

    public Long getEmergencyContactID() { return emergencyContactID; }
    public void setEmergencyContactID(Long emergencyContactID) { this.emergencyContactID = emergencyContactID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public String getContactName() { return contactName; }
    public void setContactName(String contactName) { this.contactName = contactName; }

    public String getRelationship() { return relationship; }
    public void setRelationship(String relationship) { this.relationship = relationship; }

    public String getPhoneNumber() { return phoneNumber; }
    public void setPhoneNumber(String phoneNumber) { this.phoneNumber = phoneNumber; }

    public String getEmailAddress() { return emailAddress; }
    public void setEmailAddress(String emailAddress) { this.emailAddress = emailAddress; }

}
package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblPhoneNumbers. Constraints come from the Access column metadata only. */
public class TblPhoneNumbersDTO {
    private Long phoneID;
    @NotNull(message = "PersonID is required")
    private Long personID;
    private Long phoneTypeID;
    @Size(max = 30, message = "PhoneNumber must be at most 30 characters")
    private String phoneNumber;
    @Size(max = 10, message = "Extension must be at most 10 characters")
    private String extension;
    private Boolean isPrimary;

    public Long getPhoneID() { return phoneID; }
    public void setPhoneID(Long phoneID) { this.phoneID = phoneID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public Long getPhoneTypeID() { return phoneTypeID; }
    public void setPhoneTypeID(Long phoneTypeID) { this.phoneTypeID = phoneTypeID; }

    public String getPhoneNumber() { return phoneNumber; }
    public void setPhoneNumber(String phoneNumber) { this.phoneNumber = phoneNumber; }

    public String getExtension() { return extension; }
    public void setExtension(String extension) { this.extension = extension; }

    public Boolean getIsPrimary() { return isPrimary; }
    public void setIsPrimary(Boolean isPrimary) { this.isPrimary = isPrimary; }

}
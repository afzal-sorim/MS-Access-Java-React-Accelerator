package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblAddresses. Constraints come from the Access column metadata only. */
public class TblAddressesDTO {
    private Long addressID;
    @NotNull(message = "PersonID is required")
    private Long personID;
    private Long addressTypeID;
    @Size(max = 255, message = "AddressLine1 must be at most 255 characters")
    private String addressLine1;
    @Size(max = 255, message = "AddressLine2 must be at most 255 characters")
    private String addressLine2;
    private Long cityID;
    private Long stateID;
    private Long countryID;
    @Size(max = 20, message = "PostalCode must be at most 20 characters")
    private String postalCode;
    private Boolean isPrimary;

    public Long getAddressID() { return addressID; }
    public void setAddressID(Long addressID) { this.addressID = addressID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public Long getAddressTypeID() { return addressTypeID; }
    public void setAddressTypeID(Long addressTypeID) { this.addressTypeID = addressTypeID; }

    public String getAddressLine1() { return addressLine1; }
    public void setAddressLine1(String addressLine1) { this.addressLine1 = addressLine1; }

    public String getAddressLine2() { return addressLine2; }
    public void setAddressLine2(String addressLine2) { this.addressLine2 = addressLine2; }

    public Long getCityID() { return cityID; }
    public void setCityID(Long cityID) { this.cityID = cityID; }

    public Long getStateID() { return stateID; }
    public void setStateID(Long stateID) { this.stateID = stateID; }

    public Long getCountryID() { return countryID; }
    public void setCountryID(Long countryID) { this.countryID = countryID; }

    public String getPostalCode() { return postalCode; }
    public void setPostalCode(String postalCode) { this.postalCode = postalCode; }

    public Boolean getIsPrimary() { return isPrimary; }
    public void setIsPrimary(Boolean isPrimary) { this.isPrimary = isPrimary; }

}
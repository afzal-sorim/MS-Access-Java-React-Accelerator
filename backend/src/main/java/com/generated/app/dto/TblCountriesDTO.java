package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblCountries. Constraints come from the Access column metadata only. */
public class TblCountriesDTO {
    private Long countryID;
    @NotNull(message = "CountryName is required")
    @Size(max = 100, message = "CountryName must be at most 100 characters")
    private String countryName;
    @Size(max = 3, message = "CountryCode must be at most 3 characters")
    private String countryCode;
    private Boolean isActive;

    public Long getCountryID() { return countryID; }
    public void setCountryID(Long countryID) { this.countryID = countryID; }

    public String getCountryName() { return countryName; }
    public void setCountryName(String countryName) { this.countryName = countryName; }

    public String getCountryCode() { return countryCode; }
    public void setCountryCode(String countryCode) { this.countryCode = countryCode; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

}
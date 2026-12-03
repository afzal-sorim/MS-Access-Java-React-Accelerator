package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblStates. Constraints come from the Access column metadata only. */
public class TblStatesDTO {
    private Long stateID;
    @NotNull(message = "CountryID is required")
    private Long countryID;
    @NotNull(message = "StateName is required")
    @Size(max = 100, message = "StateName must be at most 100 characters")
    private String stateName;
    @Size(max = 10, message = "StateCode must be at most 10 characters")
    private String stateCode;

    public Long getStateID() { return stateID; }
    public void setStateID(Long stateID) { this.stateID = stateID; }

    public Long getCountryID() { return countryID; }
    public void setCountryID(Long countryID) { this.countryID = countryID; }

    public String getStateName() { return stateName; }
    public void setStateName(String stateName) { this.stateName = stateName; }

    public String getStateCode() { return stateCode; }
    public void setStateCode(String stateCode) { this.stateCode = stateCode; }

}
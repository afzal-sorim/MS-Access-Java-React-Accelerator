package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblCities. Constraints come from the Access column metadata only. */
public class TblCitiesDTO {
    private Long cityID;
    @NotNull(message = "StateID is required")
    private Long stateID;
    @NotNull(message = "CityName is required")
    @Size(max = 100, message = "CityName must be at most 100 characters")
    private String cityName;

    public Long getCityID() { return cityID; }
    public void setCityID(Long cityID) { this.cityID = cityID; }

    public Long getStateID() { return stateID; }
    public void setStateID(Long stateID) { this.stateID = stateID; }

    public String getCityName() { return cityName; }
    public void setCityName(String cityName) { this.cityName = cityName; }

}
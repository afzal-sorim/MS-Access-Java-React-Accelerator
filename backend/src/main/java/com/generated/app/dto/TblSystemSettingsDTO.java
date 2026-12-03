package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblSystemSettings. Constraints come from the Access column metadata only. */
public class TblSystemSettingsDTO {
    private Long settingID;
    @NotNull(message = "SettingName is required")
    @Size(max = 100, message = "SettingName must be at most 100 characters")
    private String settingName;
    @Size(max = 255, message = "SettingValue must be at most 255 characters")
    private String settingValue;
    private String description;

    public Long getSettingID() { return settingID; }
    public void setSettingID(Long settingID) { this.settingID = settingID; }

    public String getSettingName() { return settingName; }
    public void setSettingName(String settingName) { this.settingName = settingName; }

    public String getSettingValue() { return settingValue; }
    public void setSettingValue(String settingValue) { this.settingValue = settingValue; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }

}
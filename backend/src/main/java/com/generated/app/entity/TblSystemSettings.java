package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblSystemSettings. */
@Entity
@Table(name = "tblsystemsettings_eoc", schema = "fe_rv")
public class TblSystemSettings {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "setting_id")
    private Long settingID;

    @Column(name = "setting_name", nullable = false)
    private String settingName;

    @Column(name = "setting_value")
    private String settingValue;

    @Column
    private String description;

    public TblSystemSettings() {}

    public Long getSettingID() { return settingID; }
    public void setSettingID(Long settingID) { this.settingID = settingID; }

    public String getSettingName() { return settingName; }
    public void setSettingName(String settingName) { this.settingName = settingName; }

    public String getSettingValue() { return settingValue; }
    public void setSettingValue(String settingValue) { this.settingValue = settingValue; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }

}
package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblCountries. */
@Entity
@Table(name = "tblcountries_eoc", schema = "fe_rv")
public class TblCountries {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "country_id")
    private Long countryID;

    @Column(name = "country_name", nullable = false)
    private String countryName;

    @Column(name = "country_code")
    private String countryCode;

    @Column(name = "is_active")
    private Boolean isActive;

    public TblCountries() {}

    public Long getCountryID() { return countryID; }
    public void setCountryID(Long countryID) { this.countryID = countryID; }

    public String getCountryName() { return countryName; }
    public void setCountryName(String countryName) { this.countryName = countryName; }

    public String getCountryCode() { return countryCode; }
    public void setCountryCode(String countryCode) { this.countryCode = countryCode; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

}
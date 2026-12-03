package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblAddresses. */
@Entity
@Table(name = "tbladdresses_eoc", schema = "fe_rv")
public class TblAddresses {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "address_id")
    private Long addressID;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople tblPeople;

    @ManyToOne
    @JoinColumn(name = "address_type_id")
    private TblAddressTypes tblAddressTypes;

    @Column(name = "address_line1")
    private String addressLine1;

    @Column(name = "address_line2")
    private String addressLine2;

    @ManyToOne
    @JoinColumn(name = "city_id")
    private TblCities tblCities;

    @ManyToOne
    @JoinColumn(name = "state_id")
    private TblStates tblStates;

    @ManyToOne
    @JoinColumn(name = "country_id")
    private TblCountries tblCountries;

    @Column(name = "postal_code")
    private String postalCode;

    @Column(name = "is_primary")
    private Boolean isPrimary;

    public TblAddresses() {}

    public Long getAddressID() { return addressID; }
    public void setAddressID(Long addressID) { this.addressID = addressID; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public TblAddressTypes getTblAddressTypes() { return tblAddressTypes; }
    public void setTblAddressTypes(TblAddressTypes tblAddressTypes) { this.tblAddressTypes = tblAddressTypes; }

    public String getAddressLine1() { return addressLine1; }
    public void setAddressLine1(String addressLine1) { this.addressLine1 = addressLine1; }

    public String getAddressLine2() { return addressLine2; }
    public void setAddressLine2(String addressLine2) { this.addressLine2 = addressLine2; }

    public TblCities getTblCities() { return tblCities; }
    public void setTblCities(TblCities tblCities) { this.tblCities = tblCities; }

    public TblStates getTblStates() { return tblStates; }
    public void setTblStates(TblStates tblStates) { this.tblStates = tblStates; }

    public TblCountries getTblCountries() { return tblCountries; }
    public void setTblCountries(TblCountries tblCountries) { this.tblCountries = tblCountries; }

    public String getPostalCode() { return postalCode; }
    public void setPostalCode(String postalCode) { this.postalCode = postalCode; }

    public Boolean getIsPrimary() { return isPrimary; }
    public void setIsPrimary(Boolean isPrimary) { this.isPrimary = isPrimary; }

}
package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblStates. */
@Entity
@Table(name = "tblstates_eoc", schema = "fe_rv")
public class TblStates {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "state_id")
    private Long stateID;

    @ManyToOne
    @JoinColumn(name = "country_id")
    private TblCountries tblCountries;

    @Column(name = "state_name", nullable = false)
    private String stateName;

    @Column(name = "state_code")
    private String stateCode;

    public TblStates() {}

    public Long getStateID() { return stateID; }
    public void setStateID(Long stateID) { this.stateID = stateID; }

    public TblCountries getTblCountries() { return tblCountries; }
    public void setTblCountries(TblCountries tblCountries) { this.tblCountries = tblCountries; }

    public String getStateName() { return stateName; }
    public void setStateName(String stateName) { this.stateName = stateName; }

    public String getStateCode() { return stateCode; }
    public void setStateCode(String stateCode) { this.stateCode = stateCode; }

}
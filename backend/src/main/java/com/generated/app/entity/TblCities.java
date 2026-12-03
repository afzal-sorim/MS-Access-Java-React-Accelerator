package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblCities. */
@Entity
@Table(name = "tblcities_eoc", schema = "fe_rv")
public class TblCities {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "city_id")
    private Long cityID;

    @ManyToOne
    @JoinColumn(name = "state_id")
    private TblStates tblStates;

    @Column(name = "city_name", nullable = false)
    private String cityName;

    public TblCities() {}

    public Long getCityID() { return cityID; }
    public void setCityID(Long cityID) { this.cityID = cityID; }

    public TblStates getTblStates() { return tblStates; }
    public void setTblStates(TblStates tblStates) { this.tblStates = tblStates; }

    public String getCityName() { return cityName; }
    public void setCityName(String cityName) { this.cityName = cityName; }

}
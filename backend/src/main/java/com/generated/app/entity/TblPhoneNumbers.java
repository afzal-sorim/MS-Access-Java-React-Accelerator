package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblPhoneNumbers. */
@Entity
@Table(name = "tblphonenumbers_eoc", schema = "fe_rv")
public class TblPhoneNumbers {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "phone_id")
    private Long phoneID;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople tblPeople;

    @ManyToOne
    @JoinColumn(name = "phone_type_id")
    private TblPhoneTypes tblPhoneTypes;

    @Column(name = "phone_number")
    private String phoneNumber;

    @Column
    private String extension;

    @Column(name = "is_primary")
    private Boolean isPrimary;

    public TblPhoneNumbers() {}

    public Long getPhoneID() { return phoneID; }
    public void setPhoneID(Long phoneID) { this.phoneID = phoneID; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public TblPhoneTypes getTblPhoneTypes() { return tblPhoneTypes; }
    public void setTblPhoneTypes(TblPhoneTypes tblPhoneTypes) { this.tblPhoneTypes = tblPhoneTypes; }

    public String getPhoneNumber() { return phoneNumber; }
    public void setPhoneNumber(String phoneNumber) { this.phoneNumber = phoneNumber; }

    public String getExtension() { return extension; }
    public void setExtension(String extension) { this.extension = extension; }

    public Boolean getIsPrimary() { return isPrimary; }
    public void setIsPrimary(Boolean isPrimary) { this.isPrimary = isPrimary; }

}
package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblEmails. */
@Entity
@Table(name = "tblemails_eoc", schema = "fe_rv")
public class TblEmails {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "email_id")
    private Long emailID;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople tblPeople;

    @ManyToOne
    @JoinColumn(name = "email_type_id")
    private TblEmailTypes tblEmailTypes;

    @Column(name = "email_address")
    private String emailAddress;

    @Column(name = "is_primary")
    private Boolean isPrimary;

    public TblEmails() {}

    public Long getEmailID() { return emailID; }
    public void setEmailID(Long emailID) { this.emailID = emailID; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public TblEmailTypes getTblEmailTypes() { return tblEmailTypes; }
    public void setTblEmailTypes(TblEmailTypes tblEmailTypes) { this.tblEmailTypes = tblEmailTypes; }

    public String getEmailAddress() { return emailAddress; }
    public void setEmailAddress(String emailAddress) { this.emailAddress = emailAddress; }

    public Boolean getIsPrimary() { return isPrimary; }
    public void setIsPrimary(Boolean isPrimary) { this.isPrimary = isPrimary; }

}
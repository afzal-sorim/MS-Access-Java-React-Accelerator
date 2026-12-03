package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblPersonLanguages. */
@Entity
@Table(name = "tblpersonlanguages_eoc", schema = "fe_rv")
public class TblPersonLanguages {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "person_language_id")
    private Long personLanguageID;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople tblPeople;

    @ManyToOne
    @JoinColumn(name = "language_id")
    private TblLanguages tblLanguages;

    @Column
    private String fluency;

    public TblPersonLanguages() {}

    public Long getPersonLanguageID() { return personLanguageID; }
    public void setPersonLanguageID(Long personLanguageID) { this.personLanguageID = personLanguageID; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public TblLanguages getTblLanguages() { return tblLanguages; }
    public void setTblLanguages(TblLanguages tblLanguages) { this.tblLanguages = tblLanguages; }

    public String getFluency() { return fluency; }
    public void setFluency(String fluency) { this.fluency = fluency; }

}
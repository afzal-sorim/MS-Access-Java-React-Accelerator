package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblLanguages. */
@Entity
@Table(name = "tbllanguages_eoc", schema = "fe_rv")
public class TblLanguages {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "language_id")
    private Long languageID;

    @Column(name = "language_name", nullable = false)
    private String languageName;

    @Column(name = "native_name")
    private String nativeName;

    public TblLanguages() {}

    public Long getLanguageID() { return languageID; }
    public void setLanguageID(Long languageID) { this.languageID = languageID; }

    public String getLanguageName() { return languageName; }
    public void setLanguageName(String languageName) { this.languageName = languageName; }

    public String getNativeName() { return nativeName; }
    public void setNativeName(String nativeName) { this.nativeName = nativeName; }

}
package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblEmailTypes. */
@Entity
@Table(name = "tblemailtypes_eoc", schema = "fe_rv")
public class TblEmailTypes {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "email_type_id")
    private Long emailTypeID;

    @Column(name = "type_name", nullable = false)
    private String typeName;

    public TblEmailTypes() {}

    public Long getEmailTypeID() { return emailTypeID; }
    public void setEmailTypeID(Long emailTypeID) { this.emailTypeID = emailTypeID; }

    public String getTypeName() { return typeName; }
    public void setTypeName(String typeName) { this.typeName = typeName; }

}
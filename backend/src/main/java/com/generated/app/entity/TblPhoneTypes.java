package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblPhoneTypes. */
@Entity
@Table(name = "tblphonetypes_eoc", schema = "fe_rv")
public class TblPhoneTypes {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "phone_type_id")
    private Long phoneTypeID;

    @Column(name = "type_name", nullable = false)
    private String typeName;

    public TblPhoneTypes() {}

    public Long getPhoneTypeID() { return phoneTypeID; }
    public void setPhoneTypeID(Long phoneTypeID) { this.phoneTypeID = phoneTypeID; }

    public String getTypeName() { return typeName; }
    public void setTypeName(String typeName) { this.typeName = typeName; }

}
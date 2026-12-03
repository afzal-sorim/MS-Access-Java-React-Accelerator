package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblAddressTypes. */
@Entity
@Table(name = "tbladdresstypes_eoc", schema = "fe_rv")
public class TblAddressTypes {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "address_type_id")
    private Long addressTypeID;

    @Column(name = "type_name", nullable = false)
    private String typeName;

    public TblAddressTypes() {}

    public Long getAddressTypeID() { return addressTypeID; }
    public void setAddressTypeID(Long addressTypeID) { this.addressTypeID = addressTypeID; }

    public String getTypeName() { return typeName; }
    public void setTypeName(String typeName) { this.typeName = typeName; }

}
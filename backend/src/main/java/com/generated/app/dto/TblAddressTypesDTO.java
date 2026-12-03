package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblAddressTypes. Constraints come from the Access column metadata only. */
public class TblAddressTypesDTO {
    private Long addressTypeID;
    @NotNull(message = "TypeName is required")
    @Size(max = 50, message = "TypeName must be at most 50 characters")
    private String typeName;

    public Long getAddressTypeID() { return addressTypeID; }
    public void setAddressTypeID(Long addressTypeID) { this.addressTypeID = addressTypeID; }

    public String getTypeName() { return typeName; }
    public void setTypeName(String typeName) { this.typeName = typeName; }

}
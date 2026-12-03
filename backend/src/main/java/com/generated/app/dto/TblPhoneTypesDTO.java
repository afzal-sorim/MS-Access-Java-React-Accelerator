package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblPhoneTypes. Constraints come from the Access column metadata only. */
public class TblPhoneTypesDTO {
    private Long phoneTypeID;
    @NotNull(message = "TypeName is required")
    @Size(max = 50, message = "TypeName must be at most 50 characters")
    private String typeName;

    public Long getPhoneTypeID() { return phoneTypeID; }
    public void setPhoneTypeID(Long phoneTypeID) { this.phoneTypeID = phoneTypeID; }

    public String getTypeName() { return typeName; }
    public void setTypeName(String typeName) { this.typeName = typeName; }

}
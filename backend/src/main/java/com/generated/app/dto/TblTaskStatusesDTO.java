package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblTaskStatuses. Constraints come from the Access column metadata only. */
public class TblTaskStatusesDTO {
    private Long statusID;
    @NotNull(message = "StatusName is required")
    @Size(max = 30, message = "StatusName must be at most 30 characters")
    private String statusName;

    public Long getStatusID() { return statusID; }
    public void setStatusID(Long statusID) { this.statusID = statusID; }

    public String getStatusName() { return statusName; }
    public void setStatusName(String statusName) { this.statusName = statusName; }

}
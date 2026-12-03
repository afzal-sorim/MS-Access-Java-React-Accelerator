package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblTaskPriorities. Constraints come from the Access column metadata only. */
public class TblTaskPrioritiesDTO {
    private Long priorityID;
    @NotNull(message = "PriorityName is required")
    @Size(max = 30, message = "PriorityName must be at most 30 characters")
    private String priorityName;
    @Size(max = 10, message = "Color must be at most 10 characters")
    private String color;

    public Long getPriorityID() { return priorityID; }
    public void setPriorityID(Long priorityID) { this.priorityID = priorityID; }

    public String getPriorityName() { return priorityName; }
    public void setPriorityName(String priorityName) { this.priorityName = priorityName; }

    public String getColor() { return color; }
    public void setColor(String color) { this.color = color; }

}
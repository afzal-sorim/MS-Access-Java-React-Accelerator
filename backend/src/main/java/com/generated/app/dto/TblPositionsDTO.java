package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblPositions. Constraints come from the Access column metadata only. */
public class TblPositionsDTO {
    private Long positionID;
    private Long departmentID;
    @NotNull(message = "PositionTitle is required")
    @Size(max = 100, message = "PositionTitle must be at most 100 characters")
    private String positionTitle;
    private BigDecimal minSalary;
    private BigDecimal maxSalary;
    private Boolean isActive;

    public Long getPositionID() { return positionID; }
    public void setPositionID(Long positionID) { this.positionID = positionID; }

    public Long getDepartmentID() { return departmentID; }
    public void setDepartmentID(Long departmentID) { this.departmentID = departmentID; }

    public String getPositionTitle() { return positionTitle; }
    public void setPositionTitle(String positionTitle) { this.positionTitle = positionTitle; }

    public BigDecimal getMinSalary() { return minSalary; }
    public void setMinSalary(BigDecimal minSalary) { this.minSalary = minSalary; }

    public BigDecimal getMaxSalary() { return maxSalary; }
    public void setMaxSalary(BigDecimal maxSalary) { this.maxSalary = maxSalary; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

}
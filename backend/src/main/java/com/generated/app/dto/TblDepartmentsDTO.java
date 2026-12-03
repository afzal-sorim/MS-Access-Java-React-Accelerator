package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblDepartments. Constraints come from the Access column metadata only. */
public class TblDepartmentsDTO {
    private Long departmentID;
    @NotNull(message = "OrganizationID is required")
    private Long organizationID;
    @NotNull(message = "DepartmentName is required")
    @Size(max = 100, message = "DepartmentName must be at most 100 characters")
    private String departmentName;
    private Long departmentHead;
    private BigDecimal budget;
    private Boolean isActive;

    public Long getDepartmentID() { return departmentID; }
    public void setDepartmentID(Long departmentID) { this.departmentID = departmentID; }

    public Long getOrganizationID() { return organizationID; }
    public void setOrganizationID(Long organizationID) { this.organizationID = organizationID; }

    public String getDepartmentName() { return departmentName; }
    public void setDepartmentName(String departmentName) { this.departmentName = departmentName; }

    public Long getDepartmentHead() { return departmentHead; }
    public void setDepartmentHead(Long departmentHead) { this.departmentHead = departmentHead; }

    public BigDecimal getBudget() { return budget; }
    public void setBudget(BigDecimal budget) { this.budget = budget; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

}
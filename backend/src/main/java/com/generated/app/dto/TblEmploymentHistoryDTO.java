package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblEmploymentHistory. Constraints come from the Access column metadata only. */
public class TblEmploymentHistoryDTO {
    private Long employmentHistoryID;
    @NotNull(message = "PersonID is required")
    private Long personID;
    private Long organizationID;
    private Long departmentID;
    private Long positionID;
    private LocalDateTime startDate;
    private LocalDateTime endDate;
    @Size(max = 30, message = "EmploymentType must be at most 30 characters")
    private String employmentType;
    private BigDecimal salary;
    @Size(max = 255, message = "TerminationReason must be at most 255 characters")
    private String terminationReason;

    public Long getEmploymentHistoryID() { return employmentHistoryID; }
    public void setEmploymentHistoryID(Long employmentHistoryID) { this.employmentHistoryID = employmentHistoryID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public Long getOrganizationID() { return organizationID; }
    public void setOrganizationID(Long organizationID) { this.organizationID = organizationID; }

    public Long getDepartmentID() { return departmentID; }
    public void setDepartmentID(Long departmentID) { this.departmentID = departmentID; }

    public Long getPositionID() { return positionID; }
    public void setPositionID(Long positionID) { this.positionID = positionID; }

    public LocalDateTime getStartDate() { return startDate; }
    public void setStartDate(LocalDateTime startDate) { this.startDate = startDate; }

    public LocalDateTime getEndDate() { return endDate; }
    public void setEndDate(LocalDateTime endDate) { this.endDate = endDate; }

    public String getEmploymentType() { return employmentType; }
    public void setEmploymentType(String employmentType) { this.employmentType = employmentType; }

    public BigDecimal getSalary() { return salary; }
    public void setSalary(BigDecimal salary) { this.salary = salary; }

    public String getTerminationReason() { return terminationReason; }
    public void setTerminationReason(String terminationReason) { this.terminationReason = terminationReason; }

}
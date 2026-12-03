package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblEmploymentHistory. */
@Entity
@Table(name = "tblemploymenthistory_eoc", schema = "fe_rv")
public class TblEmploymentHistory {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "employment_history_id")
    private Long employmentHistoryID;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople tblPeople;

    @ManyToOne
    @JoinColumn(name = "organization_id")
    private TblOrganizations tblOrganizations;

    @ManyToOne
    @JoinColumn(name = "department_id")
    private TblDepartments tblDepartments;

    @ManyToOne
    @JoinColumn(name = "position_id")
    private TblPositions tblPositions;

    @Column(name = "start_date")
    private LocalDateTime startDate;

    @Column(name = "end_date")
    private LocalDateTime endDate;

    @Column(name = "employment_type")
    private String employmentType;

    @Column
    private BigDecimal salary;

    @Column(name = "termination_reason")
    private String terminationReason;

    public TblEmploymentHistory() {}

    public Long getEmploymentHistoryID() { return employmentHistoryID; }
    public void setEmploymentHistoryID(Long employmentHistoryID) { this.employmentHistoryID = employmentHistoryID; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public TblOrganizations getTblOrganizations() { return tblOrganizations; }
    public void setTblOrganizations(TblOrganizations tblOrganizations) { this.tblOrganizations = tblOrganizations; }

    public TblDepartments getTblDepartments() { return tblDepartments; }
    public void setTblDepartments(TblDepartments tblDepartments) { this.tblDepartments = tblDepartments; }

    public TblPositions getTblPositions() { return tblPositions; }
    public void setTblPositions(TblPositions tblPositions) { this.tblPositions = tblPositions; }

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
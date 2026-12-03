package com.generated.app.entity;

import jakarta.persistence.*;
import com.fasterxml.jackson.annotation.JsonIgnore;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblDepartments. */
@Entity
@Table(name = "tbldepartments_eoc", schema = "fe_rv")
public class TblDepartments {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "department_id")
    private Long departmentID;

    @ManyToOne
    @JoinColumn(name = "organization_id")
    @JsonIgnore
    private TblOrganizations tblOrganizations;

    @Column(name = "department_name", nullable = false)
    private String departmentName;

    @ManyToOne
    @JoinColumn(name = "department_head")
    @JsonIgnore
    private TblPeople tblPeople;

    @Column
    private BigDecimal budget;

    @Column(name = "is_active")
    private Boolean isActive;

    public TblDepartments() {}

    public Long getDepartmentID() { return departmentID; }
    public void setDepartmentID(Long departmentID) { this.departmentID = departmentID; }

    public TblOrganizations getTblOrganizations() { return tblOrganizations; }
    public void setTblOrganizations(TblOrganizations tblOrganizations) { this.tblOrganizations = tblOrganizations; }

    public String getDepartmentName() { return departmentName; }
    public void setDepartmentName(String departmentName) { this.departmentName = departmentName; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public BigDecimal getBudget() { return budget; }
    public void setBudget(BigDecimal budget) { this.budget = budget; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

}
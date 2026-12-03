package com.generated.app.entity;

import jakarta.persistence.*;
import com.fasterxml.jackson.annotation.JsonIgnore;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblPositions. */
@Entity
@Table(name = "tblpositions_eoc", schema = "fe_rv")
public class TblPositions {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "position_id")
    private Long positionID;

    @ManyToOne
    @JoinColumn(name = "department_id")
    @JsonIgnore
    private TblDepartments tblDepartments;

    @Column(name = "position_title", nullable = false)
    private String positionTitle;

    @Column(name = "min_salary")
    private BigDecimal minSalary;

    @Column(name = "max_salary")
    private BigDecimal maxSalary;

    @Column(name = "is_active")
    private Boolean isActive;

    public TblPositions() {}

    public Long getPositionID() { return positionID; }
    public void setPositionID(Long positionID) { this.positionID = positionID; }

    public TblDepartments getTblDepartments() { return tblDepartments; }
    public void setTblDepartments(TblDepartments tblDepartments) { this.tblDepartments = tblDepartments; }

    public String getPositionTitle() { return positionTitle; }
    public void setPositionTitle(String positionTitle) { this.positionTitle = positionTitle; }

    public BigDecimal getMinSalary() { return minSalary; }
    public void setMinSalary(BigDecimal minSalary) { this.minSalary = minSalary; }

    public BigDecimal getMaxSalary() { return maxSalary; }
    public void setMaxSalary(BigDecimal maxSalary) { this.maxSalary = maxSalary; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

}
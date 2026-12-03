package com.generated.app.entity;

import jakarta.persistence.*;
import com.fasterxml.jackson.annotation.JsonIgnore;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblOrganizations. */
@Entity
@Table(name = "tblorganizations_eoc", schema = "fe_rv")
public class TblOrganizations {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "organization_id")
    private Long organizationID;

    @Column(name = "organization_name", nullable = false)
    private String organizationName;

    @Column
    private String industry;

    @Column
    private String website;

    @ManyToOne
    @JoinColumn(name = "parent_organization_id")
    @JsonIgnore
    private TblOrganizations tblOrganizations;

    @Column(name = "is_active")
    private Boolean isActive;

    @Column(name = "created_date")
    private LocalDateTime createdDate;

    public TblOrganizations() {}

    public Long getOrganizationID() { return organizationID; }
    public void setOrganizationID(Long organizationID) { this.organizationID = organizationID; }

    public String getOrganizationName() { return organizationName; }
    public void setOrganizationName(String organizationName) { this.organizationName = organizationName; }

    public String getIndustry() { return industry; }
    public void setIndustry(String industry) { this.industry = industry; }

    public String getWebsite() { return website; }
    public void setWebsite(String website) { this.website = website; }

    public TblOrganizations getTblOrganizations() { return tblOrganizations; }
    public void setTblOrganizations(TblOrganizations tblOrganizations) { this.tblOrganizations = tblOrganizations; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

    public LocalDateTime getCreatedDate() { return createdDate; }
    public void setCreatedDate(LocalDateTime createdDate) { this.createdDate = createdDate; }

}
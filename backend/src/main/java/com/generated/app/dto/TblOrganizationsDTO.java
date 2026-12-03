package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblOrganizations. Constraints come from the Access column metadata only. */
public class TblOrganizationsDTO {
    private Long organizationID;
    @NotNull(message = "OrganizationName is required")
    @Size(max = 100, message = "OrganizationName must be at most 100 characters")
    private String organizationName;
    @Size(max = 100, message = "Industry must be at most 100 characters")
    private String industry;
    @Size(max = 255, message = "Website must be at most 255 characters")
    private String website;
    private Long parentOrganizationID;
    private Boolean isActive;
    private LocalDateTime createdDate;

    public Long getOrganizationID() { return organizationID; }
    public void setOrganizationID(Long organizationID) { this.organizationID = organizationID; }

    public String getOrganizationName() { return organizationName; }
    public void setOrganizationName(String organizationName) { this.organizationName = organizationName; }

    public String getIndustry() { return industry; }
    public void setIndustry(String industry) { this.industry = industry; }

    public String getWebsite() { return website; }
    public void setWebsite(String website) { this.website = website; }

    public Long getParentOrganizationID() { return parentOrganizationID; }
    public void setParentOrganizationID(Long parentOrganizationID) { this.parentOrganizationID = parentOrganizationID; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

    public LocalDateTime getCreatedDate() { return createdDate; }
    public void setCreatedDate(LocalDateTime createdDate) { this.createdDate = createdDate; }

}
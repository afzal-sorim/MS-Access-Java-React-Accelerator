package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblPeople. Constraints come from the Access column metadata only. */
public class TblPeopleDTO {
    private Long personID;
    @NotNull(message = "FirstName is required")
    @Size(max = 50, message = "FirstName must be at most 50 characters")
    private String firstName;
    @NotNull(message = "LastName is required")
    @Size(max = 50, message = "LastName must be at most 50 characters")
    private String lastName;
    @Size(max = 50, message = "MiddleName must be at most 50 characters")
    private String middleName;
    @Size(max = 50, message = "PreferredName must be at most 50 characters")
    private String preferredName;
    private LocalDateTime dateOfBirth;
    @Size(max = 20, message = "Gender must be at most 20 characters")
    private String gender;
    @Size(max = 30, message = "NationalID must be at most 30 characters")
    private String nationalID;
    @Size(max = 20, message = "MaritalStatus must be at most 20 characters")
    private String maritalStatus;
    @Size(max = 255, message = "PhotoPath must be at most 255 characters")
    private String photoPath;
    @Size(max = 100, message = "JobTitle must be at most 100 characters")
    private String jobTitle;
    private LocalDateTime hireDate;
    private Boolean isActive;
    private Long organizationID;
    private Long departmentID;
    private Long positionID;
    private Long managerID;
    private String notes;
    private LocalDateTime createdDate;
    private LocalDateTime modifiedDate;

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public String getFirstName() { return firstName; }
    public void setFirstName(String firstName) { this.firstName = firstName; }

    public String getLastName() { return lastName; }
    public void setLastName(String lastName) { this.lastName = lastName; }

    public String getMiddleName() { return middleName; }
    public void setMiddleName(String middleName) { this.middleName = middleName; }

    public String getPreferredName() { return preferredName; }
    public void setPreferredName(String preferredName) { this.preferredName = preferredName; }

    public LocalDateTime getDateOfBirth() { return dateOfBirth; }
    public void setDateOfBirth(LocalDateTime dateOfBirth) { this.dateOfBirth = dateOfBirth; }

    public String getGender() { return gender; }
    public void setGender(String gender) { this.gender = gender; }

    public String getNationalID() { return nationalID; }
    public void setNationalID(String nationalID) { this.nationalID = nationalID; }

    public String getMaritalStatus() { return maritalStatus; }
    public void setMaritalStatus(String maritalStatus) { this.maritalStatus = maritalStatus; }

    public String getPhotoPath() { return photoPath; }
    public void setPhotoPath(String photoPath) { this.photoPath = photoPath; }

    public String getJobTitle() { return jobTitle; }
    public void setJobTitle(String jobTitle) { this.jobTitle = jobTitle; }

    public LocalDateTime getHireDate() { return hireDate; }
    public void setHireDate(LocalDateTime hireDate) { this.hireDate = hireDate; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

    public Long getOrganizationID() { return organizationID; }
    public void setOrganizationID(Long organizationID) { this.organizationID = organizationID; }

    public Long getDepartmentID() { return departmentID; }
    public void setDepartmentID(Long departmentID) { this.departmentID = departmentID; }

    public Long getPositionID() { return positionID; }
    public void setPositionID(Long positionID) { this.positionID = positionID; }

    public Long getManagerID() { return managerID; }
    public void setManagerID(Long managerID) { this.managerID = managerID; }

    public String getNotes() { return notes; }
    public void setNotes(String notes) { this.notes = notes; }

    public LocalDateTime getCreatedDate() { return createdDate; }
    public void setCreatedDate(LocalDateTime createdDate) { this.createdDate = createdDate; }

    public LocalDateTime getModifiedDate() { return modifiedDate; }
    public void setModifiedDate(LocalDateTime modifiedDate) { this.modifiedDate = modifiedDate; }

}
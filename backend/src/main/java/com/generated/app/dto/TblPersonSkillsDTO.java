package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblPersonSkills. Constraints come from the Access column metadata only. */
public class TblPersonSkillsDTO {
    private Long personSkillID;
    @NotNull(message = "PersonID is required")
    private Long personID;
    @NotNull(message = "SkillID is required")
    private Long skillID;
    @Size(max = 20, message = "ProficiencyLevel must be at most 20 characters")
    private String proficiencyLevel;
    private Float yearsExperience;
    private Boolean certified;

    public Long getPersonSkillID() { return personSkillID; }
    public void setPersonSkillID(Long personSkillID) { this.personSkillID = personSkillID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public Long getSkillID() { return skillID; }
    public void setSkillID(Long skillID) { this.skillID = skillID; }

    public String getProficiencyLevel() { return proficiencyLevel; }
    public void setProficiencyLevel(String proficiencyLevel) { this.proficiencyLevel = proficiencyLevel; }

    public Float getYearsExperience() { return yearsExperience; }
    public void setYearsExperience(Float yearsExperience) { this.yearsExperience = yearsExperience; }

    public Boolean getCertified() { return certified; }
    public void setCertified(Boolean certified) { this.certified = certified; }

}
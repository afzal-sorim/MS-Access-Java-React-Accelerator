package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblSkills. Constraints come from the Access column metadata only. */
public class TblSkillsDTO {
    private Long skillID;
    @NotNull(message = "SkillName is required")
    @Size(max = 100, message = "SkillName must be at most 100 characters")
    private String skillName;
    @Size(max = 50, message = "SkillCategory must be at most 50 characters")
    private String skillCategory;
    private String description;

    public Long getSkillID() { return skillID; }
    public void setSkillID(Long skillID) { this.skillID = skillID; }

    public String getSkillName() { return skillName; }
    public void setSkillName(String skillName) { this.skillName = skillName; }

    public String getSkillCategory() { return skillCategory; }
    public void setSkillCategory(String skillCategory) { this.skillCategory = skillCategory; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }

}
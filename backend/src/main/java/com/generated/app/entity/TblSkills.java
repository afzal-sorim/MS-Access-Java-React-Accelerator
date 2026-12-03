package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblSkills. */
@Entity
@Table(name = "tblskills_eoc", schema = "fe_rv")
public class TblSkills {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "skill_id")
    private Long skillID;

    @Column(name = "skill_name", nullable = false)
    private String skillName;

    @Column(name = "skill_category")
    private String skillCategory;

    @Column
    private String description;

    public TblSkills() {}

    public Long getSkillID() { return skillID; }
    public void setSkillID(Long skillID) { this.skillID = skillID; }

    public String getSkillName() { return skillName; }
    public void setSkillName(String skillName) { this.skillName = skillName; }

    public String getSkillCategory() { return skillCategory; }
    public void setSkillCategory(String skillCategory) { this.skillCategory = skillCategory; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }

}
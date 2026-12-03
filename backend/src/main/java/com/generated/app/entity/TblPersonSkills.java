package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblPersonSkills. */
@Entity
@Table(name = "tblpersonskills_eoc", schema = "fe_rv")
public class TblPersonSkills {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "person_skill_id")
    private Long personSkillID;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople tblPeople;

    @ManyToOne
    @JoinColumn(name = "skill_id")
    private TblSkills tblSkills;

    @Column(name = "proficiency_level")
    private String proficiencyLevel;

    @Column(name = "years_experience")
    private Float yearsExperience;

    @Column
    private Boolean certified;

    public TblPersonSkills() {}

    public Long getPersonSkillID() { return personSkillID; }
    public void setPersonSkillID(Long personSkillID) { this.personSkillID = personSkillID; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public TblSkills getTblSkills() { return tblSkills; }
    public void setTblSkills(TblSkills tblSkills) { this.tblSkills = tblSkills; }

    public String getProficiencyLevel() { return proficiencyLevel; }
    public void setProficiencyLevel(String proficiencyLevel) { this.proficiencyLevel = proficiencyLevel; }

    public Float getYearsExperience() { return yearsExperience; }
    public void setYearsExperience(Float yearsExperience) { this.yearsExperience = yearsExperience; }

    public Boolean getCertified() { return certified; }
    public void setCertified(Boolean certified) { this.certified = certified; }

}
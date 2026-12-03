package com.generated.app.repository;

import com.generated.app.entity.TblSkills;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblSkills entities.
 */
@Repository
public interface TblSkillsRepository extends JpaRepository<TblSkills, Long> {
    // Custom query methods can be added here
}

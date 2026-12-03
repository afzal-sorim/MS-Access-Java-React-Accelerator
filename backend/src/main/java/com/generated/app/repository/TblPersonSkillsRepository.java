package com.generated.app.repository;

import com.generated.app.entity.TblPersonSkills;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblPersonSkills entities.
 */
@Repository
public interface TblPersonSkillsRepository extends JpaRepository<TblPersonSkills, Long> {
    // Custom query methods can be added here
}

package com.generated.app.repository;

import com.generated.app.entity.TblPersonLanguages;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblPersonLanguages entities.
 */
@Repository
public interface TblPersonLanguagesRepository extends JpaRepository<TblPersonLanguages, Long> {
    // Custom query methods can be added here
}

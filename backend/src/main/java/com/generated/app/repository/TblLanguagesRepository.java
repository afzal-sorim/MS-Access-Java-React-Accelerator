package com.generated.app.repository;

import com.generated.app.entity.TblLanguages;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblLanguages entities.
 */
@Repository
public interface TblLanguagesRepository extends JpaRepository<TblLanguages, Long> {
    // Custom query methods can be added here
}

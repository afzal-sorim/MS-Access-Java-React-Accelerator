package com.generated.app.repository;

import com.generated.app.entity.TblEmailTypes;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblEmailTypes entities.
 */
@Repository
public interface TblEmailTypesRepository extends JpaRepository<TblEmailTypes, Long> {
    // Custom query methods can be added here
}

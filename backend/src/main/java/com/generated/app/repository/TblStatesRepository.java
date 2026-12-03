package com.generated.app.repository;

import com.generated.app.entity.TblStates;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblStates entities.
 */
@Repository
public interface TblStatesRepository extends JpaRepository<TblStates, Long> {
    // Custom query methods can be added here
}

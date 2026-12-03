package com.generated.app.repository;

import com.generated.app.entity.TblTaskPriorities;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblTaskPriorities entities.
 */
@Repository
public interface TblTaskPrioritiesRepository extends JpaRepository<TblTaskPriorities, Long> {
    // Custom query methods can be added here
}

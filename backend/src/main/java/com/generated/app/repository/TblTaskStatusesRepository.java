package com.generated.app.repository;

import com.generated.app.entity.TblTaskStatuses;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblTaskStatuses entities.
 */
@Repository
public interface TblTaskStatusesRepository extends JpaRepository<TblTaskStatuses, Long> {
    // Custom query methods can be added here
}

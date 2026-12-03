package com.generated.app.repository;

import com.generated.app.entity.TblEmploymentHistory;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblEmploymentHistory entities.
 */
@Repository
public interface TblEmploymentHistoryRepository extends JpaRepository<TblEmploymentHistory, Long> {
    // Custom query methods can be added here
}

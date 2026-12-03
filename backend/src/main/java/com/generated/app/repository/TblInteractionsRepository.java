package com.generated.app.repository;

import com.generated.app.entity.TblInteractions;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblInteractions entities.
 */
@Repository
public interface TblInteractionsRepository extends JpaRepository<TblInteractions, Long> {
    // Custom query methods can be added here
}

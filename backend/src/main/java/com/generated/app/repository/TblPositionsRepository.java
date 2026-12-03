package com.generated.app.repository;

import com.generated.app.entity.TblPositions;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblPositions entities.
 */
@Repository
public interface TblPositionsRepository extends JpaRepository<TblPositions, Long> {
    // Custom query methods can be added here
}

package com.generated.app.repository;

import com.generated.app.entity.TblPersonRelationships;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblPersonRelationships entities.
 */
@Repository
public interface TblPersonRelationshipsRepository extends JpaRepository<TblPersonRelationships, Long> {
    // Custom query methods can be added here
}

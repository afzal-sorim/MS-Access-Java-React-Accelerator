package com.generated.app.repository;

import com.generated.app.entity.TblDocuments;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblDocuments entities.
 */
@Repository
public interface TblDocumentsRepository extends JpaRepository<TblDocuments, Long> {
    // Custom query methods can be added here
}

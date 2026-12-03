package com.generated.app.repository;

import com.generated.app.entity.TblNotes;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblNotes entities.
 */
@Repository
public interface TblNotesRepository extends JpaRepository<TblNotes, Long> {
    // Custom query methods can be added here
}

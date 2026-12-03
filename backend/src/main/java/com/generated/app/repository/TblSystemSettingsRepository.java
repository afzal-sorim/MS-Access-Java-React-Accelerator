package com.generated.app.repository;

import com.generated.app.entity.TblSystemSettings;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblSystemSettings entities.
 */
@Repository
public interface TblSystemSettingsRepository extends JpaRepository<TblSystemSettings, Long> {
    // Custom query methods can be added here
}

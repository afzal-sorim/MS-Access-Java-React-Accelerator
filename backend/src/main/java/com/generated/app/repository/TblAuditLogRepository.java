package com.generated.app.repository;

import com.generated.app.entity.TblAuditLog;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblAuditLog entities.
 */
@Repository
public interface TblAuditLogRepository extends JpaRepository<TblAuditLog, Long> {
    // Custom query methods can be added here
}

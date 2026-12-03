package com.generated.app.repository;

import com.generated.app.entity.TblEmails;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblEmails entities.
 */
@Repository
public interface TblEmailsRepository extends JpaRepository<TblEmails, Long> {
    // Custom query methods can be added here
}

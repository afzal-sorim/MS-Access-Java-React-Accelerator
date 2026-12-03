package com.generated.app.repository;

import com.generated.app.entity.TblEmergencyContacts;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblEmergencyContacts entities.
 */
@Repository
public interface TblEmergencyContactsRepository extends JpaRepository<TblEmergencyContacts, Long> {
    // Custom query methods can be added here
}

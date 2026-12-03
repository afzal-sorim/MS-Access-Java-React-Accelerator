package com.generated.app.repository;

import com.generated.app.entity.TblOrganizations;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblOrganizations entities.
 */
@Repository
public interface TblOrganizationsRepository extends JpaRepository<TblOrganizations, Long> {
    // Custom query methods can be added here
}

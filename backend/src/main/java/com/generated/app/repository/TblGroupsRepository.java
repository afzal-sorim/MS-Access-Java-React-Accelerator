package com.generated.app.repository;

import com.generated.app.entity.TblGroups;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblGroups entities.
 */
@Repository
public interface TblGroupsRepository extends JpaRepository<TblGroups, Long> {
    // Custom query methods can be added here
}

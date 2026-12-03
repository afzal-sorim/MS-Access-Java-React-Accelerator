package com.generated.app.repository;

import com.generated.app.entity.TblGroupMembers;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblGroupMembers entities.
 */
@Repository
public interface TblGroupMembersRepository extends JpaRepository<TblGroupMembers, Long> {
    // Custom query methods can be added here
}

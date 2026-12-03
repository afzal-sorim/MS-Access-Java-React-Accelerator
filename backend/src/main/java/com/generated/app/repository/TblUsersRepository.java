package com.generated.app.repository;

import com.generated.app.entity.TblUsers;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblUsers entities.
 */
@Repository
public interface TblUsersRepository extends JpaRepository<TblUsers, Long> {
    // Custom query methods can be added here
}

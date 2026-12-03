package com.generated.app.repository;

import com.generated.app.entity.TblPhoneTypes;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblPhoneTypes entities.
 */
@Repository
public interface TblPhoneTypesRepository extends JpaRepository<TblPhoneTypes, Long> {
    // Custom query methods can be added here
}

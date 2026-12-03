package com.generated.app.repository;

import com.generated.app.entity.TblPhoneNumbers;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblPhoneNumbers entities.
 */
@Repository
public interface TblPhoneNumbersRepository extends JpaRepository<TblPhoneNumbers, Long> {
    // Custom query methods can be added here
}

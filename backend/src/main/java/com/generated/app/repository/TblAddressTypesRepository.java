package com.generated.app.repository;

import com.generated.app.entity.TblAddressTypes;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblAddressTypes entities.
 */
@Repository
public interface TblAddressTypesRepository extends JpaRepository<TblAddressTypes, Long> {
    // Custom query methods can be added here
}

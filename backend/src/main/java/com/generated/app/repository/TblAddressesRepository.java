package com.generated.app.repository;

import com.generated.app.entity.TblAddresses;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblAddresses entities.
 */
@Repository
public interface TblAddressesRepository extends JpaRepository<TblAddresses, Long> {
    // Custom query methods can be added here
}

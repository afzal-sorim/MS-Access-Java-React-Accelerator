package com.generated.app.repository;

import com.generated.app.entity.TblCountries;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblCountries entities.
 */
@Repository
public interface TblCountriesRepository extends JpaRepository<TblCountries, Long> {
    // Custom query methods can be added here
}

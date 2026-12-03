package com.generated.app.repository;

import com.generated.app.entity.TblCities;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblCities entities.
 */
@Repository
public interface TblCitiesRepository extends JpaRepository<TblCities, Long> {
    // Custom query methods can be added here
}

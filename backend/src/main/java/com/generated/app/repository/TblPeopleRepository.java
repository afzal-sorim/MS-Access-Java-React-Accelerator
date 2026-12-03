package com.generated.app.repository;

import com.generated.app.entity.TblPeople;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblPeople entities.
 */
@Repository
public interface TblPeopleRepository extends JpaRepository<TblPeople, Long> {
    // Custom query methods can be added here
}

package com.generated.app.repository;

import com.generated.app.entity.TblDepartments;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblDepartments entities.
 */
@Repository
public interface TblDepartmentsRepository extends JpaRepository<TblDepartments, Long> {
    // Custom query methods can be added here
}

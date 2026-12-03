package com.generated.app.repository;

import com.generated.app.entity.TblTasks;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblTasks entities.
 */
@Repository
public interface TblTasksRepository extends JpaRepository<TblTasks, Long> {
    // Custom query methods can be added here
}

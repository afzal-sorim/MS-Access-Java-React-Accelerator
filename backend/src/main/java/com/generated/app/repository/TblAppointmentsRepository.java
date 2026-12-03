package com.generated.app.repository;

import com.generated.app.entity.TblAppointments;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

/**
 * Repository for TblAppointments entities.
 */
@Repository
public interface TblAppointmentsRepository extends JpaRepository<TblAppointments, Long> {
    // Custom query methods can be added here
}

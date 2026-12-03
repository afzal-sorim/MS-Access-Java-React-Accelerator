package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblAppointments. */
@Entity
@Table(name = "tblappointments_eoc", schema = "fe_rv")
public class TblAppointments {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "appointment_id")
    private Long appointmentID;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople tblPeople;

    @Column
    private String title;

    @Column
    private String location;

    @Column(name = "start_date_time")
    private LocalDateTime startDateTime;

    @Column(name = "end_date_time")
    private LocalDateTime endDateTime;

    @Column
    private String notes;

    public TblAppointments() {}

    public Long getAppointmentID() { return appointmentID; }
    public void setAppointmentID(Long appointmentID) { this.appointmentID = appointmentID; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public String getTitle() { return title; }
    public void setTitle(String title) { this.title = title; }

    public String getLocation() { return location; }
    public void setLocation(String location) { this.location = location; }

    public LocalDateTime getStartDateTime() { return startDateTime; }
    public void setStartDateTime(LocalDateTime startDateTime) { this.startDateTime = startDateTime; }

    public LocalDateTime getEndDateTime() { return endDateTime; }
    public void setEndDateTime(LocalDateTime endDateTime) { this.endDateTime = endDateTime; }

    public String getNotes() { return notes; }
    public void setNotes(String notes) { this.notes = notes; }

}
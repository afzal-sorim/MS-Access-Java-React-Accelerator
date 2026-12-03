package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblAppointments. Constraints come from the Access column metadata only. */
public class TblAppointmentsDTO {
    private Long appointmentID;
    private Long personID;
    @Size(max = 150, message = "Title must be at most 150 characters")
    private String title;
    @Size(max = 150, message = "Location must be at most 150 characters")
    private String location;
    private LocalDateTime startDateTime;
    private LocalDateTime endDateTime;
    private String notes;

    public Long getAppointmentID() { return appointmentID; }
    public void setAppointmentID(Long appointmentID) { this.appointmentID = appointmentID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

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
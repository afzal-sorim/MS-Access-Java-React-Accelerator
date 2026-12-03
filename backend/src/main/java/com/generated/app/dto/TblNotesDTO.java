package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblNotes. Constraints come from the Access column metadata only. */
public class TblNotesDTO {
    private Long noteID;
    private Long personID;
    @Size(max = 150, message = "Subject must be at most 150 characters")
    private String subject;
    private String noteText;
    private Long author;
    private LocalDateTime createdDate;

    public Long getNoteID() { return noteID; }
    public void setNoteID(Long noteID) { this.noteID = noteID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public String getSubject() { return subject; }
    public void setSubject(String subject) { this.subject = subject; }

    public String getNoteText() { return noteText; }
    public void setNoteText(String noteText) { this.noteText = noteText; }

    public Long getAuthor() { return author; }
    public void setAuthor(Long author) { this.author = author; }

    public LocalDateTime getCreatedDate() { return createdDate; }
    public void setCreatedDate(LocalDateTime createdDate) { this.createdDate = createdDate; }

}
package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblNotes. */
@Entity
@Table(name = "tblnotes_eoc", schema = "fe_rv")
public class TblNotes {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "note_id")
    private Long noteID;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople tblPeople;

    @Column
    private String subject;

    @Column(name = "note_text")
    private String noteText;

    @ManyToOne
    @JoinColumn(name = "author")
    private TblUsers tblUsers;

    @Column(name = "created_date")
    private LocalDateTime createdDate;

    public TblNotes() {}

    public Long getNoteID() { return noteID; }
    public void setNoteID(Long noteID) { this.noteID = noteID; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public String getSubject() { return subject; }
    public void setSubject(String subject) { this.subject = subject; }

    public String getNoteText() { return noteText; }
    public void setNoteText(String noteText) { this.noteText = noteText; }

    public TblUsers getTblUsers() { return tblUsers; }
    public void setTblUsers(TblUsers tblUsers) { this.tblUsers = tblUsers; }

    public LocalDateTime getCreatedDate() { return createdDate; }
    public void setCreatedDate(LocalDateTime createdDate) { this.createdDate = createdDate; }

}
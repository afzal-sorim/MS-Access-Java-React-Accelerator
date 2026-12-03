package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblTasks. */
@Entity
@Table(name = "tbltasks_eoc", schema = "fe_rv")
public class TblTasks {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "task_id")
    private Long taskID;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople tblPeople;

    @Column
    private String title;

    @Column
    private String description;

    @Column(name = "due_date")
    private LocalDateTime dueDate;

    @ManyToOne
    @JoinColumn(name = "priority_id")
    private TblTaskPriorities tblTaskPriorities;

    @ManyToOne
    @JoinColumn(name = "status_id")
    private TblTaskStatuses tblTaskStatuses;

    @ManyToOne
    @JoinColumn(name = "assigned_to")
    private TblUsers tblUsers;

    @Column(name = "created_date")
    private LocalDateTime createdDate;

    @Column(name = "completed_date")
    private LocalDateTime completedDate;

    public TblTasks() {}

    public Long getTaskID() { return taskID; }
    public void setTaskID(Long taskID) { this.taskID = taskID; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public String getTitle() { return title; }
    public void setTitle(String title) { this.title = title; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }

    public LocalDateTime getDueDate() { return dueDate; }
    public void setDueDate(LocalDateTime dueDate) { this.dueDate = dueDate; }

    public TblTaskPriorities getTblTaskPriorities() { return tblTaskPriorities; }
    public void setTblTaskPriorities(TblTaskPriorities tblTaskPriorities) { this.tblTaskPriorities = tblTaskPriorities; }

    public TblTaskStatuses getTblTaskStatuses() { return tblTaskStatuses; }
    public void setTblTaskStatuses(TblTaskStatuses tblTaskStatuses) { this.tblTaskStatuses = tblTaskStatuses; }

    public TblUsers getTblUsers() { return tblUsers; }
    public void setTblUsers(TblUsers tblUsers) { this.tblUsers = tblUsers; }

    public LocalDateTime getCreatedDate() { return createdDate; }
    public void setCreatedDate(LocalDateTime createdDate) { this.createdDate = createdDate; }

    public LocalDateTime getCompletedDate() { return completedDate; }
    public void setCompletedDate(LocalDateTime completedDate) { this.completedDate = completedDate; }

}
package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblTasks. Constraints come from the Access column metadata only. */
public class TblTasksDTO {
    private Long taskID;
    private Long personID;
    @NotNull(message = "Title is required")
    @Size(max = 150, message = "Title must be at most 150 characters")
    private String title;
    private String description;
    private LocalDateTime dueDate;
    private Long priorityID;
    private Long statusID;
    private Long assignedTo;
    private LocalDateTime createdDate;
    private LocalDateTime completedDate;

    public Long getTaskID() { return taskID; }
    public void setTaskID(Long taskID) { this.taskID = taskID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public String getTitle() { return title; }
    public void setTitle(String title) { this.title = title; }

    public String getDescription() { return description; }
    public void setDescription(String description) { this.description = description; }

    public LocalDateTime getDueDate() { return dueDate; }
    public void setDueDate(LocalDateTime dueDate) { this.dueDate = dueDate; }

    public Long getPriorityID() { return priorityID; }
    public void setPriorityID(Long priorityID) { this.priorityID = priorityID; }

    public Long getStatusID() { return statusID; }
    public void setStatusID(Long statusID) { this.statusID = statusID; }

    public Long getAssignedTo() { return assignedTo; }
    public void setAssignedTo(Long assignedTo) { this.assignedTo = assignedTo; }

    public LocalDateTime getCreatedDate() { return createdDate; }
    public void setCreatedDate(LocalDateTime createdDate) { this.createdDate = createdDate; }

    public LocalDateTime getCompletedDate() { return completedDate; }
    public void setCompletedDate(LocalDateTime completedDate) { this.completedDate = completedDate; }

}
package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblTaskPriorities. */
@Entity
@Table(name = "tbltaskpriorities_eoc", schema = "fe_rv")
public class TblTaskPriorities {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "priority_id")
    private Long priorityID;

    @Column(name = "priority_name", nullable = false)
    private String priorityName;

    @Column
    private String color;

    public TblTaskPriorities() {}

    public Long getPriorityID() { return priorityID; }
    public void setPriorityID(Long priorityID) { this.priorityID = priorityID; }

    public String getPriorityName() { return priorityName; }
    public void setPriorityName(String priorityName) { this.priorityName = priorityName; }

    public String getColor() { return color; }
    public void setColor(String color) { this.color = color; }

}
package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblTaskStatuses. */
@Entity
@Table(name = "tbltaskstatuses_eoc", schema = "fe_rv")
public class TblTaskStatuses {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "status_id")
    private Long statusID;

    @Column(name = "status_name", nullable = false)
    private String statusName;

    public TblTaskStatuses() {}

    public Long getStatusID() { return statusID; }
    public void setStatusID(Long statusID) { this.statusID = statusID; }

    public String getStatusName() { return statusName; }
    public void setStatusName(String statusName) { this.statusName = statusName; }

}
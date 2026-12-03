package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblAuditLog. */
@Entity
@Table(name = "tblauditlog_eoc", schema = "fe_rv")
public class TblAuditLog {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "audit_id")
    private Long auditID;

    @Column(name = "table_name")
    private String tableName;

    @Column(name = "record_id")
    private Long recordID;

    @Column
    private String action;

    @ManyToOne
    @JoinColumn(name = "changed_by")
    private TblUsers tblUsers;

    @Column(name = "change_date")
    private LocalDateTime changeDate;

    @Column(name = "old_value")
    private String oldValue;

    @Column(name = "new_value")
    private String newValue;

    public TblAuditLog() {}

    public Long getAuditID() { return auditID; }
    public void setAuditID(Long auditID) { this.auditID = auditID; }

    public String getTableName() { return tableName; }
    public void setTableName(String tableName) { this.tableName = tableName; }

    public Long getRecordID() { return recordID; }
    public void setRecordID(Long recordID) { this.recordID = recordID; }

    public String getAction() { return action; }
    public void setAction(String action) { this.action = action; }

    public TblUsers getTblUsers() { return tblUsers; }
    public void setTblUsers(TblUsers tblUsers) { this.tblUsers = tblUsers; }

    public LocalDateTime getChangeDate() { return changeDate; }
    public void setChangeDate(LocalDateTime changeDate) { this.changeDate = changeDate; }

    public String getOldValue() { return oldValue; }
    public void setOldValue(String oldValue) { this.oldValue = oldValue; }

    public String getNewValue() { return newValue; }
    public void setNewValue(String newValue) { this.newValue = newValue; }

}
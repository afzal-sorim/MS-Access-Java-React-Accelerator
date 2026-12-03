package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblAuditLog. Constraints come from the Access column metadata only. */
public class TblAuditLogDTO {
    private Long auditID;
    @Size(max = 50, message = "TableName must be at most 50 characters")
    private String tableName;
    private Long recordID;
    @Size(max = 20, message = "Action must be at most 20 characters")
    private String action;
    private Long changedBy;
    private LocalDateTime changeDate;
    private String oldValue;
    private String newValue;

    public Long getAuditID() { return auditID; }
    public void setAuditID(Long auditID) { this.auditID = auditID; }

    public String getTableName() { return tableName; }
    public void setTableName(String tableName) { this.tableName = tableName; }

    public Long getRecordID() { return recordID; }
    public void setRecordID(Long recordID) { this.recordID = recordID; }

    public String getAction() { return action; }
    public void setAction(String action) { this.action = action; }

    public Long getChangedBy() { return changedBy; }
    public void setChangedBy(Long changedBy) { this.changedBy = changedBy; }

    public LocalDateTime getChangeDate() { return changeDate; }
    public void setChangeDate(LocalDateTime changeDate) { this.changeDate = changeDate; }

    public String getOldValue() { return oldValue; }
    public void setOldValue(String oldValue) { this.oldValue = oldValue; }

    public String getNewValue() { return newValue; }
    public void setNewValue(String newValue) { this.newValue = newValue; }

}
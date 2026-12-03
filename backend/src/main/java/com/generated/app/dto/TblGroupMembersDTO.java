package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblGroupMembers. Constraints come from the Access column metadata only. */
public class TblGroupMembersDTO {
    private Long groupMemberID;
    @NotNull(message = "GroupID is required")
    private Long groupID;
    @NotNull(message = "PersonID is required")
    private Long personID;
    private LocalDateTime joinedDate;
    @Size(max = 50, message = "Role must be at most 50 characters")
    private String role;

    public Long getGroupMemberID() { return groupMemberID; }
    public void setGroupMemberID(Long groupMemberID) { this.groupMemberID = groupMemberID; }

    public Long getGroupID() { return groupID; }
    public void setGroupID(Long groupID) { this.groupID = groupID; }

    public Long getPersonID() { return personID; }
    public void setPersonID(Long personID) { this.personID = personID; }

    public LocalDateTime getJoinedDate() { return joinedDate; }
    public void setJoinedDate(LocalDateTime joinedDate) { this.joinedDate = joinedDate; }

    public String getRole() { return role; }
    public void setRole(String role) { this.role = role; }

}
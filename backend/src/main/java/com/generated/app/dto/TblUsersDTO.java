package com.generated.app.dto;

import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** DTO for TblUsers. Constraints come from the Access column metadata only. */
public class TblUsersDTO {
    private Long userID;
    @NotNull(message = "UserName is required")
    @Size(max = 50, message = "UserName must be at most 50 characters")
    private String userName;
    @Size(max = 100, message = "FullName must be at most 100 characters")
    private String fullName;
    @Size(max = 150, message = "EmailAddress must be at most 150 characters")
    private String emailAddress;
    @Size(max = 30, message = "Role must be at most 30 characters")
    private String role;
    private Boolean isActive;

    public Long getUserID() { return userID; }
    public void setUserID(Long userID) { this.userID = userID; }

    public String getUserName() { return userName; }
    public void setUserName(String userName) { this.userName = userName; }

    public String getFullName() { return fullName; }
    public void setFullName(String fullName) { this.fullName = fullName; }

    public String getEmailAddress() { return emailAddress; }
    public void setEmailAddress(String emailAddress) { this.emailAddress = emailAddress; }

    public String getRole() { return role; }
    public void setRole(String role) { this.role = role; }

    public Boolean getIsActive() { return isActive; }
    public void setIsActive(Boolean isActive) { this.isActive = isActive; }

}
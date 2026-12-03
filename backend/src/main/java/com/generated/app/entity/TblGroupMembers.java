package com.generated.app.entity;

import jakarta.persistence.*;
import java.math.BigDecimal;
import java.time.LocalDateTime;

/** JPA entity for tblGroupMembers. */
@Entity
@Table(name = "tblgroupmembers_eoc", schema = "fe_rv")
public class TblGroupMembers {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "group_member_id")
    private Long groupMemberID;

    @ManyToOne
    @JoinColumn(name = "group_id")
    private TblGroups tblGroups;

    @ManyToOne
    @JoinColumn(name = "person_id")
    private TblPeople tblPeople;

    @Column(name = "joined_date")
    private LocalDateTime joinedDate;

    @Column
    private String role;

    public TblGroupMembers() {}

    public Long getGroupMemberID() { return groupMemberID; }
    public void setGroupMemberID(Long groupMemberID) { this.groupMemberID = groupMemberID; }

    public TblGroups getTblGroups() { return tblGroups; }
    public void setTblGroups(TblGroups tblGroups) { this.tblGroups = tblGroups; }

    public TblPeople getTblPeople() { return tblPeople; }
    public void setTblPeople(TblPeople tblPeople) { this.tblPeople = tblPeople; }

    public LocalDateTime getJoinedDate() { return joinedDate; }
    public void setJoinedDate(LocalDateTime joinedDate) { this.joinedDate = joinedDate; }

    public String getRole() { return role; }
    public void setRole(String role) { this.role = role; }

}
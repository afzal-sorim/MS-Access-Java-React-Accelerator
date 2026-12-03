# Migration review — PeopleManager1

## 1. Conversion summary
- Mode: **schema-first** · Completeness: **COMPLETE**
- Target: PostgreSQL 16, schema `fe_rv`, table suffix `_eoc`
- Authoritative tables: 32 · referenced-only: 0 · unresolved references: 0
- VBA procedures with database evidence (AST): 1

## 2. Table-by-table reconciliation
| Source table | Target table | Status | Confidence | Columns | PK |
|---|---|---|---|---|---|
| tblAddresses | tbladdresses_eoc | AUTHORITATIVE | 1.00 | 10 | address_id |
| tblAddressTypes | tbladdresstypes_eoc | AUTHORITATIVE | 1.00 | 2 | address_type_id |
| tblAppointments | tblappointments_eoc | AUTHORITATIVE | 1.00 | 7 | appointment_id |
| tblAuditLog | tblauditlog_eoc | AUTHORITATIVE | 1.00 | 8 | audit_id |
| tblCities | tblcities_eoc | AUTHORITATIVE | 1.00 | 3 | city_id |
| tblCountries | tblcountries_eoc | AUTHORITATIVE | 1.00 | 4 | country_id |
| tblDepartments | tbldepartments_eoc | AUTHORITATIVE | 1.00 | 6 | department_id |
| tblDocuments | tbldocuments_eoc | AUTHORITATIVE | 1.00 | 7 | document_id |
| tblEmails | tblemails_eoc | AUTHORITATIVE | 1.00 | 5 | email_id |
| tblEmailTypes | tblemailtypes_eoc | AUTHORITATIVE | 1.00 | 2 | email_type_id |
| tblEmergencyContacts | tblemergencycontacts_eoc | AUTHORITATIVE | 1.00 | 6 | emergency_contact_id |
| tblEmploymentHistory | tblemploymenthistory_eoc | AUTHORITATIVE | 1.00 | 10 | employment_history_id |
| tblGroupMembers | tblgroupmembers_eoc | AUTHORITATIVE | 1.00 | 5 | group_member_id |
| tblGroups | tblgroups_eoc | AUTHORITATIVE | 1.00 | 5 | group_id |
| tblInteractions | tblinteractions_eoc | AUTHORITATIVE | 1.00 | 7 | interaction_id |
| tblLanguages | tbllanguages_eoc | AUTHORITATIVE | 1.00 | 3 | language_id |
| tblNotes | tblnotes_eoc | AUTHORITATIVE | 1.00 | 6 | note_id |
| tblOrganizations | tblorganizations_eoc | AUTHORITATIVE | 1.00 | 7 | organization_id |
| tblPeople | tblpeople_eoc | AUTHORITATIVE | 1.00 | 20 | person_id |
| tblPersonLanguages | tblpersonlanguages_eoc | AUTHORITATIVE | 1.00 | 4 | person_language_id |
| tblPersonRelationships | tblpersonrelationships_eoc | AUTHORITATIVE | 1.00 | 5 | relationship_id |
| tblPersonSkills | tblpersonskills_eoc | AUTHORITATIVE | 1.00 | 6 | person_skill_id |
| tblPhoneNumbers | tblphonenumbers_eoc | AUTHORITATIVE | 1.00 | 6 | phone_id |
| tblPhoneTypes | tblphonetypes_eoc | AUTHORITATIVE | 1.00 | 2 | phone_type_id |
| tblPositions | tblpositions_eoc | AUTHORITATIVE | 1.00 | 6 | position_id |
| tblSkills | tblskills_eoc | AUTHORITATIVE | 1.00 | 4 | skill_id |
| tblStates | tblstates_eoc | AUTHORITATIVE | 1.00 | 4 | state_id |
| tblSystemSettings | tblsystemsettings_eoc | AUTHORITATIVE | 1.00 | 4 | setting_id |
| tblTaskPriorities | tbltaskpriorities_eoc | AUTHORITATIVE | 1.00 | 3 | priority_id |
| tblTasks | tbltasks_eoc | AUTHORITATIVE | 1.00 | 10 | task_id |
| tblTaskStatuses | tbltaskstatuses_eoc | AUTHORITATIVE | 1.00 | 2 | status_id |
| tblUsers | tblusers_eoc | AUTHORITATIVE | 1.00 | 6 | user_id |

## 3. Missing source tables or columns
- None

## 4. Inferred objects and their confidence
- None

## 5. Relationships not created automatically
- None

## 6. Data migration validation checks
| Target table | Expected rows |
|---|---|
| tbladdresses_eoc | 36 |
| tbladdresstypes_eoc | 4 |
| tblappointments_eoc | 10 |
| tblauditlog_eoc | 12 |
| tblcities_eoc | 12 |
| tblcountries_eoc | 6 |
| tbldepartments_eoc | 11 |
| tbldocuments_eoc | 14 |
| tblemails_eoc | 48 |
| tblemailtypes_eoc | 3 |
| tblemergencycontacts_eoc | 15 |
| tblemploymenthistory_eoc | 31 |
| tblgroupmembers_eoc | 19 |
| tblgroups_eoc | 4 |
| tblinteractions_eoc | 24 |
| tbllanguages_eoc | 8 |
| tblnotes_eoc | 16 |
| tblorganizations_eoc | 5 |
| tblpeople_eoc | 24 |
| tblpersonlanguages_eoc | 40 |
| tblpersonrelationships_eoc | 10 |
| tblpersonskills_eoc | 72 |
| tblphonenumbers_eoc | 48 |
| tblphonetypes_eoc | 4 |
| tblpositions_eoc | 10 |
| tblskills_eoc | 14 |
| tblstates_eoc | 9 |
| tblsystemsettings_eoc | 6 |
| tbltaskpriorities_eoc | 4 |
| tbltasks_eoc | 16 |
| tbltaskstatuses_eoc | 4 |
| tblusers_eoc | 3 |

- Primary-key uniqueness: `SELECT pk, COUNT(*) FROM t GROUP BY pk HAVING COUNT(*) > 1` returns no rows.
- Foreign-key orphans: every child key exists in its parent (LEFT JOIN … WHERE parent IS NULL returns no rows).
- Nullability: NOT NULL columns contain no NULLs after load.
- Checksums: Canonical sort by primary key; normalize NULL, timestamps, decimals, and boolean values before hashing.

## 7. Required manual actions
| Severity | Object | Issue | Action | Hours |
|---|---|---|---|---|
| — | — | None | — | 0 |

**Total estimated effort: 0 hours**

## 8. Final statement
**READY FOR MIGRATION**

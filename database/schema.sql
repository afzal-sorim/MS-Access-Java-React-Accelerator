CREATE SCHEMA IF NOT EXISTS fe_rv;

-- Generated PostgreSQL Schema
-- Source: C:\Users\HP\Desktop\Subu-code\MS-Access-Java-React-Accelerator\uploads\71fa2387_PeopleManager 1.accdb
-- Application: PeopleManager1
-- Region: eoc

SET search_path TO fe_rv;

-- Table: tblAddresses
CREATE TABLE IF NOT EXISTS fe_rv.tbladdresses_eoc (
    address_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT NOT NULL,
    address_type_id BIGINT,
    address_line1 VARCHAR(255),
    address_line2 VARCHAR(255),
    city_id BIGINT,
    state_id BIGINT,
    country_id BIGINT,
    postal_code VARCHAR(20),
    is_primary BOOLEAN
);


-- Table: tblAddressTypes
CREATE TABLE IF NOT EXISTS fe_rv.tbladdresstypes_eoc (
    address_type_id BIGSERIAL NOT NULL PRIMARY KEY,
    type_name VARCHAR(50) NOT NULL
);


-- Table: tblAppointments
CREATE TABLE IF NOT EXISTS fe_rv.tblappointments_eoc (
    appointment_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT,
    title VARCHAR(150),
    location VARCHAR(150),
    start_date_time TIMESTAMP,
    end_date_time TIMESTAMP,
    notes TEXT
);


-- Table: tblAuditLog
CREATE TABLE IF NOT EXISTS fe_rv.tblauditlog_eoc (
    audit_id BIGSERIAL NOT NULL PRIMARY KEY,
    table_name VARCHAR(50),
    record_id BIGINT,
    action VARCHAR(20),
    changed_by BIGINT,
    change_date TIMESTAMP,
    old_value TEXT,
    new_value TEXT
);


-- Table: tblCities
CREATE TABLE IF NOT EXISTS fe_rv.tblcities_eoc (
    city_id BIGSERIAL NOT NULL PRIMARY KEY,
    state_id BIGINT NOT NULL,
    city_name VARCHAR(100) NOT NULL
);


-- Table: tblCountries
CREATE TABLE IF NOT EXISTS fe_rv.tblcountries_eoc (
    country_id BIGSERIAL NOT NULL PRIMARY KEY,
    country_name VARCHAR(100) NOT NULL,
    country_code VARCHAR(3),
    is_active BOOLEAN
);


-- Table: tblDepartments
CREATE TABLE IF NOT EXISTS fe_rv.tbldepartments_eoc (
    department_id BIGSERIAL NOT NULL PRIMARY KEY,
    organization_id BIGINT NOT NULL,
    department_name VARCHAR(100) NOT NULL,
    department_head BIGINT,
    budget NUMERIC(19,4),
    is_active BOOLEAN
);


-- Table: tblDocuments
CREATE TABLE IF NOT EXISTS fe_rv.tbldocuments_eoc (
    document_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT,
    document_name VARCHAR(150),
    category VARCHAR(50),
    file_path VARCHAR(255),
    upload_date TIMESTAMP,
    expiry_date TIMESTAMP
);


-- Table: tblEmails
CREATE TABLE IF NOT EXISTS fe_rv.tblemails_eoc (
    email_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT NOT NULL,
    email_type_id BIGINT,
    email_address VARCHAR(255),
    is_primary BOOLEAN
);


-- Table: tblEmailTypes
CREATE TABLE IF NOT EXISTS fe_rv.tblemailtypes_eoc (
    email_type_id BIGSERIAL NOT NULL PRIMARY KEY,
    type_name VARCHAR(50) NOT NULL
);


-- Table: tblEmergencyContacts
CREATE TABLE IF NOT EXISTS fe_rv.tblemergencycontacts_eoc (
    emergency_contact_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT NOT NULL,
    contact_name VARCHAR(100),
    relationship VARCHAR(50),
    phone_number VARCHAR(30),
    email_address VARCHAR(255)
);


-- Table: tblEmploymentHistory
CREATE TABLE IF NOT EXISTS fe_rv.tblemploymenthistory_eoc (
    employment_history_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT NOT NULL,
    organization_id BIGINT,
    department_id BIGINT,
    position_id BIGINT,
    start_date TIMESTAMP,
    end_date TIMESTAMP,
    employment_type VARCHAR(30),
    salary NUMERIC(19,4),
    termination_reason VARCHAR(255)
);


-- Table: tblGroupMembers
CREATE TABLE IF NOT EXISTS fe_rv.tblgroupmembers_eoc (
    group_member_id BIGSERIAL NOT NULL PRIMARY KEY,
    group_id BIGINT NOT NULL,
    person_id BIGINT NOT NULL,
    joined_date TIMESTAMP,
    role VARCHAR(50)
);


-- Table: tblGroups
CREATE TABLE IF NOT EXISTS fe_rv.tblgroups_eoc (
    group_id BIGSERIAL NOT NULL PRIMARY KEY,
    group_name VARCHAR(100) NOT NULL,
    description TEXT,
    is_active BOOLEAN,
    created_date TIMESTAMP
);


-- Table: tblInteractions
CREATE TABLE IF NOT EXISTS fe_rv.tblinteractions_eoc (
    interaction_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT,
    interaction_date TIMESTAMP,
    interaction_type VARCHAR(50),
    summary VARCHAR(255),
    details TEXT,
    follow_up_required BOOLEAN
);


-- Table: tblLanguages
CREATE TABLE IF NOT EXISTS fe_rv.tbllanguages_eoc (
    language_id BIGSERIAL NOT NULL PRIMARY KEY,
    language_name VARCHAR(50) NOT NULL,
    native_name VARCHAR(50)
);


-- Table: tblNotes
CREATE TABLE IF NOT EXISTS fe_rv.tblnotes_eoc (
    note_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT,
    subject VARCHAR(150),
    note_text TEXT,
    author BIGINT,
    created_date TIMESTAMP
);


-- Table: tblOrganizations
CREATE TABLE IF NOT EXISTS fe_rv.tblorganizations_eoc (
    organization_id BIGSERIAL NOT NULL PRIMARY KEY,
    organization_name VARCHAR(100) NOT NULL,
    industry VARCHAR(100),
    website VARCHAR(255),
    parent_organization_id BIGINT,
    is_active BOOLEAN,
    created_date TIMESTAMP
);


-- Table: tblPeople
CREATE TABLE IF NOT EXISTS fe_rv.tblpeople_eoc (
    person_id BIGSERIAL NOT NULL PRIMARY KEY,
    first_name VARCHAR(50) NOT NULL,
    last_name VARCHAR(50) NOT NULL,
    middle_name VARCHAR(50),
    preferred_name VARCHAR(50),
    date_of_birth TIMESTAMP,
    gender VARCHAR(20),
    national_id VARCHAR(30),
    marital_status VARCHAR(20),
    photo_path VARCHAR(255),
    job_title VARCHAR(100),
    hire_date TIMESTAMP,
    is_active BOOLEAN,
    organization_id BIGINT,
    department_id BIGINT,
    position_id BIGINT,
    manager_id BIGINT,
    notes TEXT,
    created_date TIMESTAMP,
    modified_date TIMESTAMP
);


-- Table: tblPersonLanguages
CREATE TABLE IF NOT EXISTS fe_rv.tblpersonlanguages_eoc (
    person_language_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT NOT NULL,
    language_id BIGINT NOT NULL,
    fluency VARCHAR(20)
);


-- Table: tblPersonRelationships
CREATE TABLE IF NOT EXISTS fe_rv.tblpersonrelationships_eoc (
    relationship_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT NOT NULL,
    related_person_id BIGINT NOT NULL,
    relationship_type VARCHAR(50),
    notes TEXT
);


-- Table: tblPersonSkills
CREATE TABLE IF NOT EXISTS fe_rv.tblpersonskills_eoc (
    person_skill_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT NOT NULL,
    skill_id BIGINT NOT NULL,
    proficiency_level VARCHAR(20),
    years_experience REAL,
    certified BOOLEAN
);


-- Table: tblPhoneNumbers
CREATE TABLE IF NOT EXISTS fe_rv.tblphonenumbers_eoc (
    phone_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT NOT NULL,
    phone_type_id BIGINT,
    phone_number VARCHAR(30),
    extension VARCHAR(10),
    is_primary BOOLEAN
);


-- Table: tblPhoneTypes
CREATE TABLE IF NOT EXISTS fe_rv.tblphonetypes_eoc (
    phone_type_id BIGSERIAL NOT NULL PRIMARY KEY,
    type_name VARCHAR(50) NOT NULL
);


-- Table: tblPositions
CREATE TABLE IF NOT EXISTS fe_rv.tblpositions_eoc (
    position_id BIGSERIAL NOT NULL PRIMARY KEY,
    department_id BIGINT,
    position_title VARCHAR(100) NOT NULL,
    min_salary NUMERIC(19,4),
    max_salary NUMERIC(19,4),
    is_active BOOLEAN
);


-- Table: tblSkills
CREATE TABLE IF NOT EXISTS fe_rv.tblskills_eoc (
    skill_id BIGSERIAL NOT NULL PRIMARY KEY,
    skill_name VARCHAR(100) NOT NULL,
    skill_category VARCHAR(50),
    description TEXT
);


-- Table: tblStates
CREATE TABLE IF NOT EXISTS fe_rv.tblstates_eoc (
    state_id BIGSERIAL NOT NULL PRIMARY KEY,
    country_id BIGINT NOT NULL,
    state_name VARCHAR(100) NOT NULL,
    state_code VARCHAR(10)
);


-- Table: tblSystemSettings
CREATE TABLE IF NOT EXISTS fe_rv.tblsystemsettings_eoc (
    setting_id BIGSERIAL NOT NULL PRIMARY KEY,
    setting_name VARCHAR(100) NOT NULL,
    setting_value VARCHAR(255),
    description TEXT
);


-- Table: tblTaskPriorities
CREATE TABLE IF NOT EXISTS fe_rv.tbltaskpriorities_eoc (
    priority_id BIGSERIAL NOT NULL PRIMARY KEY,
    priority_name VARCHAR(30) NOT NULL,
    color VARCHAR(10)
);


-- Table: tblTasks
CREATE TABLE IF NOT EXISTS fe_rv.tbltasks_eoc (
    task_id BIGSERIAL NOT NULL PRIMARY KEY,
    person_id BIGINT,
    title VARCHAR(150) NOT NULL,
    description TEXT,
    due_date TIMESTAMP,
    priority_id BIGINT,
    status_id BIGINT,
    assigned_to BIGINT,
    created_date TIMESTAMP,
    completed_date TIMESTAMP
);


-- Table: tblTaskStatuses
CREATE TABLE IF NOT EXISTS fe_rv.tbltaskstatuses_eoc (
    status_id BIGSERIAL NOT NULL PRIMARY KEY,
    status_name VARCHAR(30) NOT NULL
);


-- Table: tblUsers
CREATE TABLE IF NOT EXISTS fe_rv.tblusers_eoc (
    user_id BIGSERIAL NOT NULL PRIMARY KEY,
    user_name VARCHAR(50) NOT NULL,
    full_name VARCHAR(100),
    email_address VARCHAR(150),
    role VARCHAR(30),
    is_active BOOLEAN
);


CREATE INDEX IF NOT EXISTS ix_tbladdresses_rel_tbl_addresses_address_type_id_eoc ON fe_rv.tbladdresses_eoc (address_type_id);
CREATE INDEX IF NOT EXISTS ix_tbladdresses_rel_tbl_addresses_city_id_eoc ON fe_rv.tbladdresses_eoc (city_id);
CREATE INDEX IF NOT EXISTS ix_tbladdresses_rel_tbl_addresses_country_id_eoc ON fe_rv.tbladdresses_eoc (country_id);
CREATE INDEX IF NOT EXISTS ix_tbladdresses_rel_tbl_addresses_person_id_eoc ON fe_rv.tbladdresses_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tbladdresses_rel_tbl_addresses_state_id_eoc ON fe_rv.tbladdresses_eoc (state_id);
CREATE INDEX IF NOT EXISTS ix_tblappointments_rel_tbl_appointments_person_id_eoc ON fe_rv.tblappointments_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblauditlog_rel_tbl_audit_log_changed_by_eoc ON fe_rv.tblauditlog_eoc (changed_by);
CREATE INDEX IF NOT EXISTS ix_tblcities_rel_tbl_cities_state_id_eoc ON fe_rv.tblcities_eoc (state_id);
CREATE INDEX IF NOT EXISTS ix_tbldepartments_rel_tbl_departments_department_head_eoc ON fe_rv.tbldepartments_eoc (department_head);
CREATE INDEX IF NOT EXISTS ix_tbldepartments_rel_tbl_departments_organization_id_eoc ON fe_rv.tbldepartments_eoc (organization_id);
CREATE INDEX IF NOT EXISTS ix_tbldocuments_rel_tbl_documents_person_id_eoc ON fe_rv.tbldocuments_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblemails_rel_tbl_emails_email_type_id_eoc ON fe_rv.tblemails_eoc (email_type_id);
CREATE INDEX IF NOT EXISTS ix_tblemails_rel_tbl_emails_person_id_eoc ON fe_rv.tblemails_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblemergencycontacts_rel_tbl_emergency_contacts_person_id_eo ON fe_rv.tblemergencycontacts_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblemploymenthistory_rel_tbl_employment_history_department_i ON fe_rv.tblemploymenthistory_eoc (department_id);
CREATE INDEX IF NOT EXISTS ix_tblemploymenthistory_rel_tbl_employment_history_organization ON fe_rv.tblemploymenthistory_eoc (organization_id);
CREATE INDEX IF NOT EXISTS ix_tblemploymenthistory_rel_tbl_employment_history_person_id_eo ON fe_rv.tblemploymenthistory_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblemploymenthistory_rel_tbl_employment_history_position_id_ ON fe_rv.tblemploymenthistory_eoc (position_id);
CREATE INDEX IF NOT EXISTS ix_tblgroupmembers_rel_tbl_group_members_group_id_eoc ON fe_rv.tblgroupmembers_eoc (group_id);
CREATE INDEX IF NOT EXISTS ix_tblgroupmembers_rel_tbl_group_members_person_id_eoc ON fe_rv.tblgroupmembers_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblinteractions_rel_tbl_interactions_person_id_eoc ON fe_rv.tblinteractions_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblnotes_rel_tbl_notes_author_eoc ON fe_rv.tblnotes_eoc (author);
CREATE INDEX IF NOT EXISTS ix_tblnotes_rel_tbl_notes_person_id_eoc ON fe_rv.tblnotes_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblorganizations_rel_tbl_organizations_parent_organization_i ON fe_rv.tblorganizations_eoc (parent_organization_id);
CREATE INDEX IF NOT EXISTS ix_tblpeople_rel_tbl_people_department_id_eoc ON fe_rv.tblpeople_eoc (department_id);
CREATE INDEX IF NOT EXISTS ix_tblpeople_rel_tbl_people_manager_id_eoc ON fe_rv.tblpeople_eoc (manager_id);
CREATE INDEX IF NOT EXISTS ix_tblpeople_rel_tbl_people_organization_id_eoc ON fe_rv.tblpeople_eoc (organization_id);
CREATE INDEX IF NOT EXISTS ix_tblpeople_rel_tbl_people_position_id_eoc ON fe_rv.tblpeople_eoc (position_id);
CREATE INDEX IF NOT EXISTS ix_tblpersonlanguages_rel_tbl_person_languages_language_id_eoc ON fe_rv.tblpersonlanguages_eoc (language_id);
CREATE INDEX IF NOT EXISTS ix_tblpersonlanguages_rel_tbl_person_languages_person_id_eoc ON fe_rv.tblpersonlanguages_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblpersonrelationships_rel_tbl_person_relationships_person_i ON fe_rv.tblpersonrelationships_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblpersonrelationships_rel_tbl_person_relationships_related_ ON fe_rv.tblpersonrelationships_eoc (related_person_id);
CREATE INDEX IF NOT EXISTS ix_tblpersonskills_rel_tbl_person_skills_person_id_eoc ON fe_rv.tblpersonskills_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblpersonskills_rel_tbl_person_skills_skill_id_eoc ON fe_rv.tblpersonskills_eoc (skill_id);
CREATE INDEX IF NOT EXISTS ix_tblphonenumbers_rel_tbl_phone_numbers_person_id_eoc ON fe_rv.tblphonenumbers_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tblphonenumbers_rel_tbl_phone_numbers_phone_type_id_eoc ON fe_rv.tblphonenumbers_eoc (phone_type_id);
CREATE INDEX IF NOT EXISTS ix_tblpositions_rel_tbl_positions_department_id_eoc ON fe_rv.tblpositions_eoc (department_id);
CREATE INDEX IF NOT EXISTS ix_tblstates_rel_tbl_states_country_id_eoc ON fe_rv.tblstates_eoc (country_id);
CREATE INDEX IF NOT EXISTS ix_tbltasks_rel_tbl_tasks_assigned_to_eoc ON fe_rv.tbltasks_eoc (assigned_to);
CREATE INDEX IF NOT EXISTS ix_tbltasks_rel_tbl_tasks_person_id_eoc ON fe_rv.tbltasks_eoc (person_id);
CREATE INDEX IF NOT EXISTS ix_tbltasks_rel_tbl_tasks_priority_id_eoc ON fe_rv.tbltasks_eoc (priority_id);
CREATE INDEX IF NOT EXISTS ix_tbltasks_rel_tbl_tasks_status_id_eoc ON fe_rv.tbltasks_eoc (status_id);
ALTER TABLE fe_rv.tbladdresses_eoc ADD CONSTRAINT rel_tbl_addresses_address_type_id_address_type_id FOREIGN KEY (address_type_id) REFERENCES fe_rv.tbladdresstypes_eoc (address_type_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tbladdresses_eoc ADD CONSTRAINT rel_tbl_addresses_city_id_city_id FOREIGN KEY (city_id) REFERENCES fe_rv.tblcities_eoc (city_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tbladdresses_eoc ADD CONSTRAINT rel_tbl_addresses_country_id_country_id FOREIGN KEY (country_id) REFERENCES fe_rv.tblcountries_eoc (country_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tbladdresses_eoc ADD CONSTRAINT rel_tbl_addresses_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tbladdresses_eoc ADD CONSTRAINT rel_tbl_addresses_state_id_state_id FOREIGN KEY (state_id) REFERENCES fe_rv.tblstates_eoc (state_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblappointments_eoc ADD CONSTRAINT rel_tbl_appointments_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblauditlog_eoc ADD CONSTRAINT rel_tbl_audit_log_changed_by_changed_by FOREIGN KEY (changed_by) REFERENCES fe_rv.tblusers_eoc (user_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblcities_eoc ADD CONSTRAINT rel_tbl_cities_state_id_state_id FOREIGN KEY (state_id) REFERENCES fe_rv.tblstates_eoc (state_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tbldepartments_eoc ADD CONSTRAINT rel_tbl_departments_department_head_department_head FOREIGN KEY (department_head) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tbldepartments_eoc ADD CONSTRAINT rel_tbl_departments_organization_id_organization_id FOREIGN KEY (organization_id) REFERENCES fe_rv.tblorganizations_eoc (organization_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tbldocuments_eoc ADD CONSTRAINT rel_tbl_documents_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblemails_eoc ADD CONSTRAINT rel_tbl_emails_email_type_id_email_type_id FOREIGN KEY (email_type_id) REFERENCES fe_rv.tblemailtypes_eoc (email_type_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblemails_eoc ADD CONSTRAINT rel_tbl_emails_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblemergencycontacts_eoc ADD CONSTRAINT rel_tbl_emergency_contacts_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblemploymenthistory_eoc ADD CONSTRAINT rel_tbl_employment_history_department_id_department_id FOREIGN KEY (department_id) REFERENCES fe_rv.tbldepartments_eoc (department_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblemploymenthistory_eoc ADD CONSTRAINT rel_tbl_employment_history_organization_id_organization_id FOREIGN KEY (organization_id) REFERENCES fe_rv.tblorganizations_eoc (organization_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblemploymenthistory_eoc ADD CONSTRAINT rel_tbl_employment_history_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblemploymenthistory_eoc ADD CONSTRAINT rel_tbl_employment_history_position_id_position_id FOREIGN KEY (position_id) REFERENCES fe_rv.tblpositions_eoc (position_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblgroupmembers_eoc ADD CONSTRAINT rel_tbl_group_members_group_id_group_id FOREIGN KEY (group_id) REFERENCES fe_rv.tblgroups_eoc (group_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblgroupmembers_eoc ADD CONSTRAINT rel_tbl_group_members_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblinteractions_eoc ADD CONSTRAINT rel_tbl_interactions_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblnotes_eoc ADD CONSTRAINT rel_tbl_notes_author_author FOREIGN KEY (author) REFERENCES fe_rv.tblusers_eoc (user_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblnotes_eoc ADD CONSTRAINT rel_tbl_notes_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblorganizations_eoc ADD CONSTRAINT rel_tbl_organizations_parent_organization_id_parent_organization_id FOREIGN KEY (parent_organization_id) REFERENCES fe_rv.tblorganizations_eoc (organization_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblpeople_eoc ADD CONSTRAINT rel_tbl_people_department_id_department_id FOREIGN KEY (department_id) REFERENCES fe_rv.tbldepartments_eoc (department_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblpeople_eoc ADD CONSTRAINT rel_tbl_people_manager_id_manager_id FOREIGN KEY (manager_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblpeople_eoc ADD CONSTRAINT rel_tbl_people_organization_id_organization_id FOREIGN KEY (organization_id) REFERENCES fe_rv.tblorganizations_eoc (organization_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblpeople_eoc ADD CONSTRAINT rel_tbl_people_position_id_position_id FOREIGN KEY (position_id) REFERENCES fe_rv.tblpositions_eoc (position_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblpersonlanguages_eoc ADD CONSTRAINT rel_tbl_person_languages_language_id_language_id FOREIGN KEY (language_id) REFERENCES fe_rv.tbllanguages_eoc (language_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblpersonlanguages_eoc ADD CONSTRAINT rel_tbl_person_languages_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblpersonrelationships_eoc ADD CONSTRAINT rel_tbl_person_relationships_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblpersonrelationships_eoc ADD CONSTRAINT rel_tbl_person_relationships_related_person_id_related_person_id FOREIGN KEY (related_person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblpersonskills_eoc ADD CONSTRAINT rel_tbl_person_skills_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblpersonskills_eoc ADD CONSTRAINT rel_tbl_person_skills_skill_id_skill_id FOREIGN KEY (skill_id) REFERENCES fe_rv.tblskills_eoc (skill_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblphonenumbers_eoc ADD CONSTRAINT rel_tbl_phone_numbers_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tblphonenumbers_eoc ADD CONSTRAINT rel_tbl_phone_numbers_phone_type_id_phone_type_id FOREIGN KEY (phone_type_id) REFERENCES fe_rv.tblphonetypes_eoc (phone_type_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblpositions_eoc ADD CONSTRAINT rel_tbl_positions_department_id_department_id FOREIGN KEY (department_id) REFERENCES fe_rv.tbldepartments_eoc (department_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tblstates_eoc ADD CONSTRAINT rel_tbl_states_country_id_country_id FOREIGN KEY (country_id) REFERENCES fe_rv.tblcountries_eoc (country_id) ON UPDATE CASCADE ON DELETE CASCADE;
ALTER TABLE fe_rv.tbltasks_eoc ADD CONSTRAINT rel_tbl_tasks_assigned_to_assigned_to FOREIGN KEY (assigned_to) REFERENCES fe_rv.tblusers_eoc (user_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tbltasks_eoc ADD CONSTRAINT rel_tbl_tasks_person_id_person_id FOREIGN KEY (person_id) REFERENCES fe_rv.tblpeople_eoc (person_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tbltasks_eoc ADD CONSTRAINT rel_tbl_tasks_priority_id_priority_id FOREIGN KEY (priority_id) REFERENCES fe_rv.tbltaskpriorities_eoc (priority_id) ON UPDATE CASCADE;
ALTER TABLE fe_rv.tbltasks_eoc ADD CONSTRAINT rel_tbl_tasks_status_id_status_id FOREIGN KEY (status_id) REFERENCES fe_rv.tbltaskstatuses_eoc (status_id) ON UPDATE CASCADE;
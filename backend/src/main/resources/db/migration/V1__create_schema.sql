-- Flyway V1: schema generated from the Access database.
-- Table/column names are produced by the SAME naming rule as the JPA
-- entities (SpringBootGenerator.physical_table) so ddl-auto=validate passes.
-- Idempotent: safe on a clean database and on re-runs (IF NOT EXISTS).

CREATE SCHEMA IF NOT EXISTS "fe_rv";

CREATE TABLE IF NOT EXISTS "fe_rv"."tbladdresses_eoc" (
    "address_id" bigserial PRIMARY KEY,
    "person_id" bigint NOT NULL,
    "address_type_id" bigint,
    "address_line1" varchar(255),
    "address_line2" varchar(255),
    "city_id" bigint,
    "state_id" bigint,
    "country_id" bigint,
    "postal_code" varchar(20),
    "is_primary" boolean
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tbladdresstypes_eoc" (
    "address_type_id" bigserial PRIMARY KEY,
    "type_name" varchar(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblappointments_eoc" (
    "appointment_id" bigserial PRIMARY KEY,
    "person_id" bigint,
    "title" varchar(150),
    "location" varchar(150),
    "start_date_time" timestamp,
    "end_date_time" timestamp,
    "notes" text
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblauditlog_eoc" (
    "audit_id" bigserial PRIMARY KEY,
    "table_name" varchar(50),
    "record_id" bigint,
    "action" varchar(20),
    "changed_by" bigint,
    "change_date" timestamp,
    "old_value" text,
    "new_value" text
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblcities_eoc" (
    "city_id" bigserial PRIMARY KEY,
    "state_id" bigint NOT NULL,
    "city_name" varchar(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblcountries_eoc" (
    "country_id" bigserial PRIMARY KEY,
    "country_name" varchar(100) NOT NULL,
    "country_code" varchar(3),
    "is_active" boolean
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tbldepartments_eoc" (
    "department_id" bigserial PRIMARY KEY,
    "organization_id" bigint NOT NULL,
    "department_name" varchar(100) NOT NULL,
    "department_head" bigint,
    "budget" numeric(19,4),
    "is_active" boolean
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tbldocuments_eoc" (
    "document_id" bigserial PRIMARY KEY,
    "person_id" bigint,
    "document_name" varchar(150),
    "category" varchar(50),
    "file_path" varchar(255),
    "upload_date" timestamp,
    "expiry_date" timestamp
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblemails_eoc" (
    "email_id" bigserial PRIMARY KEY,
    "person_id" bigint NOT NULL,
    "email_type_id" bigint,
    "email_address" varchar(255),
    "is_primary" boolean
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblemailtypes_eoc" (
    "email_type_id" bigserial PRIMARY KEY,
    "type_name" varchar(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblemergencycontacts_eoc" (
    "emergency_contact_id" bigserial PRIMARY KEY,
    "person_id" bigint NOT NULL,
    "contact_name" varchar(100),
    "relationship" varchar(50),
    "phone_number" varchar(30),
    "email_address" varchar(255)
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblemploymenthistory_eoc" (
    "employment_history_id" bigserial PRIMARY KEY,
    "person_id" bigint NOT NULL,
    "organization_id" bigint,
    "department_id" bigint,
    "position_id" bigint,
    "start_date" timestamp,
    "end_date" timestamp,
    "employment_type" varchar(30),
    "salary" numeric(19,4),
    "termination_reason" varchar(255)
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblgroupmembers_eoc" (
    "group_member_id" bigserial PRIMARY KEY,
    "group_id" bigint NOT NULL,
    "person_id" bigint NOT NULL,
    "joined_date" timestamp,
    "role" varchar(50)
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblgroups_eoc" (
    "group_id" bigserial PRIMARY KEY,
    "group_name" varchar(100) NOT NULL,
    "description" text,
    "is_active" boolean,
    "created_date" timestamp
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblinteractions_eoc" (
    "interaction_id" bigserial PRIMARY KEY,
    "person_id" bigint,
    "interaction_date" timestamp,
    "interaction_type" varchar(50),
    "summary" varchar(255),
    "details" text,
    "follow_up_required" boolean
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tbllanguages_eoc" (
    "language_id" bigserial PRIMARY KEY,
    "language_name" varchar(50) NOT NULL,
    "native_name" varchar(50)
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblnotes_eoc" (
    "note_id" bigserial PRIMARY KEY,
    "person_id" bigint,
    "subject" varchar(150),
    "note_text" text,
    "author" bigint,
    "created_date" timestamp
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblorganizations_eoc" (
    "organization_id" bigserial PRIMARY KEY,
    "organization_name" varchar(100) NOT NULL,
    "industry" varchar(100),
    "website" varchar(255),
    "parent_organization_id" bigint,
    "is_active" boolean,
    "created_date" timestamp
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblpeople_eoc" (
    "person_id" bigserial PRIMARY KEY,
    "first_name" varchar(50) NOT NULL,
    "last_name" varchar(50) NOT NULL,
    "middle_name" varchar(50),
    "preferred_name" varchar(50),
    "date_of_birth" timestamp,
    "gender" varchar(20),
    "national_id" varchar(30),
    "marital_status" varchar(20),
    "photo_path" varchar(255),
    "job_title" varchar(100),
    "hire_date" timestamp,
    "is_active" boolean,
    "organization_id" bigint,
    "department_id" bigint,
    "position_id" bigint,
    "manager_id" bigint,
    "notes" text,
    "created_date" timestamp,
    "modified_date" timestamp
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblpersonlanguages_eoc" (
    "person_language_id" bigserial PRIMARY KEY,
    "person_id" bigint NOT NULL,
    "language_id" bigint NOT NULL,
    "fluency" varchar(20)
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblpersonrelationships_eoc" (
    "relationship_id" bigserial PRIMARY KEY,
    "person_id" bigint NOT NULL,
    "related_person_id" bigint NOT NULL,
    "relationship_type" varchar(50),
    "notes" text
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblpersonskills_eoc" (
    "person_skill_id" bigserial PRIMARY KEY,
    "person_id" bigint NOT NULL,
    "skill_id" bigint NOT NULL,
    "proficiency_level" varchar(20),
    "years_experience" real,
    "certified" boolean
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblphonenumbers_eoc" (
    "phone_id" bigserial PRIMARY KEY,
    "person_id" bigint NOT NULL,
    "phone_type_id" bigint,
    "phone_number" varchar(30),
    "extension" varchar(10),
    "is_primary" boolean
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblphonetypes_eoc" (
    "phone_type_id" bigserial PRIMARY KEY,
    "type_name" varchar(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblpositions_eoc" (
    "position_id" bigserial PRIMARY KEY,
    "department_id" bigint,
    "position_title" varchar(100) NOT NULL,
    "min_salary" numeric(19,4),
    "max_salary" numeric(19,4),
    "is_active" boolean
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblskills_eoc" (
    "skill_id" bigserial PRIMARY KEY,
    "skill_name" varchar(100) NOT NULL,
    "skill_category" varchar(50),
    "description" text
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblstates_eoc" (
    "state_id" bigserial PRIMARY KEY,
    "country_id" bigint NOT NULL,
    "state_name" varchar(100) NOT NULL,
    "state_code" varchar(10)
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblsystemsettings_eoc" (
    "setting_id" bigserial PRIMARY KEY,
    "setting_name" varchar(100) NOT NULL,
    "setting_value" varchar(255),
    "description" text
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tbltaskpriorities_eoc" (
    "priority_id" bigserial PRIMARY KEY,
    "priority_name" varchar(30) NOT NULL,
    "color" varchar(10)
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tbltasks_eoc" (
    "task_id" bigserial PRIMARY KEY,
    "person_id" bigint,
    "title" varchar(150) NOT NULL,
    "description" text,
    "due_date" timestamp,
    "priority_id" bigint,
    "status_id" bigint,
    "assigned_to" bigint,
    "created_date" timestamp,
    "completed_date" timestamp
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tbltaskstatuses_eoc" (
    "status_id" bigserial PRIMARY KEY,
    "status_name" varchar(30) NOT NULL
);

CREATE TABLE IF NOT EXISTS "fe_rv"."tblusers_eoc" (
    "user_id" bigserial PRIMARY KEY,
    "user_name" varchar(50) NOT NULL,
    "full_name" varchar(100),
    "email_address" varchar(150),
    "role" varchar(30),
    "is_active" boolean
);

DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_addresses_address_type_id') THEN ALTER TABLE "fe_rv"."tbladdresses_eoc" ADD CONSTRAINT "fk_rel_tbl_addresses_address_type_id" FOREIGN KEY ("address_type_id") REFERENCES "fe_rv"."tbladdresstypes_eoc" ("address_type_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_addresses_city_id') THEN ALTER TABLE "fe_rv"."tbladdresses_eoc" ADD CONSTRAINT "fk_rel_tbl_addresses_city_id" FOREIGN KEY ("city_id") REFERENCES "fe_rv"."tblcities_eoc" ("city_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_addresses_country_id') THEN ALTER TABLE "fe_rv"."tbladdresses_eoc" ADD CONSTRAINT "fk_rel_tbl_addresses_country_id" FOREIGN KEY ("country_id") REFERENCES "fe_rv"."tblcountries_eoc" ("country_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_addresses_person_id') THEN ALTER TABLE "fe_rv"."tbladdresses_eoc" ADD CONSTRAINT "fk_rel_tbl_addresses_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_addresses_state_id') THEN ALTER TABLE "fe_rv"."tbladdresses_eoc" ADD CONSTRAINT "fk_rel_tbl_addresses_state_id" FOREIGN KEY ("state_id") REFERENCES "fe_rv"."tblstates_eoc" ("state_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_appointments_person_id') THEN ALTER TABLE "fe_rv"."tblappointments_eoc" ADD CONSTRAINT "fk_rel_tbl_appointments_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_audit_log_changed_by') THEN ALTER TABLE "fe_rv"."tblauditlog_eoc" ADD CONSTRAINT "fk_rel_tbl_audit_log_changed_by" FOREIGN KEY ("changed_by") REFERENCES "fe_rv"."tblusers_eoc" ("user_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_cities_state_id') THEN ALTER TABLE "fe_rv"."tblcities_eoc" ADD CONSTRAINT "fk_rel_tbl_cities_state_id" FOREIGN KEY ("state_id") REFERENCES "fe_rv"."tblstates_eoc" ("state_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_departments_organization_id') THEN ALTER TABLE "fe_rv"."tbldepartments_eoc" ADD CONSTRAINT "fk_rel_tbl_departments_organization_id" FOREIGN KEY ("organization_id") REFERENCES "fe_rv"."tblorganizations_eoc" ("organization_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_documents_person_id') THEN ALTER TABLE "fe_rv"."tbldocuments_eoc" ADD CONSTRAINT "fk_rel_tbl_documents_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_emails_email_type_id') THEN ALTER TABLE "fe_rv"."tblemails_eoc" ADD CONSTRAINT "fk_rel_tbl_emails_email_type_id" FOREIGN KEY ("email_type_id") REFERENCES "fe_rv"."tblemailtypes_eoc" ("email_type_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_emails_person_id') THEN ALTER TABLE "fe_rv"."tblemails_eoc" ADD CONSTRAINT "fk_rel_tbl_emails_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_emergency_contacts_person_id') THEN ALTER TABLE "fe_rv"."tblemergencycontacts_eoc" ADD CONSTRAINT "fk_rel_tbl_emergency_contacts_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_employment_history_department_id') THEN ALTER TABLE "fe_rv"."tblemploymenthistory_eoc" ADD CONSTRAINT "fk_rel_tbl_employment_history_department_id" FOREIGN KEY ("department_id") REFERENCES "fe_rv"."tbldepartments_eoc" ("department_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_employment_history_organization_id') THEN ALTER TABLE "fe_rv"."tblemploymenthistory_eoc" ADD CONSTRAINT "fk_rel_tbl_employment_history_organization_id" FOREIGN KEY ("organization_id") REFERENCES "fe_rv"."tblorganizations_eoc" ("organization_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_employment_history_person_id') THEN ALTER TABLE "fe_rv"."tblemploymenthistory_eoc" ADD CONSTRAINT "fk_rel_tbl_employment_history_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_employment_history_position_id') THEN ALTER TABLE "fe_rv"."tblemploymenthistory_eoc" ADD CONSTRAINT "fk_rel_tbl_employment_history_position_id" FOREIGN KEY ("position_id") REFERENCES "fe_rv"."tblpositions_eoc" ("position_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_group_members_group_id') THEN ALTER TABLE "fe_rv"."tblgroupmembers_eoc" ADD CONSTRAINT "fk_rel_tbl_group_members_group_id" FOREIGN KEY ("group_id") REFERENCES "fe_rv"."tblgroups_eoc" ("group_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_group_members_person_id') THEN ALTER TABLE "fe_rv"."tblgroupmembers_eoc" ADD CONSTRAINT "fk_rel_tbl_group_members_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_interactions_person_id') THEN ALTER TABLE "fe_rv"."tblinteractions_eoc" ADD CONSTRAINT "fk_rel_tbl_interactions_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_notes_author') THEN ALTER TABLE "fe_rv"."tblnotes_eoc" ADD CONSTRAINT "fk_rel_tbl_notes_author" FOREIGN KEY ("author") REFERENCES "fe_rv"."tblusers_eoc" ("user_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_notes_person_id') THEN ALTER TABLE "fe_rv"."tblnotes_eoc" ADD CONSTRAINT "fk_rel_tbl_notes_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_organizations_parent_organization_id') THEN ALTER TABLE "fe_rv"."tblorganizations_eoc" ADD CONSTRAINT "fk_rel_tbl_organizations_parent_organization_id" FOREIGN KEY ("parent_organization_id") REFERENCES "fe_rv"."tblorganizations_eoc" ("organization_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_people_department_id') THEN ALTER TABLE "fe_rv"."tblpeople_eoc" ADD CONSTRAINT "fk_rel_tbl_people_department_id" FOREIGN KEY ("department_id") REFERENCES "fe_rv"."tbldepartments_eoc" ("department_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_people_manager_id') THEN ALTER TABLE "fe_rv"."tblpeople_eoc" ADD CONSTRAINT "fk_rel_tbl_people_manager_id" FOREIGN KEY ("manager_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_people_organization_id') THEN ALTER TABLE "fe_rv"."tblpeople_eoc" ADD CONSTRAINT "fk_rel_tbl_people_organization_id" FOREIGN KEY ("organization_id") REFERENCES "fe_rv"."tblorganizations_eoc" ("organization_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_people_position_id') THEN ALTER TABLE "fe_rv"."tblpeople_eoc" ADD CONSTRAINT "fk_rel_tbl_people_position_id" FOREIGN KEY ("position_id") REFERENCES "fe_rv"."tblpositions_eoc" ("position_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_person_languages_language_id') THEN ALTER TABLE "fe_rv"."tblpersonlanguages_eoc" ADD CONSTRAINT "fk_rel_tbl_person_languages_language_id" FOREIGN KEY ("language_id") REFERENCES "fe_rv"."tbllanguages_eoc" ("language_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_person_languages_person_id') THEN ALTER TABLE "fe_rv"."tblpersonlanguages_eoc" ADD CONSTRAINT "fk_rel_tbl_person_languages_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_person_relationships_person_id') THEN ALTER TABLE "fe_rv"."tblpersonrelationships_eoc" ADD CONSTRAINT "fk_rel_tbl_person_relationships_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_person_relationships_related_person_id') THEN ALTER TABLE "fe_rv"."tblpersonrelationships_eoc" ADD CONSTRAINT "fk_rel_tbl_person_relationships_related_person_id" FOREIGN KEY ("related_person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_person_skills_person_id') THEN ALTER TABLE "fe_rv"."tblpersonskills_eoc" ADD CONSTRAINT "fk_rel_tbl_person_skills_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_person_skills_skill_id') THEN ALTER TABLE "fe_rv"."tblpersonskills_eoc" ADD CONSTRAINT "fk_rel_tbl_person_skills_skill_id" FOREIGN KEY ("skill_id") REFERENCES "fe_rv"."tblskills_eoc" ("skill_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_phone_numbers_person_id') THEN ALTER TABLE "fe_rv"."tblphonenumbers_eoc" ADD CONSTRAINT "fk_rel_tbl_phone_numbers_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_phone_numbers_phone_type_id') THEN ALTER TABLE "fe_rv"."tblphonenumbers_eoc" ADD CONSTRAINT "fk_rel_tbl_phone_numbers_phone_type_id" FOREIGN KEY ("phone_type_id") REFERENCES "fe_rv"."tblphonetypes_eoc" ("phone_type_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_positions_department_id') THEN ALTER TABLE "fe_rv"."tblpositions_eoc" ADD CONSTRAINT "fk_rel_tbl_positions_department_id" FOREIGN KEY ("department_id") REFERENCES "fe_rv"."tbldepartments_eoc" ("department_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_states_country_id') THEN ALTER TABLE "fe_rv"."tblstates_eoc" ADD CONSTRAINT "fk_rel_tbl_states_country_id" FOREIGN KEY ("country_id") REFERENCES "fe_rv"."tblcountries_eoc" ("country_id") ON DELETE CASCADE; END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_tasks_assigned_to') THEN ALTER TABLE "fe_rv"."tbltasks_eoc" ADD CONSTRAINT "fk_rel_tbl_tasks_assigned_to" FOREIGN KEY ("assigned_to") REFERENCES "fe_rv"."tblusers_eoc" ("user_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_tasks_person_id') THEN ALTER TABLE "fe_rv"."tbltasks_eoc" ADD CONSTRAINT "fk_rel_tbl_tasks_person_id" FOREIGN KEY ("person_id") REFERENCES "fe_rv"."tblpeople_eoc" ("person_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_tasks_priority_id') THEN ALTER TABLE "fe_rv"."tbltasks_eoc" ADD CONSTRAINT "fk_rel_tbl_tasks_priority_id" FOREIGN KEY ("priority_id") REFERENCES "fe_rv"."tbltaskpriorities_eoc" ("priority_id"); END IF; END $$;
DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_rel_tbl_tasks_status_id') THEN ALTER TABLE "fe_rv"."tbltasks_eoc" ADD CONSTRAINT "fk_rel_tbl_tasks_status_id" FOREIGN KEY ("status_id") REFERENCES "fe_rv"."tbltaskstatuses_eoc" ("status_id"); END IF; END $$;

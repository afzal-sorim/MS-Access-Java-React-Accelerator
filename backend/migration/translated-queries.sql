-- Access queries translated to PostgreSQL (generated).

-- qryActivePeople  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_active_people" AS
SELECT "person_id", "first_name" || ' ' || "last_name" AS "full_name", "job_title", "hire_date" FROM "tblpeople" WHERE "is_active" = TRUE ORDER BY "last_name", "first_name";

-- qryAddressBook  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_address_book" AS
SELECT "p"."person_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "e"."email_address", "ph"."phone_number", "a"."address_line1", "c"."city_name", "s"."state_name" FROM (((("tblpeople" AS "p" LEFT JOIN "tblemails" AS "e" ON "p"."person_id" = "e"."person_id") LEFT JOIN "tblphonenumbers" AS "ph" ON "p"."person_id" = "ph"."person_id") LEFT JOIN "tbladdresses" AS "a" ON "p"."person_id" = "a"."person_id") LEFT JOIN "tblcities" AS "c" ON "a"."city_id" = "c"."city_id") LEFT JOIN "tblstates" AS "s" ON "a"."state_id" = "s"."state_id" WHERE ("e"."is_primary" = TRUE OR "e"."email_id" IS NULL) AND ("ph"."is_primary" = TRUE OR "ph"."phone_id" IS NULL) AND ("a"."is_primary" = TRUE OR "a"."address_id" IS NULL);

-- qryAuditRecent  [SELECT]  confidence=0.95
CREATE OR REPLACE VIEW "qry_audit_recent" AS
SELECT * FROM "tblauditlog" ORDER BY "change_date" DESC, "audit_id" DESC LIMIT 100;

-- qryBirthdaysThisMonth  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_birthdays_this_month" AS
SELECT "person_id", "first_name" || ' ' || "last_name" AS "full_name", "date_of_birth", "job_title" FROM "tblpeople" WHERE "is_active" = TRUE AND "date_of_birth" IS NOT NULL AND EXTRACT(MONTH FROM "date_of_birth") = EXTRACT(MONTH FROM CURRENT_DATE) ORDER BY EXTRACT(DAY FROM "date_of_birth");

-- qryEmploymentHistoryFull  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_employment_history_full" AS
SELECT "eh"."employment_history_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "o"."organization_name", "d"."department_name", "pos"."position_title", "eh"."start_date", "eh"."end_date", "eh"."employment_type", "eh"."salary", "eh"."termination_reason" FROM ((("tblemploymenthistory" AS "eh" INNER JOIN "tblpeople" AS "p" ON "eh"."person_id" = "p"."person_id") LEFT JOIN "tblorganizations" AS "o" ON "eh"."organization_id" = "o"."organization_id") LEFT JOIN "tbldepartments" AS "d" ON "eh"."department_id" = "d"."department_id") LEFT JOIN "tblpositions" AS "pos" ON "eh"."position_id" = "pos"."position_id";

-- qryGroupMembership  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_group_membership" AS
SELECT "g"."group_name", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "gm"."role", "gm"."joined_date" FROM ("tblgroupmembers" AS "gm" INNER JOIN "tblgroups" AS "g" ON "gm"."group_id" = "g"."group_id") INNER JOIN "tblpeople" AS "p" ON "gm"."person_id" = "p"."person_id" ORDER BY "g"."group_name", "p"."last_name";

-- qryOpenTasks  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_open_tasks" AS
SELECT "t"."task_id", "t"."title", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "t"."due_date", "pr"."priority_name", "st"."status_name" FROM (("tbltasks" AS "t" LEFT JOIN "tblpeople" AS "p" ON "t"."person_id" = "p"."person_id") LEFT JOIN "tbltaskpriorities" AS "pr" ON "t"."priority_id" = "pr"."priority_id") LEFT JOIN "tbltaskstatuses" AS "st" ON "t"."status_id" = "st"."status_id" WHERE "st"."status_name" IN ('Open', 'In Progress') ORDER BY "t"."due_date";

-- qryOrgDirectory  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_org_directory" AS
SELECT "o"."organization_id", "o"."organization_name", "o"."industry", "o"."website", COUNT("d"."department_id") AS "department_count", "o"."is_active" FROM "tblorganizations" AS "o" LEFT JOIN "tbldepartments" AS "d" ON "o"."organization_id" = "d"."organization_id" GROUP BY "o"."organization_id", "o"."organization_name", "o"."industry", "o"."website", "o"."is_active";

-- qryOverdueTasks  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_overdue_tasks" AS
SELECT "t"."task_id", "t"."title", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "t"."due_date", "pr"."priority_name", "st"."status_name" FROM (("tbltasks" AS "t" LEFT JOIN "tblpeople" AS "p" ON "t"."person_id" = "p"."person_id") LEFT JOIN "tbltaskpriorities" AS "pr" ON "t"."priority_id" = "pr"."priority_id") LEFT JOIN "tbltaskstatuses" AS "st" ON "t"."status_id" = "st"."status_id" WHERE "t"."due_date" < CURRENT_DATE AND "st"."status_name" NOT IN ('Completed', 'Cancelled') ORDER BY "t"."due_date";

-- qryPeopleByCity  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_people_by_city" AS
SELECT "p"."person_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "c"."city_name", "s"."state_name", "co"."country_name" FROM ((("tbladdresses" AS "a" INNER JOIN "tblpeople" AS "p" ON "a"."person_id" = "p"."person_id") LEFT JOIN "tblcities" AS "c" ON "a"."city_id" = "c"."city_id") LEFT JOIN "tblstates" AS "s" ON "a"."state_id" = "s"."state_id") LEFT JOIN "tblcountries" AS "co" ON "a"."country_id" = "co"."country_id" WHERE "a"."is_primary" = TRUE;

-- qryPeopleBySkill  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_people_by_skill" AS
SELECT "s"."skill_name", "s"."skill_category", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "ps"."proficiency_level", "ps"."certified" FROM ("tblpersonskills" AS "ps" INNER JOIN "tblskills" AS "s" ON "ps"."skill_id" = "s"."skill_id") INNER JOIN "tblpeople" AS "p" ON "ps"."person_id" = "p"."person_id" ORDER BY "s"."skill_name", "p"."last_name";

-- qryPeopleCountByCity  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_people_count_by_city" AS
SELECT "c"."city_name", "s"."state_name", COUNT("p"."person_id") AS "people_count" FROM (("tbladdresses" AS "a" INNER JOIN "tblcities" AS "c" ON "a"."city_id" = "c"."city_id") LEFT JOIN "tblstates" AS "s" ON "a"."state_id" = "s"."state_id") INNER JOIN "tblpeople" AS "p" ON "a"."person_id" = "p"."person_id" WHERE "a"."is_primary" = TRUE GROUP BY "c"."city_name", "s"."state_name" ORDER BY COUNT("p"."person_id") DESC;

-- qryPeopleCountByOrg  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_people_count_by_org" AS
SELECT "o"."organization_name", COUNT("p"."person_id") AS "people_count" FROM "tblorganizations" AS "o" LEFT JOIN "tblpeople" AS "p" ON "o"."organization_id" = "p"."organization_id" GROUP BY "o"."organization_name" ORDER BY COUNT("p"."person_id") DESC;

-- qryPeopleDirectory  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_people_directory" AS
SELECT "p"."person_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "p"."job_title", "o"."organization_name", "d"."department_name", "pos"."position_title", "p"."hire_date", "p"."is_active" FROM (("tblpeople" AS "p" LEFT JOIN "tblorganizations" AS "o" ON "p"."organization_id" = "o"."organization_id") LEFT JOIN "tbldepartments" AS "d" ON "p"."department_id" = "d"."department_id") LEFT JOIN "tblpositions" AS "pos" ON "p"."position_id" = "pos"."position_id";

-- qryPersonFullContact  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_person_full_contact" AS
SELECT "p"."person_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "ec"."contact_name", "ec"."relationship", "ec"."phone_number", "ec"."email_address" FROM "tblpeople" AS "p" LEFT JOIN "tblemergencycontacts" AS "ec" ON "p"."person_id" = "ec"."person_id" ORDER BY "p"."last_name", "p"."first_name";

-- qryRecentHires  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_recent_hires" AS
SELECT "person_id", "first_name" || ' ' || "last_name" AS "full_name", "hire_date", "job_title" FROM "tblpeople" WHERE "hire_date" >= ((CURRENT_DATE)::timestamp + (-1) * INTERVAL '1 year') ORDER BY "hire_date" DESC;

-- qryRecentInteractions  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_recent_interactions" AS
SELECT "i"."interaction_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "i"."interaction_date", "i"."interaction_type", "i"."summary", "i"."follow_up_required" FROM "tblinteractions" AS "i" LEFT JOIN "tblpeople" AS "p" ON "i"."person_id" = "p"."person_id" WHERE "i"."interaction_date" >= ((CURRENT_DATE)::timestamp + (-30) * INTERVAL '1 day') ORDER BY "i"."interaction_date" DESC;

-- qrySkillPeople  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_skill_people" AS
SELECT "ps"."person_skill_id", "ps"."skill_id", "p"."person_id", "p"."last_name" || ', ' || "p"."first_name" AS "full_name", "ps"."proficiency_level", "ps"."years_experience", "ps"."certified" FROM "tblpersonskills" AS "ps" INNER JOIN "tblpeople" AS "p" ON "ps"."person_id" = "p"."person_id";

-- qryTasksWithDetails  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_tasks_with_details" AS
SELECT "t"."task_id", "t"."title", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "t"."due_date", "pr"."priority_name", "st"."status_name", "u"."full_name" AS "assigned_to" FROM ((("tbltasks" AS "t" LEFT JOIN "tblpeople" AS "p" ON "t"."person_id" = "p"."person_id") LEFT JOIN "tbltaskpriorities" AS "pr" ON "t"."priority_id" = "pr"."priority_id") LEFT JOIN "tbltaskstatuses" AS "st" ON "t"."status_id" = "st"."status_id") LEFT JOIN "tblusers" AS "u" ON "t"."assigned_to" = "u"."user_id";

-- qryUpcomingAppointments  [SELECT]  confidence=1.0
CREATE OR REPLACE VIEW "qry_upcoming_appointments" AS
SELECT "a"."appointment_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "a"."title", "a"."location", "a"."start_date_time", "a"."end_date_time" FROM "tblappointments" AS "a" LEFT JOIN "tblpeople" AS "p" ON "a"."person_id" = "p"."person_id" WHERE "a"."start_date_time" BETWEEN CURRENT_TIMESTAMP AND ((CURRENT_TIMESTAMP)::timestamp + (14) * INTERVAL '1 day') ORDER BY "a"."start_date_time";

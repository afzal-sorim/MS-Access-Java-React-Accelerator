package com.generated.app.controller;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

/** Translated Access SELECT queries (read-only). */
@RestController
@RequestMapping("/api/queries")
public class AccessQueryController {

    private final JdbcTemplate jdbc;

    public AccessQueryController(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    /** Access query qryActivePeople. Also available as view qry_active_people. */
    @GetMapping("/qry-active-people")
    public List<Map<String, Object>> qryActivePeople() {
        return jdbc.queryForList("""
            SELECT "person_id", "first_name" || ' ' || "last_name" AS "full_name", "job_title", "hire_date" FROM "fe_rv"."tblpeople_eoc" WHERE "is_active" = TRUE ORDER BY "last_name", "first_name"
            """);
    }
    /** Access query qryAddressBook. Also available as view qry_address_book. */
    @GetMapping("/qry-address-book")
    public List<Map<String, Object>> qryAddressBook() {
        return jdbc.queryForList("""
            SELECT "p"."person_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "e"."email_address", "ph"."phone_number", "a"."address_line1", "c"."city_name", "s"."state_name" FROM (((("fe_rv"."tblpeople_eoc" AS "p" LEFT JOIN "fe_rv"."tblemails_eoc" AS "e" ON "p"."person_id" = "e"."person_id") LEFT JOIN "fe_rv"."tblphonenumbers_eoc" AS "ph" ON "p"."person_id" = "ph"."person_id") LEFT JOIN "fe_rv"."tbladdresses_eoc" AS "a" ON "p"."person_id" = "a"."person_id") LEFT JOIN "fe_rv"."tblcities_eoc" AS "c" ON "a"."city_id" = "c"."city_id") LEFT JOIN "fe_rv"."tblstates_eoc" AS "s" ON "a"."state_id" = "s"."state_id" WHERE ("e"."is_primary" = TRUE OR "e"."email_id" IS NULL) AND ("ph"."is_primary" = TRUE OR "ph"."phone_id" IS NULL) AND ("a"."is_primary" = TRUE OR "a"."address_id" IS NULL)
            """);
    }
    /** Access query qryAuditRecent. Also available as view qry_audit_recent. */
    @GetMapping("/qry-audit-recent")
    public List<Map<String, Object>> qryAuditRecent() {
        return jdbc.queryForList("""
            SELECT * FROM "fe_rv"."tblauditlog_eoc" ORDER BY "change_date" DESC, "audit_id" DESC LIMIT 100
            """);
    }
    /** Access query qryBirthdaysThisMonth. Also available as view qry_birthdays_this_month. */
    @GetMapping("/qry-birthdays-this-month")
    public List<Map<String, Object>> qryBirthdaysThisMonth() {
        return jdbc.queryForList("""
            SELECT "person_id", "first_name" || ' ' || "last_name" AS "full_name", "date_of_birth", "job_title" FROM "fe_rv"."tblpeople_eoc" WHERE "is_active" = TRUE AND "date_of_birth" IS NOT NULL AND EXTRACT(MONTH FROM "date_of_birth") = EXTRACT(MONTH FROM CURRENT_DATE) ORDER BY EXTRACT(DAY FROM "date_of_birth")
            """);
    }
    /** Access query qryEmploymentHistoryFull. Also available as view qry_employment_history_full. */
    @GetMapping("/qry-employment-history-full")
    public List<Map<String, Object>> qryEmploymentHistoryFull() {
        return jdbc.queryForList("""
            SELECT "eh"."employment_history_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "o"."organization_name", "d"."department_name", "pos"."position_title", "eh"."start_date", "eh"."end_date", "eh"."employment_type", "eh"."salary", "eh"."termination_reason" FROM ((("fe_rv"."tblemploymenthistory_eoc" AS "eh" INNER JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "eh"."person_id" = "p"."person_id") LEFT JOIN "fe_rv"."tblorganizations_eoc" AS "o" ON "eh"."organization_id" = "o"."organization_id") LEFT JOIN "fe_rv"."tbldepartments_eoc" AS "d" ON "eh"."department_id" = "d"."department_id") LEFT JOIN "fe_rv"."tblpositions_eoc" AS "pos" ON "eh"."position_id" = "pos"."position_id"
            """);
    }
    /** Access query qryGroupMembership. Also available as view qry_group_membership. */
    @GetMapping("/qry-group-membership")
    public List<Map<String, Object>> qryGroupMembership() {
        return jdbc.queryForList("""
            SELECT "g"."group_name", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "gm"."role", "gm"."joined_date" FROM ("fe_rv"."tblgroupmembers_eoc" AS "gm" INNER JOIN "fe_rv"."tblgroups_eoc" AS "g" ON "gm"."group_id" = "g"."group_id") INNER JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "gm"."person_id" = "p"."person_id" ORDER BY "g"."group_name", "p"."last_name"
            """);
    }
    /** Access query qryOpenTasks. Also available as view qry_open_tasks. */
    @GetMapping("/qry-open-tasks")
    public List<Map<String, Object>> qryOpenTasks() {
        return jdbc.queryForList("""
            SELECT "t"."task_id", "t"."title", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "t"."due_date", "pr"."priority_name", "st"."status_name" FROM (("fe_rv"."tbltasks_eoc" AS "t" LEFT JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "t"."person_id" = "p"."person_id") LEFT JOIN "fe_rv"."tbltaskpriorities_eoc" AS "pr" ON "t"."priority_id" = "pr"."priority_id") LEFT JOIN "fe_rv"."tbltaskstatuses_eoc" AS "st" ON "t"."status_id" = "st"."status_id" WHERE "st"."status_name" IN ('Open', 'In Progress') ORDER BY "t"."due_date"
            """);
    }
    /** Access query qryOrgDirectory. Also available as view qry_org_directory. */
    @GetMapping("/qry-org-directory")
    public List<Map<String, Object>> qryOrgDirectory() {
        return jdbc.queryForList("""
            SELECT "o"."organization_id", "o"."organization_name", "o"."industry", "o"."website", COUNT("d"."department_id") AS "department_count", "o"."is_active" FROM "fe_rv"."tblorganizations_eoc" AS "o" LEFT JOIN "fe_rv"."tbldepartments_eoc" AS "d" ON "o"."organization_id" = "d"."organization_id" GROUP BY "o"."organization_id", "o"."organization_name", "o"."industry", "o"."website", "o"."is_active"
            """);
    }
    /** Access query qryOverdueTasks. Also available as view qry_overdue_tasks. */
    @GetMapping("/qry-overdue-tasks")
    public List<Map<String, Object>> qryOverdueTasks() {
        return jdbc.queryForList("""
            SELECT "t"."task_id", "t"."title", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "t"."due_date", "pr"."priority_name", "st"."status_name" FROM (("fe_rv"."tbltasks_eoc" AS "t" LEFT JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "t"."person_id" = "p"."person_id") LEFT JOIN "fe_rv"."tbltaskpriorities_eoc" AS "pr" ON "t"."priority_id" = "pr"."priority_id") LEFT JOIN "fe_rv"."tbltaskstatuses_eoc" AS "st" ON "t"."status_id" = "st"."status_id" WHERE "t"."due_date" < CURRENT_DATE AND "st"."status_name" NOT IN ('Completed', 'Cancelled') ORDER BY "t"."due_date"
            """);
    }
    /** Access query qryPeopleByCity. Also available as view qry_people_by_city. */
    @GetMapping("/qry-people-by-city")
    public List<Map<String, Object>> qryPeopleByCity() {
        return jdbc.queryForList("""
            SELECT "p"."person_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "c"."city_name", "s"."state_name", "co"."country_name" FROM ((("fe_rv"."tbladdresses_eoc" AS "a" INNER JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "a"."person_id" = "p"."person_id") LEFT JOIN "fe_rv"."tblcities_eoc" AS "c" ON "a"."city_id" = "c"."city_id") LEFT JOIN "fe_rv"."tblstates_eoc" AS "s" ON "a"."state_id" = "s"."state_id") LEFT JOIN "fe_rv"."tblcountries_eoc" AS "co" ON "a"."country_id" = "co"."country_id" WHERE "a"."is_primary" = TRUE
            """);
    }
    /** Access query qryPeopleBySkill. Also available as view qry_people_by_skill. */
    @GetMapping("/qry-people-by-skill")
    public List<Map<String, Object>> qryPeopleBySkill() {
        return jdbc.queryForList("""
            SELECT "s"."skill_name", "s"."skill_category", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "ps"."proficiency_level", "ps"."certified" FROM ("fe_rv"."tblpersonskills_eoc" AS "ps" INNER JOIN "fe_rv"."tblskills_eoc" AS "s" ON "ps"."skill_id" = "s"."skill_id") INNER JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "ps"."person_id" = "p"."person_id" ORDER BY "s"."skill_name", "p"."last_name"
            """);
    }
    /** Access query qryPeopleCountByCity. Also available as view qry_people_count_by_city. */
    @GetMapping("/qry-people-count-by-city")
    public List<Map<String, Object>> qryPeopleCountByCity() {
        return jdbc.queryForList("""
            SELECT "c"."city_name", "s"."state_name", COUNT("p"."person_id") AS "people_count" FROM (("fe_rv"."tbladdresses_eoc" AS "a" INNER JOIN "fe_rv"."tblcities_eoc" AS "c" ON "a"."city_id" = "c"."city_id") LEFT JOIN "fe_rv"."tblstates_eoc" AS "s" ON "a"."state_id" = "s"."state_id") INNER JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "a"."person_id" = "p"."person_id" WHERE "a"."is_primary" = TRUE GROUP BY "c"."city_name", "s"."state_name" ORDER BY COUNT("p"."person_id") DESC
            """);
    }
    /** Access query qryPeopleCountByOrg. Also available as view qry_people_count_by_org. */
    @GetMapping("/qry-people-count-by-org")
    public List<Map<String, Object>> qryPeopleCountByOrg() {
        return jdbc.queryForList("""
            SELECT "o"."organization_name", COUNT("p"."person_id") AS "people_count" FROM "fe_rv"."tblorganizations_eoc" AS "o" LEFT JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "o"."organization_id" = "p"."organization_id" GROUP BY "o"."organization_name" ORDER BY COUNT("p"."person_id") DESC
            """);
    }
    /** Access query qryPeopleDirectory. Also available as view qry_people_directory. */
    @GetMapping("/qry-people-directory")
    public List<Map<String, Object>> qryPeopleDirectory() {
        return jdbc.queryForList("""
            SELECT "p"."person_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "p"."job_title", "o"."organization_name", "d"."department_name", "pos"."position_title", "p"."hire_date", "p"."is_active" FROM (("fe_rv"."tblpeople_eoc" AS "p" LEFT JOIN "fe_rv"."tblorganizations_eoc" AS "o" ON "p"."organization_id" = "o"."organization_id") LEFT JOIN "fe_rv"."tbldepartments_eoc" AS "d" ON "p"."department_id" = "d"."department_id") LEFT JOIN "fe_rv"."tblpositions_eoc" AS "pos" ON "p"."position_id" = "pos"."position_id"
            """);
    }
    /** Access query qryPersonFullContact. Also available as view qry_person_full_contact. */
    @GetMapping("/qry-person-full-contact")
    public List<Map<String, Object>> qryPersonFullContact() {
        return jdbc.queryForList("""
            SELECT "p"."person_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "ec"."contact_name", "ec"."relationship", "ec"."phone_number", "ec"."email_address" FROM "fe_rv"."tblpeople_eoc" AS "p" LEFT JOIN "fe_rv"."tblemergencycontacts_eoc" AS "ec" ON "p"."person_id" = "ec"."person_id" ORDER BY "p"."last_name", "p"."first_name"
            """);
    }
    /** Access query qryRecentHires. Also available as view qry_recent_hires. */
    @GetMapping("/qry-recent-hires")
    public List<Map<String, Object>> qryRecentHires() {
        return jdbc.queryForList("""
            SELECT "person_id", "first_name" || ' ' || "last_name" AS "full_name", "hire_date", "job_title" FROM "fe_rv"."tblpeople_eoc" WHERE "hire_date" >= ((CURRENT_DATE)::timestamp + (-1) * INTERVAL '1 year') ORDER BY "hire_date" DESC
            """);
    }
    /** Access query qryRecentInteractions. Also available as view qry_recent_interactions. */
    @GetMapping("/qry-recent-interactions")
    public List<Map<String, Object>> qryRecentInteractions() {
        return jdbc.queryForList("""
            SELECT "i"."interaction_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "i"."interaction_date", "i"."interaction_type", "i"."summary", "i"."follow_up_required" FROM "fe_rv"."tblinteractions_eoc" AS "i" LEFT JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "i"."person_id" = "p"."person_id" WHERE "i"."interaction_date" >= ((CURRENT_DATE)::timestamp + (-30) * INTERVAL '1 day') ORDER BY "i"."interaction_date" DESC
            """);
    }
    /** Access query qrySkillPeople. Also available as view qry_skill_people. */
    @GetMapping("/qry-skill-people")
    public List<Map<String, Object>> qrySkillPeople() {
        return jdbc.queryForList("""
            SELECT "ps"."person_skill_id", "ps"."skill_id", "p"."person_id", "p"."last_name" || ', ' || "p"."first_name" AS "full_name", "ps"."proficiency_level", "ps"."years_experience", "ps"."certified" FROM "fe_rv"."tblpersonskills_eoc" AS "ps" INNER JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "ps"."person_id" = "p"."person_id"
            """);
    }
    /** Access query qryTasksWithDetails. Also available as view qry_tasks_with_details. */
    @GetMapping("/qry-tasks-with-details")
    public List<Map<String, Object>> qryTasksWithDetails() {
        return jdbc.queryForList("""
            SELECT "t"."task_id", "t"."title", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "t"."due_date", "pr"."priority_name", "st"."status_name", "u"."full_name" AS "assigned_to" FROM ((("fe_rv"."tbltasks_eoc" AS "t" LEFT JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "t"."person_id" = "p"."person_id") LEFT JOIN "fe_rv"."tbltaskpriorities_eoc" AS "pr" ON "t"."priority_id" = "pr"."priority_id") LEFT JOIN "fe_rv"."tbltaskstatuses_eoc" AS "st" ON "t"."status_id" = "st"."status_id") LEFT JOIN "fe_rv"."tblusers_eoc" AS "u" ON "t"."assigned_to" = "u"."user_id"
            """);
    }
    /** Access query qryUpcomingAppointments. Also available as view qry_upcoming_appointments. */
    @GetMapping("/qry-upcoming-appointments")
    public List<Map<String, Object>> qryUpcomingAppointments() {
        return jdbc.queryForList("""
            SELECT "a"."appointment_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "a"."title", "a"."location", "a"."start_date_time", "a"."end_date_time" FROM "fe_rv"."tblappointments_eoc" AS "a" LEFT JOIN "fe_rv"."tblpeople_eoc" AS "p" ON "a"."person_id" = "p"."person_id" WHERE "a"."start_date_time" BETWEEN CURRENT_TIMESTAMP AND ((CURRENT_TIMESTAMP)::timestamp + (14) * INTERVAL '1 day') ORDER BY "a"."start_date_time"
            """);
    }
}

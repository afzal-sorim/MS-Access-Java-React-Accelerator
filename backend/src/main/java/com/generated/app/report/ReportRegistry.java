package com.generated.app.report;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

/**
 * Generated catalogue of converted Access reports (10 registered).
 *
 * <p>Every SQL string here was produced by the converter's deterministic
 * Access-SQL translator. Request values reach the database only as bound
 * parameters.
 */
public final class ReportRegistry {

    private static final Map<String, ReportDefinition> BY_ENDPOINT = new LinkedHashMap<>();

    private ReportRegistry() {
    }

    static {
        register(new ReportDefinition(
                "rptBirthdaysThisMonth",
                "People Manager - Birthdays This Month",
                "birthdays-this-month",
                """
                SELECT "person_id", "first_name" || ' ' || "last_name" AS "full_name", "date_of_birth", "job_title" FROM "tblpeople" WHERE "is_active" = TRUE AND "date_of_birth" IS NOT NULL AND EXTRACT(MONTH FROM "date_of_birth") = EXTRACT(MONTH FROM CURRENT_DATE) ORDER BY EXTRACT(DAY FROM "date_of_birth")
""",
                List.of(
                        new ReportDefinition.Column("full_name", "Full Name", "TEXT", "left"),
                        new ReportDefinition.Column("date_of_birth", "Date Of Birth", "DATE", "center"),
                        new ReportDefinition.Column("job_title", "Job Title", "TEXT", "left")),
                List.of(),
                List.of(),
                List.of(),
                "SUPPORTED",
                List.of(
                        "control txtPrintDate shows a calculated expression (=Date()) — not rendered as a column",
                        "control txtPageNumbers shows a calculated expression (=\"Page \" & [Page] & \" of \" & [Pages]) — not rendered as a column",
                        "control Text9 shows a calculated expression (=Count(*)) — not rendered as a column",
                        "summary expression =Count(*) is not a simple aggregate — no total generated")));

        register(new ReportDefinition(
                "rptSkillsReport",
                "People Manager - Skills Report",
                "skills-report",
                """
                SELECT "s"."skill_name", "s"."skill_category", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "ps"."proficiency_level", "ps"."certified" FROM ("tblpersonskills" AS "ps" INNER JOIN "tblskills" AS "s" ON "ps"."skill_id" = "s"."skill_id") INNER JOIN "tblpeople" AS "p" ON "ps"."person_id" = "p"."person_id" ORDER BY "s"."skill_name", "p"."last_name"
""",
                List.of(
                        new ReportDefinition.Column("skill_name", "Skill Name", "TEXT", "left"),
                        new ReportDefinition.Column("skill_category", "Skill Category", "TEXT", "left"),
                        new ReportDefinition.Column("full_name", "Full Name", "TEXT", "left"),
                        new ReportDefinition.Column("proficiency_level", "Proficiency Level", "TEXT", "left"),
                        new ReportDefinition.Column("certified", "Certified", "BOOLEAN", "center")),
                List.of(),
                List.of(),
                List.of(),
                "SUPPORTED",
                List.of(
                        "control txtPrintDate shows a calculated expression (=Date()) — not rendered as a column",
                        "control txtPageNumbers shows a calculated expression (=\"Page \" & [Page] & \" of \" & [Pages]) — not rendered as a column",
                        "control Text13 shows a calculated expression (=Count(*)) — not rendered as a column",
                        "summary expression =Count(*) is not a simple aggregate — no total generated")));

        register(new ReportDefinition(
                "rptAddressBook",
                "People Manager - Address Book",
                "address-book",
                """
                SELECT "p"."person_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "e"."email_address", "ph"."phone_number", "a"."address_line1", "c"."city_name", "s"."state_name" FROM (((("tblpeople" AS "p" LEFT JOIN "tblemails" AS "e" ON "p"."person_id" = "e"."person_id") LEFT JOIN "tblphonenumbers" AS "ph" ON "p"."person_id" = "ph"."person_id") LEFT JOIN "tbladdresses" AS "a" ON "p"."person_id" = "a"."person_id") LEFT JOIN "tblcities" AS "c" ON "a"."city_id" = "c"."city_id") LEFT JOIN "tblstates" AS "s" ON "a"."state_id" = "s"."state_id" WHERE ("e"."is_primary" = TRUE OR "e"."email_id" IS NULL) AND ("ph"."is_primary" = TRUE OR "ph"."phone_id" IS NULL) AND ("a"."is_primary" = TRUE OR "a"."address_id" IS NULL)
""",
                List.of(
                        new ReportDefinition.Column("full_name", "Full Name", "TEXT", "left"),
                        new ReportDefinition.Column("email_address", "Email Address", "TEXT", "left"),
                        new ReportDefinition.Column("phone_number", "Phone Number", "TEXT", "left"),
                        new ReportDefinition.Column("city_name", "City Name", "TEXT", "left"),
                        new ReportDefinition.Column("state_name", "State Name", "TEXT", "left")),
                List.of(),
                List.of(),
                List.of(),
                "SUPPORTED",
                List.of(
                        "control txtPrintDate shows a calculated expression (=Date()) — not rendered as a column",
                        "control txtPageNumbers shows a calculated expression (=\"Page \" & [Page] & \" of \" & [Pages]) — not rendered as a column",
                        "control Text13 shows a calculated expression (=Count(*)) — not rendered as a column",
                        "summary expression =Count(*) is not a simple aggregate — no total generated")));

        register(new ReportDefinition(
                "rptPeopleDirectory",
                "People Manager - People Directory",
                "people-directory",
                """
                SELECT "p"."person_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "p"."job_title", "o"."organization_name", "d"."department_name", "pos"."position_title", "p"."hire_date", "p"."is_active" FROM (("tblpeople" AS "p" LEFT JOIN "tblorganizations" AS "o" ON "p"."organization_id" = "o"."organization_id") LEFT JOIN "tbldepartments" AS "d" ON "p"."department_id" = "d"."department_id") LEFT JOIN "tblpositions" AS "pos" ON "p"."position_id" = "pos"."position_id"
""",
                List.of(
                        new ReportDefinition.Column("full_name", "Full Name", "TEXT", "left"),
                        new ReportDefinition.Column("job_title", "Job Title", "TEXT", "left"),
                        new ReportDefinition.Column("organization_name", "Organization Name", "TEXT", "left"),
                        new ReportDefinition.Column("department_name", "Department Name", "TEXT", "left"),
                        new ReportDefinition.Column("hire_date", "Hire Date", "DATE", "center"),
                        new ReportDefinition.Column("is_active", "Is Active", "BOOLEAN", "center")),
                List.of(),
                List.of(),
                List.of(),
                "SUPPORTED",
                List.of(
                        "control txtPrintDate shows a calculated expression (=Date()) — not rendered as a column",
                        "control txtPageNumbers shows a calculated expression (=\"Page \" & [Page] & \" of \" & [Pages]) — not rendered as a column",
                        "control Text15 shows a calculated expression (=Count(*)) — not rendered as a column",
                        "summary expression =Count(*) is not a simple aggregate — no total generated")));

        register(new ReportDefinition(
                "rptEmploymentHistory",
                "People Manager - Employment History",
                "employment-history",
                """
                SELECT "eh"."employment_history_id", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "o"."organization_name", "d"."department_name", "pos"."position_title", "eh"."start_date", "eh"."end_date", "eh"."employment_type", "eh"."salary", "eh"."termination_reason" FROM ((("tblemploymenthistory" AS "eh" INNER JOIN "tblpeople" AS "p" ON "eh"."person_id" = "p"."person_id") LEFT JOIN "tblorganizations" AS "o" ON "eh"."organization_id" = "o"."organization_id") LEFT JOIN "tbldepartments" AS "d" ON "eh"."department_id" = "d"."department_id") LEFT JOIN "tblpositions" AS "pos" ON "eh"."position_id" = "pos"."position_id"
""",
                List.of(
                        new ReportDefinition.Column("full_name", "Full Name", "TEXT", "left"),
                        new ReportDefinition.Column("organization_name", "Organization Name", "TEXT", "left"),
                        new ReportDefinition.Column("department_name", "Department Name", "TEXT", "left"),
                        new ReportDefinition.Column("position_title", "Position Title", "TEXT", "left"),
                        new ReportDefinition.Column("start_date", "Start Date", "DATE", "center"),
                        new ReportDefinition.Column("end_date", "End Date", "DATE", "center"),
                        new ReportDefinition.Column("salary", "Salary", "CURRENCY", "right")),
                List.of(),
                List.of(),
                List.of(),
                "SUPPORTED",
                List.of(
                        "control txtPrintDate shows a calculated expression (=Date()) — not rendered as a column",
                        "control txtPageNumbers shows a calculated expression (=\"Page \" & [Page] & \" of \" & [Pages]) — not rendered as a column",
                        "control Text17 shows a calculated expression (=Count(*)) — not rendered as a column",
                        "summary expression =Count(*) is not a simple aggregate — no total generated")));

        register(new ReportDefinition(
                "rptTasksOpen",
                "People Manager - Open Tasks",
                "tasks-open",
                """
                SELECT "t"."task_id", "t"."title", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "t"."due_date", "pr"."priority_name", "st"."status_name" FROM (("tbltasks" AS "t" LEFT JOIN "tblpeople" AS "p" ON "t"."person_id" = "p"."person_id") LEFT JOIN "tbltaskpriorities" AS "pr" ON "t"."priority_id" = "pr"."priority_id") LEFT JOIN "tbltaskstatuses" AS "st" ON "t"."status_id" = "st"."status_id" WHERE "st"."status_name" IN ('Open', 'In Progress') ORDER BY "t"."due_date"
""",
                List.of(
                        new ReportDefinition.Column("title", "Title", "TEXT", "left"),
                        new ReportDefinition.Column("full_name", "Full Name", "TEXT", "left"),
                        new ReportDefinition.Column("due_date", "Due Date", "DATE", "center"),
                        new ReportDefinition.Column("priority_name", "Priority Name", "TEXT", "left"),
                        new ReportDefinition.Column("status_name", "Status Name", "TEXT", "left")),
                List.of(),
                List.of(),
                List.of(),
                "SUPPORTED",
                List.of(
                        "control txtPrintDate shows a calculated expression (=Date()) — not rendered as a column",
                        "control txtPageNumbers shows a calculated expression (=\"Page \" & [Page] & \" of \" & [Pages]) — not rendered as a column",
                        "control Text13 shows a calculated expression (=Count(*)) — not rendered as a column",
                        "summary expression =Count(*) is not a simple aggregate — no total generated")));

        register(new ReportDefinition(
                "rptTasksOverdue",
                "People Manager - Overdue Tasks",
                "tasks-overdue",
                """
                SELECT "t"."task_id", "t"."title", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "t"."due_date", "pr"."priority_name", "st"."status_name" FROM (("tbltasks" AS "t" LEFT JOIN "tblpeople" AS "p" ON "t"."person_id" = "p"."person_id") LEFT JOIN "tbltaskpriorities" AS "pr" ON "t"."priority_id" = "pr"."priority_id") LEFT JOIN "tbltaskstatuses" AS "st" ON "t"."status_id" = "st"."status_id" WHERE "t"."due_date" < CURRENT_DATE AND "st"."status_name" NOT IN ('Completed', 'Cancelled') ORDER BY "t"."due_date"
""",
                List.of(
                        new ReportDefinition.Column("title", "Title", "TEXT", "left"),
                        new ReportDefinition.Column("full_name", "Full Name", "TEXT", "left"),
                        new ReportDefinition.Column("due_date", "Due Date", "DATE", "center"),
                        new ReportDefinition.Column("priority_name", "Priority Name", "TEXT", "left"),
                        new ReportDefinition.Column("status_name", "Status Name", "TEXT", "left")),
                List.of(),
                List.of(),
                List.of(),
                "SUPPORTED",
                List.of(
                        "control txtPrintDate shows a calculated expression (=Date()) — not rendered as a column",
                        "control txtPageNumbers shows a calculated expression (=\"Page \" & [Page] & \" of \" & [Pages]) — not rendered as a column",
                        "control Text13 shows a calculated expression (=Count(*)) — not rendered as a column",
                        "summary expression =Count(*) is not a simple aggregate — no total generated")));

        register(new ReportDefinition(
                "rptGroupMembership",
                "People Manager - Group Membership",
                "group-membership",
                """
                SELECT "g"."group_name", "p"."first_name" || ' ' || "p"."last_name" AS "full_name", "gm"."role", "gm"."joined_date" FROM ("tblgroupmembers" AS "gm" INNER JOIN "tblgroups" AS "g" ON "gm"."group_id" = "g"."group_id") INNER JOIN "tblpeople" AS "p" ON "gm"."person_id" = "p"."person_id" ORDER BY "g"."group_name", "p"."last_name"
""",
                List.of(
                        new ReportDefinition.Column("group_name", "Group Name", "TEXT", "left"),
                        new ReportDefinition.Column("full_name", "Full Name", "TEXT", "left"),
                        new ReportDefinition.Column("role", "Role", "TEXT", "left"),
                        new ReportDefinition.Column("joined_date", "Joined Date", "DATE", "center")),
                List.of(),
                List.of(),
                List.of(),
                "SUPPORTED",
                List.of(
                        "control txtPrintDate shows a calculated expression (=Date()) — not rendered as a column",
                        "control txtPageNumbers shows a calculated expression (=\"Page \" & [Page] & \" of \" & [Pages]) — not rendered as a column",
                        "control Text11 shows a calculated expression (=Count(*)) — not rendered as a column",
                        "summary expression =Count(*) is not a simple aggregate — no total generated")));

        register(new ReportDefinition(
                "rptPeopleCountByCity",
                "People Manager - People Count by City",
                "people-count-by-city",
                """
                SELECT "c"."city_name", "s"."state_name", COUNT("p"."person_id") AS "people_count" FROM (("tbladdresses" AS "a" INNER JOIN "tblcities" AS "c" ON "a"."city_id" = "c"."city_id") LEFT JOIN "tblstates" AS "s" ON "a"."state_id" = "s"."state_id") INNER JOIN "tblpeople" AS "p" ON "a"."person_id" = "p"."person_id" WHERE "a"."is_primary" = TRUE GROUP BY "c"."city_name", "s"."state_name" ORDER BY COUNT("p"."person_id") DESC
""",
                List.of(
                        new ReportDefinition.Column("city_name", "City Name", "TEXT", "left"),
                        new ReportDefinition.Column("state_name", "State Name", "TEXT", "left"),
                        new ReportDefinition.Column("people_count", "People Count", "NUMBER", "right")),
                List.of(),
                List.of(),
                List.of(),
                "SUPPORTED",
                List.of(
                        "control txtPrintDate shows a calculated expression (=Date()) — not rendered as a column",
                        "control txtPageNumbers shows a calculated expression (=\"Page \" & [Page] & \" of \" & [Pages]) — not rendered as a column",
                        "control Text9 shows a calculated expression (=Count(*)) — not rendered as a column",
                        "summary expression =Count(*) is not a simple aggregate — no total generated")));

        register(new ReportDefinition(
                "rptPeopleCountByOrg",
                "People Manager - Headcount by Organization",
                "people-count-by-org",
                """
                SELECT "o"."organization_name", COUNT("p"."person_id") AS "people_count" FROM "tblorganizations" AS "o" LEFT JOIN "tblpeople" AS "p" ON "o"."organization_id" = "p"."organization_id" GROUP BY "o"."organization_name" ORDER BY COUNT("p"."person_id") DESC
""",
                List.of(
                        new ReportDefinition.Column("organization_name", "Organization Name", "TEXT", "left"),
                        new ReportDefinition.Column("people_count", "People Count", "NUMBER", "right")),
                List.of(),
                List.of(),
                List.of(),
                "SUPPORTED",
                List.of(
                        "control txtPrintDate shows a calculated expression (=Date()) — not rendered as a column",
                        "control txtPageNumbers shows a calculated expression (=\"Page \" & [Page] & \" of \" & [Pages]) — not rendered as a column",
                        "control Text7 shows a calculated expression (=Count(*)) — not rendered as a column",
                        "summary expression =Count(*) is not a simple aggregate — no total generated")));

    }

    private static void register(ReportDefinition definition) {
        BY_ENDPOINT.put(definition.endpoint(), definition);
    }

    /** All reports, in the order they appeared in the Access application. */
    public static List<ReportDefinition> all() {
        return List.copyOf(BY_ENDPOINT.values());
    }

    /** Look up a report by its URL slug. */
    public static Optional<ReportDefinition> find(String endpoint) {
        return Optional.ofNullable(BY_ENDPOINT.get(endpoint));
    }

    /*
     * Reports the converter could NOT translate. They are listed here
     * so the gap is visible in the generated source (spec section 61:
     * never silently fake behavior). See migration-report/reports.json.
     *
     *   rptRecentInteractions (qryRecentInteractions)
     *       - DateAdd() semantics differ from PostgreSQL — needs explicit review
     *   rptUpcomingAppointments (qryUpcomingAppointments)
     *       - DateAdd() semantics differ from PostgreSQL — needs explicit review
     */
}

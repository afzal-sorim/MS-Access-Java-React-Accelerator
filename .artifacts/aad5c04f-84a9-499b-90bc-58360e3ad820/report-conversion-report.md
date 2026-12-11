# Report Conversion Report

## 1. Overview
Microsoft Access reports were converted into standalone Angular report viewer components (`src/app/features/reports/*.report.component.ts`) with PDF and CSV export routes.

## 2. Inventory of Converted Reports
1. `rptPeopleDirectory` -> `src/app/features/reports/rptpeopledirectory.report.component.ts`
2. `rptAddressBook` -> `src/app/features/reports/rptaddressbook.report.component.ts`
3. `rptSkillsReport` -> `src/app/features/reports/rptskillsreport.report.component.ts`
4. `rptBirthdaysThisMonth` -> `src/app/features/reports/rptbirthdaysthismonth.report.component.ts`
5. `rptTasksOverdue` -> `src/app/features/reports/rpttasksoverdue.report.component.ts`
6. `rptUpcomingAppointments` -> `src/app/features/reports/rptupcomingappointments.report.component.ts`
7. `rptTasksOpen` -> `src/app/features/reports/rpttasksopen.report.component.ts`
8. `rptRecentInteractions` -> `src/app/features/reports/rptrecentinteractions.report.component.ts`
9. `rptEmploymentHistory` -> `src/app/features/reports/rptemploymenthistory.report.component.ts`
10. `rptGroupMembership` -> `src/app/features/reports/rptgroupmembership.report.component.ts`
11. `rptPeopleCountByCity` -> `src/app/features/reports/rptpeoplecountbycity.report.component.ts`
12. `rptPeopleCountByOrg` -> `src/app/features/reports/rptpeoplecountbyorg.report.component.ts`

## 3. Export Capabilities
- **PDF Export**: Route `/api/reports/{name}?format=pdf`
- **CSV Export**: Route `/api/reports/{name}?format=csv`

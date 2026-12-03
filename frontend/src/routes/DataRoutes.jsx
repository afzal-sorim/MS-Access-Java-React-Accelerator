import React from 'react';
import { Route, Navigate } from 'react-router-dom';
import DataHomePage from '../pages/tables/DataHomePage';
import TblAddressesTablePage from '../pages/tables/TblAddressesTablePage';
import TblAddressTypesTablePage from '../pages/tables/TblAddressTypesTablePage';
import TblAppointmentsTablePage from '../pages/tables/TblAppointmentsTablePage';
import TblAuditLogTablePage from '../pages/tables/TblAuditLogTablePage';
import TblCitiesTablePage from '../pages/tables/TblCitiesTablePage';
import TblCountriesTablePage from '../pages/tables/TblCountriesTablePage';
import TblDepartmentsTablePage from '../pages/tables/TblDepartmentsTablePage';
import TblDocumentsTablePage from '../pages/tables/TblDocumentsTablePage';
import TblEmailsTablePage from '../pages/tables/TblEmailsTablePage';
import TblEmailTypesTablePage from '../pages/tables/TblEmailTypesTablePage';
import TblEmergencyContactsTablePage from '../pages/tables/TblEmergencyContactsTablePage';
import TblEmploymentHistoryTablePage from '../pages/tables/TblEmploymentHistoryTablePage';
import TblGroupMembersTablePage from '../pages/tables/TblGroupMembersTablePage';
import TblGroupsTablePage from '../pages/tables/TblGroupsTablePage';
import TblInteractionsTablePage from '../pages/tables/TblInteractionsTablePage';
import TblLanguagesTablePage from '../pages/tables/TblLanguagesTablePage';
import TblNotesTablePage from '../pages/tables/TblNotesTablePage';
import TblOrganizationsTablePage from '../pages/tables/TblOrganizationsTablePage';
import TblPeopleTablePage from '../pages/tables/TblPeopleTablePage';
import TblPersonLanguagesTablePage from '../pages/tables/TblPersonLanguagesTablePage';
import TblPersonRelationshipsTablePage from '../pages/tables/TblPersonRelationshipsTablePage';
import TblPersonSkillsTablePage from '../pages/tables/TblPersonSkillsTablePage';
import TblPhoneNumbersTablePage from '../pages/tables/TblPhoneNumbersTablePage';
import TblPhoneTypesTablePage from '../pages/tables/TblPhoneTypesTablePage';
import TblPositionsTablePage from '../pages/tables/TblPositionsTablePage';
import TblSkillsTablePage from '../pages/tables/TblSkillsTablePage';
import TblStatesTablePage from '../pages/tables/TblStatesTablePage';
import TblSystemSettingsTablePage from '../pages/tables/TblSystemSettingsTablePage';
import TblTaskPrioritiesTablePage from '../pages/tables/TblTaskPrioritiesTablePage';
import TblTasksTablePage from '../pages/tables/TblTasksTablePage';
import TblTaskStatusesTablePage from '../pages/tables/TblTaskStatusesTablePage';
import TblUsersTablePage from '../pages/tables/TblUsersTablePage';

// Spread inside <Routes>: {dataRoutes}
export const dataRoutes = [
    <Route key="data-home" path="/data" element={<DataHomePage />} />,
    <Route key="TblAddresses" path="/data/tbl-addresses/*" element={<TblAddressesTablePage />} />,
    <Route key="TblAddressTypes" path="/data/tbl-address-types/*" element={<TblAddressTypesTablePage />} />,
    <Route key="TblAppointments" path="/data/tbl-appointments/*" element={<TblAppointmentsTablePage />} />,
    <Route key="TblAuditLog" path="/data/tbl-audit-log/*" element={<TblAuditLogTablePage />} />,
    <Route key="TblCities" path="/data/tbl-cities/*" element={<TblCitiesTablePage />} />,
    <Route key="TblCountries" path="/data/tbl-countries/*" element={<TblCountriesTablePage />} />,
    <Route key="TblDepartments" path="/data/tbl-departments/*" element={<TblDepartmentsTablePage />} />,
    <Route key="TblDocuments" path="/data/tbl-documents/*" element={<TblDocumentsTablePage />} />,
    <Route key="TblEmails" path="/data/tbl-emails/*" element={<TblEmailsTablePage />} />,
    <Route key="TblEmailTypes" path="/data/tbl-email-types/*" element={<TblEmailTypesTablePage />} />,
    <Route key="TblEmergencyContacts" path="/data/tbl-emergency-contacts/*" element={<TblEmergencyContactsTablePage />} />,
    <Route key="TblEmploymentHistory" path="/data/tbl-employment-history/*" element={<TblEmploymentHistoryTablePage />} />,
    <Route key="TblGroupMembers" path="/data/tbl-group-members/*" element={<TblGroupMembersTablePage />} />,
    <Route key="TblGroups" path="/data/tbl-groups/*" element={<TblGroupsTablePage />} />,
    <Route key="TblInteractions" path="/data/tbl-interactions/*" element={<TblInteractionsTablePage />} />,
    <Route key="TblLanguages" path="/data/tbl-languages/*" element={<TblLanguagesTablePage />} />,
    <Route key="TblNotes" path="/data/tbl-notes/*" element={<TblNotesTablePage />} />,
    <Route key="TblOrganizations" path="/data/tbl-organizations/*" element={<TblOrganizationsTablePage />} />,
    <Route key="TblPeople" path="/data/tbl-people/*" element={<TblPeopleTablePage />} />,
    <Route key="TblPersonLanguages" path="/data/tbl-person-languages/*" element={<TblPersonLanguagesTablePage />} />,
    <Route key="TblPersonRelationships" path="/data/tbl-person-relationships/*" element={<TblPersonRelationshipsTablePage />} />,
    <Route key="TblPersonSkills" path="/data/tbl-person-skills/*" element={<TblPersonSkillsTablePage />} />,
    <Route key="TblPhoneNumbers" path="/data/tbl-phone-numbers/*" element={<TblPhoneNumbersTablePage />} />,
    <Route key="TblPhoneTypes" path="/data/tbl-phone-types/*" element={<TblPhoneTypesTablePage />} />,
    <Route key="TblPositions" path="/data/tbl-positions/*" element={<TblPositionsTablePage />} />,
    <Route key="TblSkills" path="/data/tbl-skills/*" element={<TblSkillsTablePage />} />,
    <Route key="TblStates" path="/data/tbl-states/*" element={<TblStatesTablePage />} />,
    <Route key="TblSystemSettings" path="/data/tbl-system-settings/*" element={<TblSystemSettingsTablePage />} />,
    <Route key="TblTaskPriorities" path="/data/tbl-task-priorities/*" element={<TblTaskPrioritiesTablePage />} />,
    <Route key="TblTasks" path="/data/tbl-tasks/*" element={<TblTasksTablePage />} />,
    <Route key="TblTaskStatuses" path="/data/tbl-task-statuses/*" element={<TblTaskStatusesTablePage />} />,
    <Route key="TblUsers" path="/data/tbl-users/*" element={<TblUsersTablePage />} />,
];

export default dataRoutes;

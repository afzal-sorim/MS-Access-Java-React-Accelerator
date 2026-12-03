import React from 'react';
import { Routes, Route, Link } from 'react-router-dom';
import { APP_NAME, NAV_ITEMS, colorFor, initials } from '../components/layout/navItems';
import ReportsPage from '../pages/ReportsPage';
import DashboardPage from '../pages/DashboardPage';

import EmergencyContactsManagePage from '../pages/EmergencyContactsManagePage';
import EmergencyContactsManageFormPage from '../pages/EmergencyContactsManageFormPage';

import RelationshipsManagePage from '../pages/RelationshipsManagePage';
import RelationshipsManageFormPage from '../pages/RelationshipsManageFormPage';

import AddressesManagePage from '../pages/AddressesManagePage';
import AddressesManageFormPage from '../pages/AddressesManageFormPage';

import EmailsManagePage from '../pages/EmailsManagePage';
import EmailsManageFormPage from '../pages/EmailsManageFormPage';

import PersonLanguagesManagePage from '../pages/PersonLanguagesManagePage';
import PersonLanguagesManageFormPage from '../pages/PersonLanguagesManageFormPage';

import PersonSkillsManagePage from '../pages/PersonSkillsManagePage';
import PersonSkillsManageFormPage from '../pages/PersonSkillsManageFormPage';

import NotesDetailPage from '../pages/NotesDetailPage';
import NotesDetailFormPage from '../pages/NotesDetailFormPage';

import SOrgDepartmentsPage from '../pages/SOrgDepartmentsPage';
import SOrgDepartmentsFormPage from '../pages/SOrgDepartmentsFormPage';

import DocumentsListPage from '../pages/DocumentsListPage';
import DocumentsListFormPage from '../pages/DocumentsListFormPage';

import OrganizationsListPage from '../pages/OrganizationsListPage';
import OrganizationsListFormPage from '../pages/OrganizationsListFormPage';

import SPersonAddressesPage from '../pages/SPersonAddressesPage';
import SPersonAddressesFormPage from '../pages/SPersonAddressesFormPage';

import CitiesListPage from '../pages/CitiesListPage';
import CitiesListFormPage from '../pages/CitiesListFormPage';

import SPersonNotesPage from '../pages/SPersonNotesPage';
import SPersonNotesFormPage from '../pages/SPersonNotesFormPage';

import DepartmentsListPage from '../pages/DepartmentsListPage';
import DepartmentsListFormPage from '../pages/DepartmentsListFormPage';

import SkillsListPage from '../pages/SkillsListPage';
import SkillsListFormPage from '../pages/SkillsListFormPage';

import PhoneNumbersManagePage from '../pages/PhoneNumbersManagePage';
import PhoneNumbersManageFormPage from '../pages/PhoneNumbersManageFormPage';

import PeopleSearchPage from '../pages/PeopleSearchPage';

import SSkillPeoplePage from '../pages/SSkillPeoplePage';
import SSkillPeopleFormPage from '../pages/SSkillPeopleFormPage';

import PeopleDetailPage from '../pages/PeopleDetailPage';
import PeopleDetailFormPage from '../pages/PeopleDetailFormPage';

import EmploymentHistoryDetailPage from '../pages/EmploymentHistoryDetailPage';
import EmploymentHistoryDetailFormPage from '../pages/EmploymentHistoryDetailFormPage';

import GroupsDetailPage from '../pages/GroupsDetailPage';
import GroupsDetailFormPage from '../pages/GroupsDetailFormPage';

import InteractionsDetailPage from '../pages/InteractionsDetailPage';
import InteractionsDetailFormPage from '../pages/InteractionsDetailFormPage';

import OrganizationsDetailPage from '../pages/OrganizationsDetailPage';
import OrganizationsDetailFormPage from '../pages/OrganizationsDetailFormPage';

import PositionsDetailPage from '../pages/PositionsDetailPage';
import PositionsDetailFormPage from '../pages/PositionsDetailFormPage';

import DepartmentsDetailPage from '../pages/DepartmentsDetailPage';
import DepartmentsDetailFormPage from '../pages/DepartmentsDetailFormPage';

import AppointmentsDetailPage from '../pages/AppointmentsDetailPage';
import AppointmentsDetailFormPage from '../pages/AppointmentsDetailFormPage';

import OverdueTasksPage from '../pages/OverdueTasksPage';
import OverdueTasksFormPage from '../pages/OverdueTasksFormPage';

import SkillsDetailPage from '../pages/SkillsDetailPage';
import SkillsDetailFormPage from '../pages/SkillsDetailFormPage';

import TasksDetailPage from '../pages/TasksDetailPage';
import TasksDetailFormPage from '../pages/TasksDetailFormPage';

import SGroupMembersPage from '../pages/SGroupMembersPage';
import SGroupMembersFormPage from '../pages/SGroupMembersFormPage';

import SystemSettingsPage from '../pages/SystemSettingsPage';
import SystemSettingsFormPage from '../pages/SystemSettingsFormPage';

import UpcomingAppointmentsPage from '../pages/UpcomingAppointmentsPage';
import UpcomingAppointmentsFormPage from '../pages/UpcomingAppointmentsFormPage';

import SPersonEmailsPage from '../pages/SPersonEmailsPage';
import SPersonEmailsFormPage from '../pages/SPersonEmailsFormPage';

import CountriesListPage from '../pages/CountriesListPage';
import CountriesListFormPage from '../pages/CountriesListFormPage';

import EmploymentHistoryListPage from '../pages/EmploymentHistoryListPage';
import EmploymentHistoryListFormPage from '../pages/EmploymentHistoryListFormPage';

import LanguagesListPage from '../pages/LanguagesListPage';
import LanguagesListFormPage from '../pages/LanguagesListFormPage';

import GroupsListPage from '../pages/GroupsListPage';
import GroupsListFormPage from '../pages/GroupsListFormPage';

import MainMenuPage from '../pages/MainMenuPage';

import NotesListPage from '../pages/NotesListPage';
import NotesListFormPage from '../pages/NotesListFormPage';

import PeopleListPage from '../pages/PeopleListPage';
import PeopleListFormPage from '../pages/PeopleListFormPage';

import StatesListPage from '../pages/StatesListPage';
import StatesListFormPage from '../pages/StatesListFormPage';

import ReportsMenuPage from '../pages/ReportsMenuPage';

import SPersonTasksPage from '../pages/SPersonTasksPage';
import SPersonTasksFormPage from '../pages/SPersonTasksFormPage';

import AppointmentsListPage from '../pages/AppointmentsListPage';
import AppointmentsListFormPage from '../pages/AppointmentsListFormPage';

import SPersonPhonesPage from '../pages/SPersonPhonesPage';
import SPersonPhonesFormPage from '../pages/SPersonPhonesFormPage';

import BirthdayListPage from '../pages/BirthdayListPage';
import BirthdayListFormPage from '../pages/BirthdayListFormPage';

import InteractionsListPage from '../pages/InteractionsListPage';
import InteractionsListFormPage from '../pages/InteractionsListFormPage';

import PositionsListPage from '../pages/PositionsListPage';
import PositionsListFormPage from '../pages/PositionsListFormPage';

import TasksListPage from '../pages/TasksListPage';
import TasksListFormPage from '../pages/TasksListFormPage';


import { dataRoutes } from './DataRoutes';
export default function AppRouter() {
    return (
        <Routes>
            <Route path="/" element={<HomePage />} />
                        <Route path="/reports" element={<ReportsPage />} />
                        <Route path="/dashboard" element={<DashboardPage />} />
                        <Route path="/emergency-contacts-manage" element={<EmergencyContactsManagePage />} />
                        <Route path="/emergency-contacts-manage/:id" element={<EmergencyContactsManageFormPage />} />
                        <Route path="/emergency-contacts-manage/new" element={<EmergencyContactsManageFormPage />} />
                        <Route path="/relationships-manage" element={<RelationshipsManagePage />} />
                        <Route path="/relationships-manage/:id" element={<RelationshipsManageFormPage />} />
                        <Route path="/relationships-manage/new" element={<RelationshipsManageFormPage />} />
                        <Route path="/addresses-manage" element={<AddressesManagePage />} />
                        <Route path="/addresses-manage/:id" element={<AddressesManageFormPage />} />
                        <Route path="/addresses-manage/new" element={<AddressesManageFormPage />} />
                        <Route path="/emails-manage" element={<EmailsManagePage />} />
                        <Route path="/emails-manage/:id" element={<EmailsManageFormPage />} />
                        <Route path="/emails-manage/new" element={<EmailsManageFormPage />} />
                        <Route path="/person-languages-manage" element={<PersonLanguagesManagePage />} />
                        <Route path="/person-languages-manage/:id" element={<PersonLanguagesManageFormPage />} />
                        <Route path="/person-languages-manage/new" element={<PersonLanguagesManageFormPage />} />
                        <Route path="/person-skills-manage" element={<PersonSkillsManagePage />} />
                        <Route path="/person-skills-manage/:id" element={<PersonSkillsManageFormPage />} />
                        <Route path="/person-skills-manage/new" element={<PersonSkillsManageFormPage />} />
                        <Route path="/notes-detail" element={<NotesDetailPage />} />
                        <Route path="/notes-detail/:id" element={<NotesDetailFormPage />} />
                        <Route path="/notes-detail/new" element={<NotesDetailFormPage />} />
                        <Route path="/s-org-departments" element={<SOrgDepartmentsPage />} />
                        <Route path="/s-org-departments/:id" element={<SOrgDepartmentsFormPage />} />
                        <Route path="/s-org-departments/new" element={<SOrgDepartmentsFormPage />} />
                        <Route path="/documents-list" element={<DocumentsListPage />} />
                        <Route path="/documents-list/:id" element={<DocumentsListFormPage />} />
                        <Route path="/documents-list/new" element={<DocumentsListFormPage />} />
                        <Route path="/organizations-list" element={<OrganizationsListPage />} />
                        <Route path="/organizations-list/:id" element={<OrganizationsListFormPage />} />
                        <Route path="/organizations-list/new" element={<OrganizationsListFormPage />} />
                        <Route path="/s-person-addresses" element={<SPersonAddressesPage />} />
                        <Route path="/s-person-addresses/:id" element={<SPersonAddressesFormPage />} />
                        <Route path="/s-person-addresses/new" element={<SPersonAddressesFormPage />} />
                        <Route path="/cities-list" element={<CitiesListPage />} />
                        <Route path="/cities-list/:id" element={<CitiesListFormPage />} />
                        <Route path="/cities-list/new" element={<CitiesListFormPage />} />
                        <Route path="/s-person-notes" element={<SPersonNotesPage />} />
                        <Route path="/s-person-notes/:id" element={<SPersonNotesFormPage />} />
                        <Route path="/s-person-notes/new" element={<SPersonNotesFormPage />} />
                        <Route path="/departments-list" element={<DepartmentsListPage />} />
                        <Route path="/departments-list/:id" element={<DepartmentsListFormPage />} />
                        <Route path="/departments-list/new" element={<DepartmentsListFormPage />} />
                        <Route path="/skills-list" element={<SkillsListPage />} />
                        <Route path="/skills-list/:id" element={<SkillsListFormPage />} />
                        <Route path="/skills-list/new" element={<SkillsListFormPage />} />
                        <Route path="/phone-numbers-manage" element={<PhoneNumbersManagePage />} />
                        <Route path="/phone-numbers-manage/:id" element={<PhoneNumbersManageFormPage />} />
                        <Route path="/phone-numbers-manage/new" element={<PhoneNumbersManageFormPage />} />
                        <Route path="/peoplesearch" element={<PeopleSearchPage />} />
                        <Route path="/s-skill-people" element={<SSkillPeoplePage />} />
                        <Route path="/s-skill-people/:id" element={<SSkillPeopleFormPage />} />
                        <Route path="/s-skill-people/new" element={<SSkillPeopleFormPage />} />
                        <Route path="/people-detail" element={<PeopleDetailPage />} />
                        <Route path="/people-detail/:id" element={<PeopleDetailFormPage />} />
                        <Route path="/people-detail/new" element={<PeopleDetailFormPage />} />
                        <Route path="/employment-history-detail" element={<EmploymentHistoryDetailPage />} />
                        <Route path="/employment-history-detail/:id" element={<EmploymentHistoryDetailFormPage />} />
                        <Route path="/employment-history-detail/new" element={<EmploymentHistoryDetailFormPage />} />
                        <Route path="/groups-detail" element={<GroupsDetailPage />} />
                        <Route path="/groups-detail/:id" element={<GroupsDetailFormPage />} />
                        <Route path="/groups-detail/new" element={<GroupsDetailFormPage />} />
                        <Route path="/interactions-detail" element={<InteractionsDetailPage />} />
                        <Route path="/interactions-detail/:id" element={<InteractionsDetailFormPage />} />
                        <Route path="/interactions-detail/new" element={<InteractionsDetailFormPage />} />
                        <Route path="/organizations-detail" element={<OrganizationsDetailPage />} />
                        <Route path="/organizations-detail/:id" element={<OrganizationsDetailFormPage />} />
                        <Route path="/organizations-detail/new" element={<OrganizationsDetailFormPage />} />
                        <Route path="/positions-detail" element={<PositionsDetailPage />} />
                        <Route path="/positions-detail/:id" element={<PositionsDetailFormPage />} />
                        <Route path="/positions-detail/new" element={<PositionsDetailFormPage />} />
                        <Route path="/departments-detail" element={<DepartmentsDetailPage />} />
                        <Route path="/departments-detail/:id" element={<DepartmentsDetailFormPage />} />
                        <Route path="/departments-detail/new" element={<DepartmentsDetailFormPage />} />
                        <Route path="/appointments-detail" element={<AppointmentsDetailPage />} />
                        <Route path="/appointments-detail/:id" element={<AppointmentsDetailFormPage />} />
                        <Route path="/appointments-detail/new" element={<AppointmentsDetailFormPage />} />
                        <Route path="/overdue-tasks" element={<OverdueTasksPage />} />
                        <Route path="/overdue-tasks/:id" element={<OverdueTasksFormPage />} />
                        <Route path="/overdue-tasks/new" element={<OverdueTasksFormPage />} />
                        <Route path="/skills-detail" element={<SkillsDetailPage />} />
                        <Route path="/skills-detail/:id" element={<SkillsDetailFormPage />} />
                        <Route path="/skills-detail/new" element={<SkillsDetailFormPage />} />
                        <Route path="/tasks-detail" element={<TasksDetailPage />} />
                        <Route path="/tasks-detail/:id" element={<TasksDetailFormPage />} />
                        <Route path="/tasks-detail/new" element={<TasksDetailFormPage />} />
                        <Route path="/s-group-members" element={<SGroupMembersPage />} />
                        <Route path="/s-group-members/:id" element={<SGroupMembersFormPage />} />
                        <Route path="/s-group-members/new" element={<SGroupMembersFormPage />} />
                        <Route path="/system-settings" element={<SystemSettingsPage />} />
                        <Route path="/system-settings/:id" element={<SystemSettingsFormPage />} />
                        <Route path="/system-settings/new" element={<SystemSettingsFormPage />} />
                        <Route path="/upcoming-appointments" element={<UpcomingAppointmentsPage />} />
                        <Route path="/upcoming-appointments/:id" element={<UpcomingAppointmentsFormPage />} />
                        <Route path="/upcoming-appointments/new" element={<UpcomingAppointmentsFormPage />} />
                        <Route path="/s-person-emails" element={<SPersonEmailsPage />} />
                        <Route path="/s-person-emails/:id" element={<SPersonEmailsFormPage />} />
                        <Route path="/s-person-emails/new" element={<SPersonEmailsFormPage />} />
                        <Route path="/countries-list" element={<CountriesListPage />} />
                        <Route path="/countries-list/:id" element={<CountriesListFormPage />} />
                        <Route path="/countries-list/new" element={<CountriesListFormPage />} />
                        <Route path="/employment-history-list" element={<EmploymentHistoryListPage />} />
                        <Route path="/employment-history-list/:id" element={<EmploymentHistoryListFormPage />} />
                        <Route path="/employment-history-list/new" element={<EmploymentHistoryListFormPage />} />
                        <Route path="/languages-list" element={<LanguagesListPage />} />
                        <Route path="/languages-list/:id" element={<LanguagesListFormPage />} />
                        <Route path="/languages-list/new" element={<LanguagesListFormPage />} />
                        <Route path="/groups-list" element={<GroupsListPage />} />
                        <Route path="/groups-list/:id" element={<GroupsListFormPage />} />
                        <Route path="/groups-list/new" element={<GroupsListFormPage />} />
                        <Route path="/mainmenu" element={<MainMenuPage />} />
                        <Route path="/notes-list" element={<NotesListPage />} />
                        <Route path="/notes-list/:id" element={<NotesListFormPage />} />
                        <Route path="/notes-list/new" element={<NotesListFormPage />} />
                        <Route path="/people-list" element={<PeopleListPage />} />
                        <Route path="/people-list/:id" element={<PeopleListFormPage />} />
                        <Route path="/people-list/new" element={<PeopleListFormPage />} />
                        <Route path="/states-list" element={<StatesListPage />} />
                        <Route path="/states-list/:id" element={<StatesListFormPage />} />
                        <Route path="/states-list/new" element={<StatesListFormPage />} />
                        <Route path="/reportsmenu" element={<ReportsMenuPage />} />
                        <Route path="/s-person-tasks" element={<SPersonTasksPage />} />
                        <Route path="/s-person-tasks/:id" element={<SPersonTasksFormPage />} />
                        <Route path="/s-person-tasks/new" element={<SPersonTasksFormPage />} />
                        <Route path="/appointments-list" element={<AppointmentsListPage />} />
                        <Route path="/appointments-list/:id" element={<AppointmentsListFormPage />} />
                        <Route path="/appointments-list/new" element={<AppointmentsListFormPage />} />
                        <Route path="/s-person-phones" element={<SPersonPhonesPage />} />
                        <Route path="/s-person-phones/:id" element={<SPersonPhonesFormPage />} />
                        <Route path="/s-person-phones/new" element={<SPersonPhonesFormPage />} />
                        <Route path="/birthday-list" element={<BirthdayListPage />} />
                        <Route path="/birthday-list/:id" element={<BirthdayListFormPage />} />
                        <Route path="/birthday-list/new" element={<BirthdayListFormPage />} />
                        <Route path="/interactions-list" element={<InteractionsListPage />} />
                        <Route path="/interactions-list/:id" element={<InteractionsListFormPage />} />
                        <Route path="/interactions-list/new" element={<InteractionsListFormPage />} />
                        <Route path="/positions-list" element={<PositionsListPage />} />
                        <Route path="/positions-list/:id" element={<PositionsListFormPage />} />
                        <Route path="/positions-list/new" element={<PositionsListFormPage />} />
                        <Route path="/tasks-list" element={<TasksListPage />} />
                        <Route path="/tasks-list/:id" element={<TasksListFormPage />} />
                        <Route path="/tasks-list/new" element={<TasksListFormPage />} />
        {dataRoutes}
</Routes>
    );
}

function Tile({ item, sub }) {
    return (
        <Link to={item.path} className="tile">
            <span className="tile-icon" style={{ background: colorFor(item.label) }}>{initials(item.label)}</span>
            <span>
                <div className="tile-title">{item.label}</div>
                <div className="tile-sub">{sub}</div>
            </span>
        </Link>
    );
}

function HomePage() {
    const dataPages = NAV_ITEMS.filter((i) => i.data);
    const screens = NAV_ITEMS.filter((i) => !i.data);
    return (
        <div className="home">
            <section className="home-hero">
                <h1>{APP_NAME}</h1>
                <p>Modernized web application migrated from Microsoft Access.</p>
                <div className="home-stats">
                    <div className="home-stat"><strong>{NAV_ITEMS.length}</strong><span>Screens</span></div>
                    <div className="home-stat"><strong>{dataPages.length}</strong><span>Data modules</span></div>
                    <div className="home-stat"><strong>{screens.length}</strong><span>Menus &amp; dialogs</span></div>
                </div>
            </section>
            {dataPages.length > 0 && (<>
                <div className="section-title">Data modules</div>
                <div className="tile-grid" style={{ marginBottom: 24 }}>
                    {dataPages.map((i) => <Tile key={i.path} item={i} sub="Browse, add and edit records" />)}
                </div>
            </>)}
            {screens.length > 0 && (<>
                <div className="section-title">Menus, dialogs &amp; tools</div>
                <div className="tile-grid">
                    {screens.map((i) => <Tile key={i.path} item={i} sub="Open screen" />)}
                </div>
            </>)}
        </div>
    );
}

import React from 'react';
import { Link } from 'react-router-dom';

const tables = [
  {
    "title": "tblAddresses",
    "route": "/data/tbl-addresses"
  },
  {
    "title": "tblAddressTypes",
    "route": "/data/tbl-address-types"
  },
  {
    "title": "tblAppointments",
    "route": "/data/tbl-appointments"
  },
  {
    "title": "tblAuditLog",
    "route": "/data/tbl-audit-log"
  },
  {
    "title": "tblCities",
    "route": "/data/tbl-cities"
  },
  {
    "title": "tblCountries",
    "route": "/data/tbl-countries"
  },
  {
    "title": "tblDepartments",
    "route": "/data/tbl-departments"
  },
  {
    "title": "tblDocuments",
    "route": "/data/tbl-documents"
  },
  {
    "title": "tblEmails",
    "route": "/data/tbl-emails"
  },
  {
    "title": "tblEmailTypes",
    "route": "/data/tbl-email-types"
  },
  {
    "title": "tblEmergencyContacts",
    "route": "/data/tbl-emergency-contacts"
  },
  {
    "title": "tblEmploymentHistory",
    "route": "/data/tbl-employment-history"
  },
  {
    "title": "tblGroupMembers",
    "route": "/data/tbl-group-members"
  },
  {
    "title": "tblGroups",
    "route": "/data/tbl-groups"
  },
  {
    "title": "tblInteractions",
    "route": "/data/tbl-interactions"
  },
  {
    "title": "tblLanguages",
    "route": "/data/tbl-languages"
  },
  {
    "title": "tblNotes",
    "route": "/data/tbl-notes"
  },
  {
    "title": "tblOrganizations",
    "route": "/data/tbl-organizations"
  },
  {
    "title": "tblPeople",
    "route": "/data/tbl-people"
  },
  {
    "title": "tblPersonLanguages",
    "route": "/data/tbl-person-languages"
  },
  {
    "title": "tblPersonRelationships",
    "route": "/data/tbl-person-relationships"
  },
  {
    "title": "tblPersonSkills",
    "route": "/data/tbl-person-skills"
  },
  {
    "title": "tblPhoneNumbers",
    "route": "/data/tbl-phone-numbers"
  },
  {
    "title": "tblPhoneTypes",
    "route": "/data/tbl-phone-types"
  },
  {
    "title": "tblPositions",
    "route": "/data/tbl-positions"
  },
  {
    "title": "tblSkills",
    "route": "/data/tbl-skills"
  },
  {
    "title": "tblStates",
    "route": "/data/tbl-states"
  },
  {
    "title": "tblSystemSettings",
    "route": "/data/tbl-system-settings"
  },
  {
    "title": "tblTaskPriorities",
    "route": "/data/tbl-task-priorities"
  },
  {
    "title": "tblTasks",
    "route": "/data/tbl-tasks"
  },
  {
    "title": "tblTaskStatuses",
    "route": "/data/tbl-task-statuses"
  },
  {
    "title": "tblUsers",
    "route": "/data/tbl-users"
  }
];

export default function DataHomePage() {
  return (
    <section aria-labelledby="data-home-title">
      <h1 id="data-home-title">PeopleManager1 - Data</h1>
      <p>Browse and maintain the migrated tables.</p>
      <ul className="data-home-list">
        {tables.map((t) => (
          <li key={t.route}><Link to={t.route}>{t.title}</Link></li>
        ))}
      </ul>
    </section>
  );
}

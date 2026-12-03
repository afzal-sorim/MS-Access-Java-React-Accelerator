// Navigation model shared by the sidebar and the home dashboard.
export const APP_NAME = "PeopleManager1";

export const NAV_ITEMS = [
  {
    "path": "/dashboard",
    "label": "People Manager - Dashboard",
    "data": false
  },
  {
    "path": "/emergency-contacts-manage",
    "label": "People Manager - Emergency Contacts",
    "data": true
  },
  {
    "path": "/relationships-manage",
    "label": "People Manager - Person Relationships",
    "data": true
  },
  {
    "path": "/addresses-manage",
    "label": "People Manager - Addresses",
    "data": true
  },
  {
    "path": "/emails-manage",
    "label": "People Manager - Emails",
    "data": true
  },
  {
    "path": "/person-languages-manage",
    "label": "People Manager - Person Languages",
    "data": true
  },
  {
    "path": "/person-skills-manage",
    "label": "People Manager - Person Skills",
    "data": true
  },
  {
    "path": "/notes-detail",
    "label": "People Manager - Note Detail",
    "data": true
  },
  {
    "path": "/s-org-departments",
    "label": "Departments",
    "data": true
  },
  {
    "path": "/documents-list",
    "label": "Documents",
    "data": true
  },
  {
    "path": "/organizations-list",
    "label": "Organizations",
    "data": true
  },
  {
    "path": "/s-person-addresses",
    "label": "Addresses",
    "data": true
  },
  {
    "path": "/cities-list",
    "label": "Cities",
    "data": true
  },
  {
    "path": "/s-person-notes",
    "label": "Notes",
    "data": true
  },
  {
    "path": "/departments-list",
    "label": "Departments",
    "data": true
  },
  {
    "path": "/skills-list",
    "label": "Skills",
    "data": true
  },
  {
    "path": "/phone-numbers-manage",
    "label": "People Manager - Phone Numbers",
    "data": true
  },
  {
    "path": "/peoplesearch",
    "label": "People Manager - Search People",
    "data": false
  },
  {
    "path": "/s-skill-people",
    "label": "People",
    "data": true
  },
  {
    "path": "/people-detail",
    "label": "People Manager - Person Detail",
    "data": true
  },
  {
    "path": "/employment-history-detail",
    "label": "People Manager - Employment History Detail",
    "data": true
  },
  {
    "path": "/groups-detail",
    "label": "People Manager - Group Detail",
    "data": true
  },
  {
    "path": "/interactions-detail",
    "label": "People Manager - Interaction Detail",
    "data": true
  },
  {
    "path": "/organizations-detail",
    "label": "People Manager - Organization Detail",
    "data": true
  },
  {
    "path": "/positions-detail",
    "label": "People Manager - Position Detail",
    "data": true
  },
  {
    "path": "/departments-detail",
    "label": "People Manager - Department Detail",
    "data": true
  },
  {
    "path": "/appointments-detail",
    "label": "People Manager - Appointment Detail",
    "data": true
  },
  {
    "path": "/overdue-tasks",
    "label": "Overdue Tasks",
    "data": true
  },
  {
    "path": "/skills-detail",
    "label": "People Manager - Skill Detail",
    "data": true
  },
  {
    "path": "/tasks-detail",
    "label": "People Manager - Task Detail",
    "data": true
  },
  {
    "path": "/s-group-members",
    "label": "Members",
    "data": true
  },
  {
    "path": "/system-settings",
    "label": "People Manager - System Settings",
    "data": true
  },
  {
    "path": "/upcoming-appointments",
    "label": "Upcoming Appointments (next 14 days)",
    "data": true
  },
  {
    "path": "/s-person-emails",
    "label": "Emails",
    "data": true
  },
  {
    "path": "/countries-list",
    "label": "Countries",
    "data": true
  },
  {
    "path": "/employment-history-list",
    "label": "Employment History",
    "data": true
  },
  {
    "path": "/languages-list",
    "label": "Languages",
    "data": true
  },
  {
    "path": "/groups-list",
    "label": "Groups",
    "data": true
  },
  {
    "path": "/mainmenu",
    "label": "People Manager - Main Menu",
    "data": false
  },
  {
    "path": "/notes-list",
    "label": "Notes",
    "data": true
  },
  {
    "path": "/people-list",
    "label": "People Directory",
    "data": true
  },
  {
    "path": "/states-list",
    "label": "States / Provinces",
    "data": true
  },
  {
    "path": "/reportsmenu",
    "label": "People Manager - Reports & Prints",
    "data": false
  },
  {
    "path": "/s-person-tasks",
    "label": "Tasks",
    "data": true
  },
  {
    "path": "/appointments-list",
    "label": "Appointments",
    "data": true
  },
  {
    "path": "/s-person-phones",
    "label": "Phones",
    "data": true
  },
  {
    "path": "/birthday-list",
    "label": "Birthdays This Month",
    "data": true
  },
  {
    "path": "/interactions-list",
    "label": "Interactions",
    "data": true
  },
  {
    "path": "/positions-list",
    "label": "Positions",
    "data": true
  },
  {
    "path": "/tasks-list",
    "label": "Tasks",
    "data": true
  },
  {
    "path": "/reports",
    "label": "Reports",
    "data": false
  }
];

const PALETTE = ['#1762b5', '#0d9488', '#7c3aed', '#db2777', '#ea580c', '#16a34a', '#0891b2', '#9333ea'];

export function colorFor(label) {
    let h = 0;
    for (const c of String(label)) h = (h * 31 + c.charCodeAt(0)) >>> 0;
    return PALETTE[h % PALETTE.length];
}

export function initials(label) {
    const words = String(label).replace(/[^A-Za-z0-9 ]/g, ' ').trim().split(/\s+/).filter(Boolean);
    return ((words[0] || '?')[0] + ((words[1] || '')[0] || '')).toUpperCase();
}

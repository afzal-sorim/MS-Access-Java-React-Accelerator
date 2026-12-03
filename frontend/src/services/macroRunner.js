// Generated: executes directives returned by /api/macros/{name}/run.
// Do not edit by hand.
import apiClient from './apiClient';

// Form name (as used by Access macros) -> generated route. Only forms that
// have a generated page appear here; anything else is reported, not guessed.
export const FORM_ROUTES = {
  "frmDashboard": "/dashboard",
  "frmEmergencyContactsManage": "/emergency-contacts-manage",
  "frmRelationshipsManage": "/relationships-manage",
  "frmAddressesManage": "/addresses-manage",
  "frmEmailsManage": "/emails-manage",
  "frmPersonLanguagesManage": "/person-languages-manage",
  "frmPersonSkillsManage": "/person-skills-manage",
  "frmNotesDetail": "/notes-detail",
  "sfrmOrgDepartments": "/s-org-departments",
  "frmDocumentsList": "/documents-list",
  "frmOrganizationsList": "/organizations-list",
  "sfrmPersonAddresses": "/s-person-addresses",
  "frmCitiesList": "/cities-list",
  "sfrmPersonNotes": "/s-person-notes",
  "frmDepartmentsList": "/departments-list",
  "frmSkillsList": "/skills-list",
  "frmPhoneNumbersManage": "/phone-numbers-manage",
  "frmPeopleSearch": "/peoplesearch",
  "sfrmSkillPeople": "/s-skill-people",
  "frmPeopleDetail": "/people-detail",
  "frmEmploymentHistoryDetail": "/employment-history-detail",
  "frmGroupsDetail": "/groups-detail",
  "frmInteractionsDetail": "/interactions-detail",
  "frmOrganizationsDetail": "/organizations-detail",
  "frmPositionsDetail": "/positions-detail",
  "frmDepartmentsDetail": "/departments-detail",
  "frmAppointmentsDetail": "/appointments-detail",
  "frmOverdueTasks": "/overdue-tasks",
  "frmSkillsDetail": "/skills-detail",
  "frmTasksDetail": "/tasks-detail",
  "sfrmGroupMembers": "/s-group-members",
  "frmSystemSettings": "/system-settings",
  "frmUpcomingAppointments": "/upcoming-appointments",
  "sfrmPersonEmails": "/s-person-emails",
  "frmCountriesList": "/countries-list",
  "frmEmploymentHistoryList": "/employment-history-list",
  "frmLanguagesList": "/languages-list",
  "frmGroupsList": "/groups-list",
  "frmMainMenu": "/mainmenu",
  "frmNotesList": "/notes-list",
  "frmPeopleList": "/people-list",
  "frmStatesList": "/states-list",
  "frmReportsMenu": "/reportsmenu",
  "sfrmPersonTasks": "/s-person-tasks",
  "frmAppointmentsList": "/appointments-list",
  "sfrmPersonPhones": "/s-person-phones",
  "frmBirthdayList": "/birthday-list",
  "frmInteractionsList": "/interactions-list",
  "frmPositionsList": "/positions-list",
  "frmTasksList": "/tasks-list"
};

const norm = (s) => String(s || '').toLowerCase().replace(/[^a-z0-9]/g, '');
const ROUTE_INDEX = Object.fromEntries(Object.entries(FORM_ROUTES).map(([k, v]) => [norm(k), v]));

export function browserEnv() {
  return {
    navigate: (route) => {
      window.history.pushState({}, '', route);
      window.dispatchEvent(new PopStateEvent('popstate'));
    },
    back: () => window.history.back(),
    alert: (message, title) => window.alert(title ? `${title}\n\n${message}` : message),
    beep: () => {
      try {
        const Ctx = window.AudioContext || window.webkitAudioContext;
        const ctx = new Ctx();
        const osc = ctx.createOscillator();
        osc.connect(ctx.destination);
        osc.start();
        osc.stop(ctx.currentTime + 0.12);
      } catch (e) {
        console.warn('[macro] beep unavailable', e);
      }
    },
    focus: (target) => {
      const el = document.querySelector(`[name="${target}"],#${CSS.escape(target)}`);
      if (el) el.focus();
      return Boolean(el);
    },
    setValue: (target, value) => {
      const el = document.querySelector(`[name="${target}"],#${CSS.escape(target)}`);
      if (!el) return false;
      const proto = Object.getPrototypeOf(el);
      const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
      if (setter) setter.call(el, value == null ? '' : value);
      else el.value = value == null ? '' : value;
      el.dispatchEvent(new Event('input', { bubbles: true }));
      return true;
    },
    emit: (name, detail) => window.dispatchEvent(new CustomEvent(name, { detail })),
    warn: (...a) => console.warn(...a),
  };
}

/** Apply one directive. Returns { ok, type, reason? } (never throws). */
export function applyDirective(directive, env = browserEnv()) {
  const type = directive && directive.type;
  const a = (directive && directive.args) || {};
  switch (type) {
    case 'openForm': {
      const route = ROUTE_INDEX[norm(a.form)];
      if (!route) {
        env.warn(`[macro] OpenForm '${a.form}' has no generated page`);
        return { ok: false, type, reason: `form '${a.form}' has no generated page` };
      }
      env.navigate(route);
      return { ok: true, type, route };
    }
    case 'msgBox':
      env.alert(a.message, a.title);
      return { ok: true, type };
    case 'beep':
      env.beep();
      return { ok: true, type };
    case 'close':
      env.back();
      return { ok: true, type };
    case 'focus':
      return { ok: env.focus(a.target), type };
    case 'setValue':
      return { ok: env.setValue(a.target, a.value), type };
    case 'repaint':
    case 'requery':
      env.emit(`access:${type}`, { target: a.target });
      return { ok: true, type };
    case 'manual_review':
      env.warn(`[macro] MANUAL_REVIEW: ${a.reason}`);
      return { ok: false, type, reason: a.reason };
    default:
      env.warn(`[macro] unknown directive '${type}'`);
      return { ok: false, type, reason: `unknown directive '${type}'` };
  }
}

/** Run a macro on the server, then apply its directives in order. */
export async function runMacro(name, context = {}, env = browserEnv()) {
  const result = await apiClient.post(`/macros/${encodeURIComponent(name)}/run`, { context });
  const applied = (result.directives || []).map((d) => applyDirective(d, env));
  return { macro: result.macro, applied };
}


if (typeof window !== 'undefined') {
  window.accessMacros = { run: runMacro, apply: applyDirective };
}

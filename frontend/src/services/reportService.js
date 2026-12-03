import apiClient from './apiClient';

// The response interceptor already unwraps `response.data`; tolerate
// backends that additionally wrap payloads in a `{ data }` envelope.
const unwrap = (payload) =>
  payload && typeof payload === 'object' && !Array.isArray(payload) && 'data' in payload
    ? payload.data
    : payload;

export async function getReportList() {
  return unwrap(await apiClient.get('/reports'));
}

export async function runReport(endpoint, params = {}) {
  return unwrap(await apiClient.get(`/reports/${endpoint}`, { params }));
}

export function reportDownloadUrl(endpoint, format, params = {}) {
  const query = new URLSearchParams(params).toString();
  return `${apiClient.defaults?.baseURL || ''}/reports/${endpoint}/${format}${query ? `?${query}` : ''}`;
}

export async function generateRptBirthdaysThisMonth(params = {}) {
  return apiClient.get('/reports/birthdays-this-month', { params });
}

export async function generateRptSkillsReport(params = {}) {
  return apiClient.get('/reports/skills-report', { params });
}

export async function generateRptAddressBook(params = {}) {
  return apiClient.get('/reports/address-book', { params });
}

export async function generateRptPeopleDirectory(params = {}) {
  return apiClient.get('/reports/people-directory', { params });
}

export async function generateRptEmploymentHistory(params = {}) {
  return apiClient.get('/reports/employment-history', { params });
}

export async function generateRptTasksOpen(params = {}) {
  return apiClient.get('/reports/tasks-open', { params });
}

export async function generateRptTasksOverdue(params = {}) {
  return apiClient.get('/reports/tasks-overdue', { params });
}

export async function generateRptGroupMembership(params = {}) {
  return apiClient.get('/reports/group-membership', { params });
}

export async function generateRptPeopleCountByCity(params = {}) {
  return apiClient.get('/reports/people-count-by-city', { params });
}

export async function generateRptPeopleCountByOrg(params = {}) {
  return apiClient.get('/reports/people-count-by-org', { params });
}

import apiClient from './apiClient';

const keyPath = (id) => encodeURIComponent(String(id));

const ENDPOINT = '/tbl-employment-history';
// Identity keys derived from the Access primary-key index.
export const ID_KEYS = ['id', 'employmentHistoryID', 'EmploymentHistoryID'];

export const matchesId = (item, id) =>
  ID_KEYS.some((key) => item?.[key] !== undefined && String(item[key]) === String(id));

export async function getAll() {
  return apiClient.get(ENDPOINT);
}

export async function getById(id) {
  return apiClient.get(`${ENDPOINT}/${keyPath(id)}`);
}

export async function create(data) {
  return apiClient.post(ENDPOINT, data);
}

export async function update(id, data) {
  return apiClient.put(`${ENDPOINT}/${keyPath(id)}`, data);
}

export async function remove(id) {
  return apiClient.delete(`${ENDPOINT}/${keyPath(id)}`);
}

import React, { useEffect, useMemo, useState } from 'react';
import apiClient from '../../services/apiClient';

const SELECT_CONFIG = {
  addressTypeID: { endpoint: '/tbl-address-types', key: 'addressTypeID', label: (row) => row.typeName },
  cityID: { endpoint: '/tbl-cities', key: 'cityID', label: (row) => row.cityName },
  countryID: { endpoint: '/tbl-countries', key: 'countryID', label: (row) => row.countryName },
  personID: { endpoint: '/tbl-people', key: 'personID', label: (row) => [row.firstName, row.lastName].filter(Boolean).join(' ') },
  relatedPersonID: { endpoint: '/tbl-people', key: 'personID', label: (row) => [row.firstName, row.lastName].filter(Boolean).join(' ') },
  managerID: { endpoint: '/tbl-people', key: 'personID', label: (row) => [row.firstName, row.lastName].filter(Boolean).join(' ') },
  departmentHead: { endpoint: '/tbl-people', key: 'personID', label: (row) => [row.firstName, row.lastName].filter(Boolean).join(' ') },
  stateID: { endpoint: '/tbl-states', key: 'stateID', label: (row) => row.stateName },
  organizationID: { endpoint: '/tbl-organizations', key: 'organizationID', label: (row) => row.organizationName },
  parentOrganizationID: { endpoint: '/tbl-organizations', key: 'organizationID', label: (row) => row.organizationName },
  departmentID: { endpoint: '/tbl-departments', key: 'departmentID', label: (row) => row.departmentName },
  positionID: { endpoint: '/tbl-positions', key: 'positionID', label: (row) => row.positionTitle },
  languageID: { endpoint: '/tbl-languages', key: 'languageID', label: (row) => row.languageName },
  skillID: { endpoint: '/tbl-skills', key: 'skillID', label: (row) => row.skillName },
  phoneTypeID: { endpoint: '/tbl-phone-types', key: 'phoneTypeID', label: (row) => row.typeName },
  emailTypeID: { endpoint: '/tbl-email-types', key: 'emailTypeID', label: (row) => row.typeName },
  author: { endpoint: '/tbl-users', key: 'userID', label: (row) => row.fullName || row.loginName || row.username },
  assignedTo: { endpoint: '/tbl-users', key: 'userID', label: (row) => row.fullName || row.loginName || row.username },
  groupID: { endpoint: '/tbl-groups', key: 'groupID', label: (row) => row.groupName },
  priorityID: { endpoint: '/tbl-task-priorities', key: 'priorityID', label: (row) => row.priorityName },
  statusID: { endpoint: '/tbl-task-statuses', key: 'statusID', label: (row) => row.statusName },
};

/**
 * Unified form field component supporting text, select, checkbox, textarea, and more.
 */
export default function FormField({
  label,
  name,
  type = 'text',
  value,
  onChange,
  required = false,
  disabled = false,
  options = null,
  placeholder = '',
  error = '',
  rows = 4,
}) {
  const id = `field-${name}`;
  const [loadedOptions, setLoadedOptions] = useState([]);
  const selectConfig = useMemo(() => SELECT_CONFIG[name], [name]);

  useEffect(() => {
    if (type !== 'select' || (options && options.length > 0) || !selectConfig) return undefined;
    let active = true;
    apiClient.get(selectConfig.endpoint).then((rows) => {
      if (!active) return;
      setLoadedOptions(
        (Array.isArray(rows) ? rows : []).map((row) => ({
          value: row[selectConfig.key],
          label: selectConfig.label(row) || String(row[selectConfig.key]),
        })),
      );
    }).catch(() => {
      if (active) setLoadedOptions([]);
    });
    return () => { active = false; };
  }, [type, name, options, selectConfig]);

  if (type === 'checkbox') {
    return (
      <div className="form-group">
        <label>
          <input
            type="checkbox"
            name={name}
            checked={!!value}
            onChange={onChange}
            disabled={disabled}
            aria-describedby={error ? `${id}-error` : undefined}
          />
          {label}
        </label>
        {error && (
          <span id={`${id}-error`} className="error" role="alert">
            {error}
          </span>
        )}
      </div>
    );
  }

  if (type === 'select') {
    const selectOptions = options && options.length > 0 ? options : loadedOptions;
    return (
      <div className="form-group">
        <label htmlFor={id}>
          {label}
          {required && <span className="required"> *</span>}
        </label>
        <select
          id={id}
          name={name}
          value={value || ''}
          onChange={onChange}
          disabled={false}
          aria-describedby={error ? `${id}-error` : undefined}
        >
          <option value="">Select…</option>
          {selectOptions.map((opt) => (
            <option key={opt.value ?? opt} value={opt.value ?? opt}>
              {opt.label ?? opt}
            </option>
          ))}
        </select>
        {error && (
          <span id={`${id}-error`} className="error" role="alert">
            {error}
          </span>
        )}
      </div>
    );
  }

  if (type === 'textarea') {
    return (
      <div className="form-group">
        <label htmlFor={id}>
          {label}
          {required && <span className="required"> *</span>}
        </label>
        <textarea
          id={id}
          name={name}
          value={value || ''}
          onChange={onChange}
          disabled={disabled}
          rows={rows}
          placeholder={placeholder}
          aria-describedby={error ? `${id}-error` : undefined}
        />
        {error && (
          <span id={`${id}-error`} className="error" role="alert">
            {error}
          </span>
        )}
      </div>
    );
  }

  return (
    <div className="form-group">
      <label htmlFor={id}>
        {label}
        {required && <span className="required"> *</span>}
      </label>
      <input
        type={type}
        id={id}
        name={name}
        value={value || ''}
        onChange={onChange}
        required={required}
        disabled={disabled}
        placeholder={placeholder}
        aria-describedby={error ? `${id}-error` : undefined}
      />
      {error && (
        <span id={`${id}-error`} className="error" role="alert">
          {error}
        </span>
      )}
    </div>
  );
}

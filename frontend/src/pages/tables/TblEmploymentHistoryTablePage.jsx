import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblEmploymentHistoryService';

const config = {
  "title": "tblEmploymentHistory",
  "route": "/data/tbl-employment-history",
  "key": "employmentHistoryID",
  "keyEditable": false,
  "fields": [
    {
      "name": "employmentHistoryID",
      "label": "EmploymentHistoryID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "personID",
      "label": "PersonID",
      "type": "integer",
      "required": true,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblPeople",
        "personID"
      ]
    },
    {
      "name": "organizationID",
      "label": "OrganizationID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblOrganizations",
        "organizationID"
      ]
    },
    {
      "name": "departmentID",
      "label": "DepartmentID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblDepartments",
        "departmentID"
      ]
    },
    {
      "name": "positionID",
      "label": "PositionID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblPositions",
        "positionID"
      ]
    },
    {
      "name": "startDate",
      "label": "StartDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "endDate",
      "label": "EndDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "employmentType",
      "label": "EmploymentType",
      "type": "text",
      "required": false,
      "maxLength": 30,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "salary",
      "label": "Salary",
      "type": "number",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "terminationReason",
      "label": "TerminationReason",
      "type": "text",
      "required": false,
      "maxLength": 255,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblEmploymentHistoryTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

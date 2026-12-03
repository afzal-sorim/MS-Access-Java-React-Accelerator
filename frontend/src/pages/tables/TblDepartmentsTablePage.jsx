import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblDepartmentsService';

const config = {
  "title": "tblDepartments",
  "route": "/data/tbl-departments",
  "key": "departmentID",
  "keyEditable": false,
  "fields": [
    {
      "name": "departmentID",
      "label": "DepartmentID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "organizationID",
      "label": "OrganizationID",
      "type": "integer",
      "required": true,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblOrganizations",
        "organizationID"
      ]
    },
    {
      "name": "departmentName",
      "label": "DepartmentName",
      "type": "text",
      "required": true,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "departmentHead",
      "label": "DepartmentHead",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblPeople",
        "personID"
      ]
    },
    {
      "name": "budget",
      "label": "Budget",
      "type": "number",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "isActive",
      "label": "IsActive",
      "type": "boolean",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblDepartmentsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

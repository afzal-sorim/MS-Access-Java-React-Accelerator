import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblPeopleService';

const config = {
  "title": "tblPeople",
  "route": "/data/tbl-people",
  "key": "personID",
  "keyEditable": false,
  "fields": [
    {
      "name": "personID",
      "label": "PersonID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "firstName",
      "label": "FirstName",
      "type": "text",
      "required": true,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "lastName",
      "label": "LastName",
      "type": "text",
      "required": true,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "middleName",
      "label": "MiddleName",
      "type": "text",
      "required": false,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "preferredName",
      "label": "PreferredName",
      "type": "text",
      "required": false,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "dateOfBirth",
      "label": "DateOfBirth",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "gender",
      "label": "Gender",
      "type": "text",
      "required": false,
      "maxLength": 20,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "nationalID",
      "label": "NationalID",
      "type": "text",
      "required": false,
      "maxLength": 30,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "maritalStatus",
      "label": "MaritalStatus",
      "type": "text",
      "required": false,
      "maxLength": 20,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "photoPath",
      "label": "PhotoPath",
      "type": "text",
      "required": false,
      "maxLength": 255,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "jobTitle",
      "label": "JobTitle",
      "type": "text",
      "required": false,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "hireDate",
      "label": "HireDate",
      "type": "datetime",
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
      "name": "managerID",
      "label": "ManagerID",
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
      "name": "notes",
      "label": "Notes",
      "type": "textarea",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "createdDate",
      "label": "CreatedDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "modifiedDate",
      "label": "ModifiedDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblPeopleTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

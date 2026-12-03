import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblPositionsService';

const config = {
  "title": "tblPositions",
  "route": "/data/tbl-positions",
  "key": "positionID",
  "keyEditable": false,
  "fields": [
    {
      "name": "positionID",
      "label": "PositionID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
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
      "name": "positionTitle",
      "label": "PositionTitle",
      "type": "text",
      "required": true,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "minSalary",
      "label": "MinSalary",
      "type": "number",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "maxSalary",
      "label": "MaxSalary",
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

export default function TblPositionsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

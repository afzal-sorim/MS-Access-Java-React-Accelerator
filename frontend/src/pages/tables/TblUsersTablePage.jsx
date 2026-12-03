import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblUsersService';

const config = {
  "title": "tblUsers",
  "route": "/data/tbl-users",
  "key": "userID",
  "keyEditable": false,
  "fields": [
    {
      "name": "userID",
      "label": "UserID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "userName",
      "label": "UserName",
      "type": "text",
      "required": true,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "fullName",
      "label": "FullName",
      "type": "text",
      "required": false,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "emailAddress",
      "label": "EmailAddress",
      "type": "text",
      "required": false,
      "maxLength": 150,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "role",
      "label": "Role",
      "type": "text",
      "required": false,
      "maxLength": 30,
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

export default function TblUsersTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblGroupsService';

const config = {
  "title": "tblGroups",
  "route": "/data/tbl-groups",
  "key": "groupID",
  "keyEditable": false,
  "fields": [
    {
      "name": "groupID",
      "label": "GroupID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "groupName",
      "label": "GroupName",
      "type": "text",
      "required": true,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "description",
      "label": "Description",
      "type": "textarea",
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
      "name": "createdDate",
      "label": "CreatedDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblGroupsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

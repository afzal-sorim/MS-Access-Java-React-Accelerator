import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblGroupMembersService';

const config = {
  "title": "tblGroupMembers",
  "route": "/data/tbl-group-members",
  "key": "groupMemberID",
  "keyEditable": false,
  "fields": [
    {
      "name": "groupMemberID",
      "label": "GroupMemberID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "groupID",
      "label": "GroupID",
      "type": "integer",
      "required": true,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblGroups",
        "groupID"
      ]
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
      "name": "joinedDate",
      "label": "JoinedDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "role",
      "label": "Role",
      "type": "text",
      "required": false,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblGroupMembersTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

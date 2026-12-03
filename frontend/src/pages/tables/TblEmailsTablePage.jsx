import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblEmailsService';

const config = {
  "title": "tblEmails",
  "route": "/data/tbl-emails",
  "key": "emailID",
  "keyEditable": false,
  "fields": [
    {
      "name": "emailID",
      "label": "EmailID",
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
      "name": "emailTypeID",
      "label": "EmailTypeID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblEmailTypes",
        "emailTypeID"
      ]
    },
    {
      "name": "emailAddress",
      "label": "EmailAddress",
      "type": "text",
      "required": false,
      "maxLength": 255,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "isPrimary",
      "label": "IsPrimary",
      "type": "boolean",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblEmailsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

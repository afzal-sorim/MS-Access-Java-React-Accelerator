import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblEmergencyContactsService';

const config = {
  "title": "tblEmergencyContacts",
  "route": "/data/tbl-emergency-contacts",
  "key": "emergencyContactID",
  "keyEditable": false,
  "fields": [
    {
      "name": "emergencyContactID",
      "label": "EmergencyContactID",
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
      "name": "contactName",
      "label": "ContactName",
      "type": "text",
      "required": false,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "relationship",
      "label": "Relationship",
      "type": "text",
      "required": false,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "phoneNumber",
      "label": "PhoneNumber",
      "type": "text",
      "required": false,
      "maxLength": 30,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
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
    }
  ]
};

export default function TblEmergencyContactsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

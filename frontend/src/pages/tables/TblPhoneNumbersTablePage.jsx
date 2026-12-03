import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblPhoneNumbersService';

const config = {
  "title": "tblPhoneNumbers",
  "route": "/data/tbl-phone-numbers",
  "key": "phoneID",
  "keyEditable": false,
  "fields": [
    {
      "name": "phoneID",
      "label": "PhoneID",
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
      "name": "phoneTypeID",
      "label": "PhoneTypeID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblPhoneTypes",
        "phoneTypeID"
      ]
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
      "name": "extension",
      "label": "Extension",
      "type": "text",
      "required": false,
      "maxLength": 10,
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

export default function TblPhoneNumbersTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

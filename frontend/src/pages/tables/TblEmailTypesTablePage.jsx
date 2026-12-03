import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblEmailTypesService';

const config = {
  "title": "tblEmailTypes",
  "route": "/data/tbl-email-types",
  "key": "emailTypeID",
  "keyEditable": false,
  "fields": [
    {
      "name": "emailTypeID",
      "label": "EmailTypeID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "typeName",
      "label": "TypeName",
      "type": "text",
      "required": true,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblEmailTypesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

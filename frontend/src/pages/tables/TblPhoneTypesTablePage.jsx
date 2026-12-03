import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblPhoneTypesService';

const config = {
  "title": "tblPhoneTypes",
  "route": "/data/tbl-phone-types",
  "key": "phoneTypeID",
  "keyEditable": false,
  "fields": [
    {
      "name": "phoneTypeID",
      "label": "PhoneTypeID",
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

export default function TblPhoneTypesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

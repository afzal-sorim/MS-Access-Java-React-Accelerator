import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblAddressTypesService';

const config = {
  "title": "tblAddressTypes",
  "route": "/data/tbl-address-types",
  "key": "addressTypeID",
  "keyEditable": false,
  "fields": [
    {
      "name": "addressTypeID",
      "label": "AddressTypeID",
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

export default function TblAddressTypesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

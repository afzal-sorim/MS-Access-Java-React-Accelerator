import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblCountriesService';

const config = {
  "title": "tblCountries",
  "route": "/data/tbl-countries",
  "key": "countryID",
  "keyEditable": false,
  "fields": [
    {
      "name": "countryID",
      "label": "CountryID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "countryName",
      "label": "CountryName",
      "type": "text",
      "required": true,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "countryCode",
      "label": "CountryCode",
      "type": "text",
      "required": false,
      "maxLength": 3,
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

export default function TblCountriesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblStatesService';

const config = {
  "title": "tblStates",
  "route": "/data/tbl-states",
  "key": "stateID",
  "keyEditable": false,
  "fields": [
    {
      "name": "stateID",
      "label": "StateID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "countryID",
      "label": "CountryID",
      "type": "integer",
      "required": true,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblCountries",
        "countryID"
      ]
    },
    {
      "name": "stateName",
      "label": "StateName",
      "type": "text",
      "required": true,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "stateCode",
      "label": "StateCode",
      "type": "text",
      "required": false,
      "maxLength": 10,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblStatesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

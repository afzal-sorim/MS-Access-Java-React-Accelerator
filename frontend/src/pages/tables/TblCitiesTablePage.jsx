import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblCitiesService';

const config = {
  "title": "tblCities",
  "route": "/data/tbl-cities",
  "key": "cityID",
  "keyEditable": false,
  "fields": [
    {
      "name": "cityID",
      "label": "CityID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "stateID",
      "label": "StateID",
      "type": "integer",
      "required": true,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblStates",
        "stateID"
      ]
    },
    {
      "name": "cityName",
      "label": "CityName",
      "type": "text",
      "required": true,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblCitiesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

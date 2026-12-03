import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblAddressesService';

const config = {
  "title": "tblAddresses",
  "route": "/data/tbl-addresses",
  "key": "addressID",
  "keyEditable": false,
  "fields": [
    {
      "name": "addressID",
      "label": "AddressID",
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
      "name": "addressTypeID",
      "label": "AddressTypeID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblAddressTypes",
        "addressTypeID"
      ]
    },
    {
      "name": "addressLine1",
      "label": "AddressLine1",
      "type": "text",
      "required": false,
      "maxLength": 255,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "addressLine2",
      "label": "AddressLine2",
      "type": "text",
      "required": false,
      "maxLength": 255,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "cityID",
      "label": "CityID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblCities",
        "cityID"
      ]
    },
    {
      "name": "stateID",
      "label": "StateID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblStates",
        "stateID"
      ]
    },
    {
      "name": "countryID",
      "label": "CountryID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblCountries",
        "countryID"
      ]
    },
    {
      "name": "postalCode",
      "label": "PostalCode",
      "type": "text",
      "required": false,
      "maxLength": 20,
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

export default function TblAddressesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

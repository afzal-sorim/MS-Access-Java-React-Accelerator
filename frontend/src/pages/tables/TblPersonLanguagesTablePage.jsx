import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblPersonLanguagesService';

const config = {
  "title": "tblPersonLanguages",
  "route": "/data/tbl-person-languages",
  "key": "personLanguageID",
  "keyEditable": false,
  "fields": [
    {
      "name": "personLanguageID",
      "label": "PersonLanguageID",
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
      "name": "languageID",
      "label": "LanguageID",
      "type": "integer",
      "required": true,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblLanguages",
        "languageID"
      ]
    },
    {
      "name": "fluency",
      "label": "Fluency",
      "type": "text",
      "required": false,
      "maxLength": 20,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblPersonLanguagesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

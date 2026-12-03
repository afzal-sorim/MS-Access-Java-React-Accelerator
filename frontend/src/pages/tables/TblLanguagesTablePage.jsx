import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblLanguagesService';

const config = {
  "title": "tblLanguages",
  "route": "/data/tbl-languages",
  "key": "languageID",
  "keyEditable": false,
  "fields": [
    {
      "name": "languageID",
      "label": "LanguageID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "languageName",
      "label": "LanguageName",
      "type": "text",
      "required": true,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "nativeName",
      "label": "NativeName",
      "type": "text",
      "required": false,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblLanguagesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

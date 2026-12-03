import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblDocumentsService';

const config = {
  "title": "tblDocuments",
  "route": "/data/tbl-documents",
  "key": "documentID",
  "keyEditable": false,
  "fields": [
    {
      "name": "documentID",
      "label": "DocumentID",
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
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblPeople",
        "personID"
      ]
    },
    {
      "name": "documentName",
      "label": "DocumentName",
      "type": "text",
      "required": false,
      "maxLength": 150,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "category",
      "label": "Category",
      "type": "text",
      "required": false,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "filePath",
      "label": "FilePath",
      "type": "text",
      "required": false,
      "maxLength": 255,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "uploadDate",
      "label": "UploadDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "expiryDate",
      "label": "ExpiryDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblDocumentsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

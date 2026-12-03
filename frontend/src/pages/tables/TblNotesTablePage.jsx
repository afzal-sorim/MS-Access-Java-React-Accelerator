import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblNotesService';

const config = {
  "title": "tblNotes",
  "route": "/data/tbl-notes",
  "key": "noteID",
  "keyEditable": false,
  "fields": [
    {
      "name": "noteID",
      "label": "NoteID",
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
      "name": "subject",
      "label": "Subject",
      "type": "text",
      "required": false,
      "maxLength": 150,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "noteText",
      "label": "NoteText",
      "type": "textarea",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "author",
      "label": "Author",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblUsers",
        "userID"
      ]
    },
    {
      "name": "createdDate",
      "label": "CreatedDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblNotesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

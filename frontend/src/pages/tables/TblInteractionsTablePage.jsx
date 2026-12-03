import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblInteractionsService';

const config = {
  "title": "tblInteractions",
  "route": "/data/tbl-interactions",
  "key": "interactionID",
  "keyEditable": false,
  "fields": [
    {
      "name": "interactionID",
      "label": "InteractionID",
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
      "name": "interactionDate",
      "label": "InteractionDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "interactionType",
      "label": "InteractionType",
      "type": "text",
      "required": false,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "summary",
      "label": "Summary",
      "type": "text",
      "required": false,
      "maxLength": 255,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "details",
      "label": "Details",
      "type": "textarea",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "followUpRequired",
      "label": "FollowUpRequired",
      "type": "boolean",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblInteractionsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

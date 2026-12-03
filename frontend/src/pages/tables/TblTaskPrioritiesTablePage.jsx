import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblTaskPrioritiesService';

const config = {
  "title": "tblTaskPriorities",
  "route": "/data/tbl-task-priorities",
  "key": "priorityID",
  "keyEditable": false,
  "fields": [
    {
      "name": "priorityID",
      "label": "PriorityID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "priorityName",
      "label": "PriorityName",
      "type": "text",
      "required": true,
      "maxLength": 30,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "color",
      "label": "Color",
      "type": "text",
      "required": false,
      "maxLength": 10,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblTaskPrioritiesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

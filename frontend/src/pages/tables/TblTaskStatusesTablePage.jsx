import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblTaskStatusesService';

const config = {
  "title": "tblTaskStatuses",
  "route": "/data/tbl-task-statuses",
  "key": "statusID",
  "keyEditable": false,
  "fields": [
    {
      "name": "statusID",
      "label": "StatusID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "statusName",
      "label": "StatusName",
      "type": "text",
      "required": true,
      "maxLength": 30,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblTaskStatusesTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

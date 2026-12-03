import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblAuditLogService';

const config = {
  "title": "tblAuditLog",
  "route": "/data/tbl-audit-log",
  "key": "auditID",
  "keyEditable": false,
  "fields": [
    {
      "name": "auditID",
      "label": "AuditID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "tableName",
      "label": "TableName",
      "type": "text",
      "required": false,
      "maxLength": 50,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "recordID",
      "label": "RecordID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "action",
      "label": "Action",
      "type": "text",
      "required": false,
      "maxLength": 20,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "changedBy",
      "label": "ChangedBy",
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
      "name": "changeDate",
      "label": "ChangeDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "oldValue",
      "label": "OldValue",
      "type": "textarea",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "newValue",
      "label": "NewValue",
      "type": "textarea",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblAuditLogTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

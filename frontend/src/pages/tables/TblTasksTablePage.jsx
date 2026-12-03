import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblTasksService';

const config = {
  "title": "tblTasks",
  "route": "/data/tbl-tasks",
  "key": "taskID",
  "keyEditable": false,
  "fields": [
    {
      "name": "taskID",
      "label": "TaskID",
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
      "name": "title",
      "label": "Title",
      "type": "text",
      "required": true,
      "maxLength": 150,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "description",
      "label": "Description",
      "type": "textarea",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "dueDate",
      "label": "DueDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "priorityID",
      "label": "PriorityID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblTaskPriorities",
        "priorityID"
      ]
    },
    {
      "name": "statusID",
      "label": "StatusID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblTaskStatuses",
        "statusID"
      ]
    },
    {
      "name": "assignedTo",
      "label": "AssignedTo",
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
    },
    {
      "name": "completedDate",
      "label": "CompletedDate",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblTasksTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblAppointmentsService';

const config = {
  "title": "tblAppointments",
  "route": "/data/tbl-appointments",
  "key": "appointmentID",
  "keyEditable": false,
  "fields": [
    {
      "name": "appointmentID",
      "label": "AppointmentID",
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
      "required": false,
      "maxLength": 150,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "location",
      "label": "Location",
      "type": "text",
      "required": false,
      "maxLength": 150,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "startDateTime",
      "label": "StartDateTime",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "endDateTime",
      "label": "EndDateTime",
      "type": "datetime",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "notes",
      "label": "Notes",
      "type": "textarea",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblAppointmentsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

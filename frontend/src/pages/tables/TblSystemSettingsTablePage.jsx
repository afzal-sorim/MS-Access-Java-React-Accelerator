import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblSystemSettingsService';

const config = {
  "title": "tblSystemSettings",
  "route": "/data/tbl-system-settings",
  "key": "settingID",
  "keyEditable": false,
  "fields": [
    {
      "name": "settingID",
      "label": "SettingID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "settingName",
      "label": "SettingName",
      "type": "text",
      "required": true,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "settingValue",
      "label": "SettingValue",
      "type": "text",
      "required": false,
      "maxLength": 255,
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
    }
  ]
};

export default function TblSystemSettingsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

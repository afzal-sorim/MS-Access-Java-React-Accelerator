import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblOrganizationsService';

const config = {
  "title": "tblOrganizations",
  "route": "/data/tbl-organizations",
  "key": "organizationID",
  "keyEditable": false,
  "fields": [
    {
      "name": "organizationID",
      "label": "OrganizationID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "organizationName",
      "label": "OrganizationName",
      "type": "text",
      "required": true,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "industry",
      "label": "Industry",
      "type": "text",
      "required": false,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "website",
      "label": "Website",
      "type": "text",
      "required": false,
      "maxLength": 255,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "parentOrganizationID",
      "label": "ParentOrganizationID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblOrganizations",
        "organizationID"
      ]
    },
    {
      "name": "isActive",
      "label": "IsActive",
      "type": "boolean",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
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

export default function TblOrganizationsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

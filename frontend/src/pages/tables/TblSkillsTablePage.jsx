import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblSkillsService';

const config = {
  "title": "tblSkills",
  "route": "/data/tbl-skills",
  "key": "skillID",
  "keyEditable": false,
  "fields": [
    {
      "name": "skillID",
      "label": "SkillID",
      "type": "integer",
      "required": false,
      "maxLength": null,
      "readOnly": true,
      "isKey": true,
      "readFrom": null
    },
    {
      "name": "skillName",
      "label": "SkillName",
      "type": "text",
      "required": true,
      "maxLength": 100,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "skillCategory",
      "label": "SkillCategory",
      "type": "text",
      "required": false,
      "maxLength": 50,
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

export default function TblSkillsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

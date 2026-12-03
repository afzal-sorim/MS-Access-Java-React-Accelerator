import React from 'react';
import EntityCrudPage from '../../components/common/EntityCrudPage';
import * as service from '../../services/TblPersonSkillsService';

const config = {
  "title": "tblPersonSkills",
  "route": "/data/tbl-person-skills",
  "key": "personSkillID",
  "keyEditable": false,
  "fields": [
    {
      "name": "personSkillID",
      "label": "PersonSkillID",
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
      "required": true,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblPeople",
        "personID"
      ]
    },
    {
      "name": "skillID",
      "label": "SkillID",
      "type": "integer",
      "required": true,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": [
        "tblSkills",
        "skillID"
      ]
    },
    {
      "name": "proficiencyLevel",
      "label": "ProficiencyLevel",
      "type": "text",
      "required": false,
      "maxLength": 20,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "yearsExperience",
      "label": "YearsExperience",
      "type": "number",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    },
    {
      "name": "certified",
      "label": "Certified",
      "type": "boolean",
      "required": false,
      "maxLength": null,
      "readOnly": false,
      "isKey": false,
      "readFrom": null
    }
  ]
};

export default function TblPersonSkillsTablePage() {
  return <EntityCrudPage config={config} service={service} />;
}

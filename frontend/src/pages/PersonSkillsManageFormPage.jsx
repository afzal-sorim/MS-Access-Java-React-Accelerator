import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblPersonSkillsService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './PersonSkillsManagePage.module.css';

const FK_FLATTEN = [{ dto: 'personID', rel: 'tblPeople', key: 'personID' }, { dto: 'skillID', rel: 'tblSkills', key: 'skillID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function PersonSkillsManageFormPage() {
    const { id } = useParams();
    const navigate = useNavigate();
    const isEdit = Boolean(id) && id !== 'new';
    const [formData, setFormData] = useState({});
    const [loading, setLoading] = useState(isEdit);
    const [error, setError] = useState(null);
    const [errors, setErrors] = useState({});
    const [submitError, setSubmitError] = useState(null);

    useEffect(() => {
        if (isEdit) {
            getById(id)
                .then(data => setFormData(flattenForeignKeys(data)))
                .catch(err => setError(err.message))
                .finally(() => setLoading(false));
        }
    }, [id, isEdit]);

    const validate = (data) => {
        const errors = {};
        const empty = (x) => x === null || x === undefined || x === '';
        { const val = data["personID"];
            if (empty(val)) errors["personID"] = "Combo2 is required";
        }
        { const val = data["skillID"];
            if (empty(val)) errors["skillID"] = "Combo4 is required";
        }
        { const val = data["proficiencyLevel"];
            if (!empty(val) && String(val).length > 20) errors["proficiencyLevel"] = "Text6 must be at most 20 characters";
        }
        { const val = data["yearsExperience"];
            if (!empty(val) && !Number.isFinite(Number(val))) errors["yearsExperience"] = "Text8 must be a number";
        }
        return errors;
    };

    const handleChange = (e) => {
        const { name, value, type, checked } = e.target;
        setFormData(prev => ({
            ...prev,
            [name]: type === 'checkbox' ? checked : value
        }));
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setSubmitError(null);
        const validationErrors = validate(formData);
        setErrors(validationErrors);
        if (Object.keys(validationErrors).length > 0) return;
        try {
            if (isEdit) await update(id, formData);
            else await create(formData);
            navigate('/person-skills-manage');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} personskillsmanage-form`}>
            <PageHeader title={isEdit ? 'Edit People Manager - Person Skills' : 'Add People Manager - Person Skills'} />
            {submitError && <ErrorMessage message={submitError} />}
            <form onSubmit={handleSubmit} noValidate>

                <FormField
                    label="Combo2"
                    name="personID"
                    type="select"
                    value={formData.personID}
                    onChange={handleChange} disabled error={errors['personID']} required
                />

                <FormField
                    label="Combo4"
                    name="skillID"
                    type="select"
                    value={formData.skillID}
                    onChange={handleChange} disabled error={errors['skillID']} required
                />

                <FormField
                    label="Text6"
                    name="proficiencyLevel"
                    type="text"
                    value={formData.proficiencyLevel}
                    onChange={handleChange} error={errors['proficiencyLevel']}
                />

                <FormField
                    label="Text8"
                    name="yearsExperience"
                    type="number"
                    value={formData.yearsExperience}
                    onChange={handleChange} error={errors['yearsExperience']}
                />

                <FormField
                    label="Check10"
                    name="certified"
                    type="checkbox"
                    value={formData.certified}
                    onChange={handleChange}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/person-skills-manage`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

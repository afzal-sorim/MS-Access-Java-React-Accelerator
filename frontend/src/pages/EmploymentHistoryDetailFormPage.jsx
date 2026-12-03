import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblEmploymentHistoryService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './EmploymentHistoryDetailPage.module.css';

const FK_FLATTEN = [{ dto: 'departmentID', rel: 'tblDepartments', key: 'departmentID' }, { dto: 'organizationID', rel: 'tblOrganizations', key: 'organizationID' }, { dto: 'personID', rel: 'tblPeople', key: 'personID' }, { dto: 'positionID', rel: 'tblPositions', key: 'positionID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function EmploymentHistoryDetailFormPage() {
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
        { const val = data["startDate"];
            if (!empty(val) && Number.isNaN(Date.parse(val))) errors["startDate"] = "Text10 must be a valid date";
        }
        { const val = data["endDate"];
            if (!empty(val) && Number.isNaN(Date.parse(val))) errors["endDate"] = "Text12 must be a valid date";
        }
        { const val = data["employmentType"];
            if (!empty(val) && String(val).length > 30) errors["employmentType"] = "Text14 must be at most 30 characters";
        }
        { const val = data["salary"];
            if (!empty(val) && !Number.isFinite(Number(val))) errors["salary"] = "Text16 must be a number";
        }
        { const val = data["terminationReason"];
            if (!empty(val) && String(val).length > 255) errors["terminationReason"] = "Text18 must be at most 255 characters";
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
            navigate('/employment-history-detail');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} employmenthistorydetail-form`}>
            <PageHeader title={isEdit ? 'Edit People Manager - Employment History Detail' : 'Add People Manager - Employment History Detail'} />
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
                    name="organizationID"
                    type="select"
                    value={formData.organizationID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Combo6"
                    name="departmentID"
                    type="select"
                    value={formData.departmentID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Combo8"
                    name="positionID"
                    type="select"
                    value={formData.positionID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Text10"
                    name="startDate"
                    type="date"
                    value={formData.startDate}
                    onChange={handleChange} error={errors['startDate']}
                />

                <FormField
                    label="Text12"
                    name="endDate"
                    type="date"
                    value={formData.endDate}
                    onChange={handleChange} error={errors['endDate']}
                />

                <FormField
                    label="Text14"
                    name="employmentType"
                    type="text"
                    value={formData.employmentType}
                    onChange={handleChange} error={errors['employmentType']}
                />

                <FormField
                    label="Text16"
                    name="salary"
                    type="number"
                    value={formData.salary}
                    onChange={handleChange} error={errors['salary']}
                />

                <FormField
                    label="Text18"
                    name="terminationReason"
                    type="text"
                    value={formData.terminationReason}
                    onChange={handleChange} error={errors['terminationReason']}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/employment-history-detail`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

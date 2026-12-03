import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblDepartmentsService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './SOrgDepartmentsPage.module.css';

const FK_FLATTEN = [{ dto: 'departmentHead', rel: 'tblPeople', key: 'personID' }, { dto: 'organizationID', rel: 'tblOrganizations', key: 'organizationID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function SOrgDepartmentsFormPage() {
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
        { const val = data["departmentName"];
            if (empty(val)) errors["departmentName"] = "Text1 is required";
            else if (!empty(val) && String(val).length > 100) errors["departmentName"] = "Text1 must be at most 100 characters";
        }
        { const val = data["budget"];
            if (!empty(val) && !Number.isFinite(Number(val))) errors["budget"] = "Text5 must be a number";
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
            navigate('/s-org-departments');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} sorgdepartments-form`}>
            <PageHeader title={isEdit ? 'Edit Departments' : 'Add Departments'} />
            {submitError && <ErrorMessage message={submitError} />}
            <form onSubmit={handleSubmit} noValidate>

                <FormField
                    label="Text1"
                    name="departmentName"
                    type="text"
                    value={formData.departmentName}
                    onChange={handleChange} error={errors['departmentName']} required
                />

                <FormField
                    label="Combo3"
                    name="departmentHead"
                    type="select"
                    value={formData.departmentHead}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Text5"
                    name="budget"
                    type="number"
                    value={formData.budget}
                    onChange={handleChange} error={errors['budget']}
                />

                <FormField
                    label="Check7"
                    name="isActive"
                    type="checkbox"
                    value={formData.isActive}
                    onChange={handleChange}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/s-org-departments`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

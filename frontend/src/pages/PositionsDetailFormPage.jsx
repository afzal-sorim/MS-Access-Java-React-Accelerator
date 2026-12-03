import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblPositionsService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './PositionsDetailPage.module.css';

const FK_FLATTEN = [{ dto: 'departmentID', rel: 'tblDepartments', key: 'departmentID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function PositionsDetailFormPage() {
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
        { const val = data["positionTitle"];
            if (empty(val)) errors["positionTitle"] = "Text4 is required";
            else if (!empty(val) && String(val).length > 100) errors["positionTitle"] = "Text4 must be at most 100 characters";
        }
        { const val = data["minSalary"];
            if (!empty(val) && !Number.isFinite(Number(val))) errors["minSalary"] = "Text6 must be a number";
        }
        { const val = data["maxSalary"];
            if (!empty(val) && !Number.isFinite(Number(val))) errors["maxSalary"] = "Text8 must be a number";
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
            navigate('/positions-detail');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} positionsdetail-form`}>
            <PageHeader title={isEdit ? 'Edit People Manager - Position Detail' : 'Add People Manager - Position Detail'} />
            {submitError && <ErrorMessage message={submitError} />}
            <form onSubmit={handleSubmit} noValidate>

                <FormField
                    label="Combo2"
                    name="departmentID"
                    type="select"
                    value={formData.departmentID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Text4"
                    name="positionTitle"
                    type="text"
                    value={formData.positionTitle}
                    onChange={handleChange} error={errors['positionTitle']} required
                />

                <FormField
                    label="Text6"
                    name="minSalary"
                    type="number"
                    value={formData.minSalary}
                    onChange={handleChange} error={errors['minSalary']}
                />

                <FormField
                    label="Text8"
                    name="maxSalary"
                    type="number"
                    value={formData.maxSalary}
                    onChange={handleChange} error={errors['maxSalary']}
                />

                <FormField
                    label="Check10"
                    name="isActive"
                    type="checkbox"
                    value={formData.isActive}
                    onChange={handleChange}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/positions-detail`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

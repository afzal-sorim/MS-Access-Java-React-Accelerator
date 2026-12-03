import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblSystemSettingsService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './SystemSettingsPage.module.css';


export default function SystemSettingsFormPage() {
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
                .then(data => setFormData(data))
                .catch(err => setError(err.message))
                .finally(() => setLoading(false));
        }
    }, [id, isEdit]);

    const validate = (data) => {
        const errors = {};
        const empty = (x) => x === null || x === undefined || x === '';
        { const val = data["settingName"];
            if (empty(val)) errors["settingName"] = "Text2 is required";
            else if (!empty(val) && String(val).length > 100) errors["settingName"] = "Text2 must be at most 100 characters";
        }
        { const val = data["settingValue"];
            if (!empty(val) && String(val).length > 255) errors["settingValue"] = "Text4 must be at most 255 characters";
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
            navigate('/system-settings');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} systemsettings-form`}>
            <PageHeader title={isEdit ? 'Edit People Manager - System Settings' : 'Add People Manager - System Settings'} />
            {submitError && <ErrorMessage message={submitError} />}
            <form onSubmit={handleSubmit} noValidate>

                <FormField
                    label="Text2"
                    name="settingName"
                    type="text"
                    value={formData.settingName}
                    onChange={handleChange} error={errors['settingName']} required
                />

                <FormField
                    label="Text4"
                    name="settingValue"
                    type="text"
                    value={formData.settingValue}
                    onChange={handleChange} error={errors['settingValue']}
                />

                <FormField
                    label="Text6"
                    name="description"
                    type="textarea"
                    value={formData.description}
                    onChange={handleChange}
                    rows={4}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/system-settings`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

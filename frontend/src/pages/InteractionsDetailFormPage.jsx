import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblInteractionsService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './InteractionsDetailPage.module.css';

const FK_FLATTEN = [{ dto: 'personID', rel: 'tblPeople', key: 'personID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function InteractionsDetailFormPage() {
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
        { const val = data["interactionDate"];
            if (!empty(val) && Number.isNaN(Date.parse(val))) errors["interactionDate"] = "Text4 must be a valid date";
        }
        { const val = data["interactionType"];
            if (!empty(val) && String(val).length > 50) errors["interactionType"] = "Text6 must be at most 50 characters";
        }
        { const val = data["summary"];
            if (!empty(val) && String(val).length > 255) errors["summary"] = "Text8 must be at most 255 characters";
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
            navigate('/interactions-detail');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} interactionsdetail-form`}>
            <PageHeader title={isEdit ? 'Edit People Manager - Interaction Detail' : 'Add People Manager - Interaction Detail'} />
            {submitError && <ErrorMessage message={submitError} />}
            <form onSubmit={handleSubmit} noValidate>

                <FormField
                    label="Combo2"
                    name="personID"
                    type="select"
                    value={formData.personID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Text4"
                    name="interactionDate"
                    type="date"
                    value={formData.interactionDate}
                    onChange={handleChange} error={errors['interactionDate']}
                />

                <FormField
                    label="Text6"
                    name="interactionType"
                    type="text"
                    value={formData.interactionType}
                    onChange={handleChange} error={errors['interactionType']}
                />

                <FormField
                    label="Text8"
                    name="summary"
                    type="text"
                    value={formData.summary}
                    onChange={handleChange} error={errors['summary']}
                />

                <FormField
                    label="Text10"
                    name="details"
                    type="textarea"
                    value={formData.details}
                    onChange={handleChange}
                    rows={4}
                />

                <FormField
                    label="Check12"
                    name="followUpRequired"
                    type="checkbox"
                    value={formData.followUpRequired}
                    onChange={handleChange}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/interactions-detail`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

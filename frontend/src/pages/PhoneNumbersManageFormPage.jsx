import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblPhoneNumbersService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './PhoneNumbersManagePage.module.css';

const FK_FLATTEN = [{ dto: 'personID', rel: 'tblPeople', key: 'personID' }, { dto: 'phoneTypeID', rel: 'tblPhoneTypes', key: 'phoneTypeID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function PhoneNumbersManageFormPage() {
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
        { const val = data["phoneNumber"];
            if (!empty(val) && String(val).length > 30) errors["phoneNumber"] = "Text6 must be at most 30 characters";
        }
        { const val = data["extension"];
            if (!empty(val) && String(val).length > 10) errors["extension"] = "Text8 must be at most 10 characters";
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
            navigate('/phone-numbers-manage');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} phonenumbersmanage-form`}>
            <PageHeader title={isEdit ? 'Edit People Manager - Phone Numbers' : 'Add People Manager - Phone Numbers'} />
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
                    name="phoneTypeID"
                    type="select"
                    value={formData.phoneTypeID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Text6"
                    name="phoneNumber"
                    type="text"
                    value={formData.phoneNumber}
                    onChange={handleChange} error={errors['phoneNumber']}
                />

                <FormField
                    label="Text8"
                    name="extension"
                    type="text"
                    value={formData.extension}
                    onChange={handleChange} error={errors['extension']}
                />

                <FormField
                    label="Check10"
                    name="isPrimary"
                    type="checkbox"
                    value={formData.isPrimary}
                    onChange={handleChange}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/phone-numbers-manage`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

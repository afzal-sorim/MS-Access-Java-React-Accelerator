import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblEmergencyContactsService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './EmergencyContactsManagePage.module.css';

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

export default function EmergencyContactsManageFormPage() {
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
        { const val = data["contactName"];
            if (!empty(val) && String(val).length > 100) errors["contactName"] = "Text4 must be at most 100 characters";
        }
        { const val = data["relationship"];
            if (!empty(val) && String(val).length > 50) errors["relationship"] = "Text6 must be at most 50 characters";
        }
        { const val = data["phoneNumber"];
            if (!empty(val) && String(val).length > 30) errors["phoneNumber"] = "Text8 must be at most 30 characters";
        }
        { const val = data["emailAddress"];
            if (!empty(val) && String(val).length > 255) errors["emailAddress"] = "Text10 must be at most 255 characters";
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
            navigate('/emergency-contacts-manage');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} emergencycontactsmanage-form`}>
            <PageHeader title={isEdit ? 'Edit People Manager - Emergency Contacts' : 'Add People Manager - Emergency Contacts'} />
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
                    label="Text4"
                    name="contactName"
                    type="text"
                    value={formData.contactName}
                    onChange={handleChange} error={errors['contactName']}
                />

                <FormField
                    label="Text6"
                    name="relationship"
                    type="text"
                    value={formData.relationship}
                    onChange={handleChange} error={errors['relationship']}
                />

                <FormField
                    label="Text8"
                    name="phoneNumber"
                    type="text"
                    value={formData.phoneNumber}
                    onChange={handleChange} error={errors['phoneNumber']}
                />

                <FormField
                    label="Text10"
                    name="emailAddress"
                    type="text"
                    value={formData.emailAddress}
                    onChange={handleChange} error={errors['emailAddress']}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/emergency-contacts-manage`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

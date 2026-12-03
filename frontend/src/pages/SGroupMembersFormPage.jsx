import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblGroupMembersService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './SGroupMembersPage.module.css';

const FK_FLATTEN = [{ dto: 'groupID', rel: 'tblGroups', key: 'groupID' }, { dto: 'personID', rel: 'tblPeople', key: 'personID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function SGroupMembersFormPage() {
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
            if (empty(val)) errors["personID"] = "Combo1 is required";
        }
        { const val = data["role"];
            if (!empty(val) && String(val).length > 50) errors["role"] = "Text3 must be at most 50 characters";
        }
        { const val = data["joinedDate"];
            if (!empty(val) && Number.isNaN(Date.parse(val))) errors["joinedDate"] = "Text5 must be a valid date";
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
            navigate('/s-group-members');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} sgroupmembers-form`}>
            <PageHeader title={isEdit ? 'Edit Members' : 'Add Members'} />
            {submitError && <ErrorMessage message={submitError} />}
            <form onSubmit={handleSubmit} noValidate>

                <FormField
                    label="Combo1"
                    name="personID"
                    type="select"
                    value={formData.personID}
                    onChange={handleChange} disabled error={errors['personID']} required
                />

                <FormField
                    label="Text3"
                    name="role"
                    type="text"
                    value={formData.role}
                    onChange={handleChange} error={errors['role']}
                />

                <FormField
                    label="Text5"
                    name="joinedDate"
                    type="date"
                    value={formData.joinedDate}
                    onChange={handleChange} error={errors['joinedDate']}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/s-group-members`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblTasksService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './SPersonTasksPage.module.css';

const FK_FLATTEN = [{ dto: 'assignedTo', rel: 'tblUsers', key: 'userID' }, { dto: 'personID', rel: 'tblPeople', key: 'personID' }, { dto: 'priorityID', rel: 'tblTaskPriorities', key: 'priorityID' }, { dto: 'statusID', rel: 'tblTaskStatuses', key: 'statusID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function SPersonTasksFormPage() {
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
        { const val = data["title"];
            if (empty(val)) errors["title"] = "Text1 is required";
            else if (!empty(val) && String(val).length > 150) errors["title"] = "Text1 must be at most 150 characters";
        }
        { const val = data["dueDate"];
            if (!empty(val) && Number.isNaN(Date.parse(val))) errors["dueDate"] = "Text3 must be a valid date";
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
            navigate('/s-person-tasks');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} spersontasks-form`}>
            <PageHeader title={isEdit ? 'Edit Tasks' : 'Add Tasks'} />
            {submitError && <ErrorMessage message={submitError} />}
            <form onSubmit={handleSubmit} noValidate>

                <FormField
                    label="Text1"
                    name="title"
                    type="text"
                    value={formData.title}
                    onChange={handleChange} error={errors['title']} required
                />

                <FormField
                    label="Text3"
                    name="dueDate"
                    type="date"
                    value={formData.dueDate}
                    onChange={handleChange} error={errors['dueDate']}
                />

                <FormField
                    label="Combo5"
                    name="priorityID"
                    type="select"
                    value={formData.priorityID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Combo7"
                    name="statusID"
                    type="select"
                    value={formData.statusID}
                    onChange={handleChange} disabled
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/s-person-tasks`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

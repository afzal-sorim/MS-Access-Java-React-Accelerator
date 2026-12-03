import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblAppointmentsService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './AppointmentsListPage.module.css';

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

export default function AppointmentsListFormPage() {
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
            if (!empty(val) && String(val).length > 150) errors["title"] = "Text2 must be at most 150 characters";
        }
        { const val = data["location"];
            if (!empty(val) && String(val).length > 150) errors["location"] = "Text4 must be at most 150 characters";
        }
        { const val = data["startDateTime"];
            if (!empty(val) && Number.isNaN(Date.parse(val))) errors["startDateTime"] = "Text6 must be a valid date";
        }
        { const val = data["endDateTime"];
            if (!empty(val) && Number.isNaN(Date.parse(val))) errors["endDateTime"] = "Text8 must be a valid date";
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
            navigate('/appointments-list');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} appointmentslist-form`}>
            <PageHeader title={isEdit ? 'Edit Appointments' : 'Add Appointments'} />
            <section className="form-static-text" style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderLeft: '4px solid #1762b5', borderRadius: 10, padding: '14px 18px', margin: '0 0 18px', lineHeight: 1.6 }}>
            {[
                "Title",
                "Location",
                "Start Date Time",
                "End Date Time"
            ].map((t, i) => (
                <p key={i} style={{ margin: i ? '10px 0 0' : 0, whiteSpace: 'pre-line', color: '#1e293b', fontSize: 15 }}>{t}</p>
            ))}
            </section>
            {submitError && <ErrorMessage message={submitError} />}
            <form onSubmit={handleSubmit} noValidate>

                <FormField
                    label="Text2"
                    name="title"
                    type="text"
                    value={formData.title}
                    onChange={handleChange} error={errors['title']}
                />

                <FormField
                    label="Text4"
                    name="location"
                    type="text"
                    value={formData.location}
                    onChange={handleChange} error={errors['location']}
                />

                <FormField
                    label="Text6"
                    name="startDateTime"
                    type="date"
                    value={formData.startDateTime}
                    onChange={handleChange} error={errors['startDateTime']}
                />

                <FormField
                    label="Text8"
                    name="endDateTime"
                    type="date"
                    value={formData.endDateTime}
                    onChange={handleChange} error={errors['endDateTime']}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/appointments-list`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

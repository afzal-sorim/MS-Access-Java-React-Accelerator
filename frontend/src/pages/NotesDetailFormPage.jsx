import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblNotesService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './NotesDetailPage.module.css';

const FK_FLATTEN = [{ dto: 'author', rel: 'tblUsers', key: 'userID' }, { dto: 'personID', rel: 'tblPeople', key: 'personID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function NotesDetailFormPage() {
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
        { const val = data["subject"];
            if (!empty(val) && String(val).length > 150) errors["subject"] = "Text4 must be at most 150 characters";
        }
        { const val = data["createdDate"];
            if (!empty(val) && Number.isNaN(Date.parse(val))) errors["createdDate"] = "Text10 must be a valid date";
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
            navigate('/notes-detail');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} notesdetail-form`}>
            <PageHeader title={isEdit ? 'Edit People Manager - Note Detail' : 'Add People Manager - Note Detail'} />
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
                    name="subject"
                    type="text"
                    value={formData.subject}
                    onChange={handleChange} error={errors['subject']}
                />

                <FormField
                    label="Text6"
                    name="noteText"
                    type="textarea"
                    value={formData.noteText}
                    onChange={handleChange}
                    rows={4}
                />

                <FormField
                    label="Combo8"
                    name="author"
                    type="select"
                    value={formData.author}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Text10"
                    name="createdDate"
                    type="date"
                    value={formData.createdDate}
                    onChange={handleChange} error={errors['createdDate']}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/notes-detail`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

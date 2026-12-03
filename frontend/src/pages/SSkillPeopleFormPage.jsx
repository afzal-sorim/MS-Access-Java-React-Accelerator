import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblPersonSkillsService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './SSkillPeoplePage.module.css';


export default function SSkillPeopleFormPage() {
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
        try {
            if (isEdit) await update(id, formData);
            else await create(formData);
            navigate('/s-skill-people');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} sskillpeople-form`}>
            <PageHeader title={isEdit ? 'Edit People' : 'Add People'} />
            {submitError && <ErrorMessage message={submitError} />}
            <form onSubmit={handleSubmit} noValidate>

                <FormField
                    label="Text1"
                    name="fullName"
                    type="text"
                    value={formData.fullName}
                    onChange={handleChange}
                />

                <FormField
                    label="Text3"
                    name="proficiencyLevel"
                    type="text"
                    value={formData.proficiencyLevel}
                    onChange={handleChange}
                />

                <FormField
                    label="Text5"
                    name="yearsExperience"
                    type="text"
                    value={formData.yearsExperience}
                    onChange={handleChange}
                />

                <FormField
                    label="Check7"
                    name="certified"
                    type="checkbox"
                    value={formData.certified}
                    onChange={handleChange}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/s-skill-people`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

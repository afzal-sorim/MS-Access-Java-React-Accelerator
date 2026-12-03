import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblStatesService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './StatesListPage.module.css';

const FK_FLATTEN = [{ dto: 'countryID', rel: 'tblCountries', key: 'countryID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function StatesListFormPage() {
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
        { const val = data["stateName"];
            if (empty(val)) errors["stateName"] = "Text2 is required";
            else if (!empty(val) && String(val).length > 100) errors["stateName"] = "Text2 must be at most 100 characters";
        }
        { const val = data["stateCode"];
            if (!empty(val) && String(val).length > 10) errors["stateCode"] = "Text4 must be at most 10 characters";
        }
        { const val = data["countryID"];
            if (empty(val)) errors["countryID"] = "Combo6 is required";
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
            navigate('/states-list');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} stateslist-form`}>
            <PageHeader title={isEdit ? 'Edit States / Provinces' : 'Add States / Provinces'} />
            <section className="form-static-text" style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderLeft: '4px solid #1762b5', borderRadius: 10, padding: '14px 18px', margin: '0 0 18px', lineHeight: 1.6 }}>
            {[
                "State Name",
                "State Code",
                "Country"
            ].map((t, i) => (
                <p key={i} style={{ margin: i ? '10px 0 0' : 0, whiteSpace: 'pre-line', color: '#1e293b', fontSize: 15 }}>{t}</p>
            ))}
            </section>
            {submitError && <ErrorMessage message={submitError} />}
            <form onSubmit={handleSubmit} noValidate>

                <FormField
                    label="Text2"
                    name="stateName"
                    type="text"
                    value={formData.stateName}
                    onChange={handleChange} error={errors['stateName']} required
                />

                <FormField
                    label="Text4"
                    name="stateCode"
                    type="text"
                    value={formData.stateCode}
                    onChange={handleChange} error={errors['stateCode']}
                />

                <FormField
                    label="Combo6"
                    name="countryID"
                    type="select"
                    value={formData.countryID}
                    onChange={handleChange} disabled error={errors['countryID']} required
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/states-list`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

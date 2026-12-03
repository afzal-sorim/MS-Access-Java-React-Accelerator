import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblAddressesService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './AddressesManagePage.module.css';

const FK_FLATTEN = [{ dto: 'addressTypeID', rel: 'tblAddressTypes', key: 'addressTypeID' }, { dto: 'cityID', rel: 'tblCities', key: 'cityID' }, { dto: 'countryID', rel: 'tblCountries', key: 'countryID' }, { dto: 'personID', rel: 'tblPeople', key: 'personID' }, { dto: 'stateID', rel: 'tblStates', key: 'stateID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function AddressesManageFormPage() {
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
        { const val = data["addressLine1"];
            if (!empty(val) && String(val).length > 255) errors["addressLine1"] = "Text6 must be at most 255 characters";
        }
        { const val = data["addressLine2"];
            if (!empty(val) && String(val).length > 255) errors["addressLine2"] = "Text8 must be at most 255 characters";
        }
        { const val = data["postalCode"];
            if (!empty(val) && String(val).length > 20) errors["postalCode"] = "Text16 must be at most 20 characters";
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
            navigate('/addresses-manage');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} addressesmanage-form`}>
            <PageHeader title={isEdit ? 'Edit People Manager - Addresses' : 'Add People Manager - Addresses'} />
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
                    name="addressTypeID"
                    type="select"
                    value={formData.addressTypeID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Text6"
                    name="addressLine1"
                    type="text"
                    value={formData.addressLine1}
                    onChange={handleChange} error={errors['addressLine1']}
                />

                <FormField
                    label="Text8"
                    name="addressLine2"
                    type="text"
                    value={formData.addressLine2}
                    onChange={handleChange} error={errors['addressLine2']}
                />

                <FormField
                    label="Combo10"
                    name="cityID"
                    type="select"
                    value={formData.cityID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Combo12"
                    name="stateID"
                    type="select"
                    value={formData.stateID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Combo14"
                    name="countryID"
                    type="select"
                    value={formData.countryID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Text16"
                    name="postalCode"
                    type="text"
                    value={formData.postalCode}
                    onChange={handleChange} error={errors['postalCode']}
                />

                <FormField
                    label="Check18"
                    name="isPrimary"
                    type="checkbox"
                    value={formData.isPrimary}
                    onChange={handleChange}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/addresses-manage`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

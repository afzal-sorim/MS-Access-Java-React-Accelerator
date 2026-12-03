import React, { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { getById, create, update } from '../services/TblPeopleService';
import PageHeader from '../components/common/PageHeader';
import FormField from '../components/common/FormField';
import Button from '../components/common/Button';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';

import styles from './PeopleDetailPage.module.css';

const FK_FLATTEN = [{ dto: 'departmentID', rel: 'tblDepartments', key: 'departmentID' }, { dto: 'managerID', rel: 'tblPeople', key: 'personID' }, { dto: 'organizationID', rel: 'tblOrganizations', key: 'organizationID' }, { dto: 'positionID', rel: 'tblPositions', key: 'positionID' }];
function flattenForeignKeys(record) {
    const out = { ...record };
    FK_FLATTEN.forEach(({ dto, rel, key }) => {
        if (out[dto] === undefined && out[rel] && typeof out[rel] === 'object') {
            out[dto] = out[rel][key];
        }
    });
    return out;
}

export default function PeopleDetailFormPage() {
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
        { const val = data["firstName"];
            if (empty(val)) errors["firstName"] = "Text2 is required";
            else if (!empty(val) && String(val).length > 50) errors["firstName"] = "Text2 must be at most 50 characters";
        }
        { const val = data["lastName"];
            if (empty(val)) errors["lastName"] = "Text4 is required";
            else if (!empty(val) && String(val).length > 50) errors["lastName"] = "Text4 must be at most 50 characters";
        }
        { const val = data["middleName"];
            if (!empty(val) && String(val).length > 50) errors["middleName"] = "Text6 must be at most 50 characters";
        }
        { const val = data["preferredName"];
            if (!empty(val) && String(val).length > 50) errors["preferredName"] = "Text8 must be at most 50 characters";
        }
        { const val = data["dateOfBirth"];
            if (!empty(val) && Number.isNaN(Date.parse(val))) errors["dateOfBirth"] = "Text10 must be a valid date";
        }
        { const val = data["gender"];
            if (!empty(val) && String(val).length > 20) errors["gender"] = "Text12 must be at most 20 characters";
        }
        { const val = data["nationalID"];
            if (!empty(val) && String(val).length > 30) errors["nationalID"] = "Text14 must be at most 30 characters";
        }
        { const val = data["maritalStatus"];
            if (!empty(val) && String(val).length > 20) errors["maritalStatus"] = "Text16 must be at most 20 characters";
        }
        { const val = data["jobTitle"];
            if (!empty(val) && String(val).length > 100) errors["jobTitle"] = "Text18 must be at most 100 characters";
        }
        { const val = data["hireDate"];
            if (!empty(val) && Number.isNaN(Date.parse(val))) errors["hireDate"] = "Text20 must be a valid date";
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
            navigate('/people-detail');
        } catch (err) {
            const body = err.response?.data;
            if (body?.errors) setErrors(body.errors);
            setSubmitError(body?.message || err.message);
        }
    };

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    return (
        <div className={`${styles.pageContainer} peopledetail-form`}>
            <PageHeader title={isEdit ? 'Edit People Manager - Person Detail' : 'Add People Manager - Person Detail'} />
            <section className="form-static-text" style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderLeft: '4px solid #1762b5', borderRadius: 10, padding: '14px 18px', margin: '0 0 18px', lineHeight: 1.6 }}>
            {[
                "Related Addresses",
                "Related Phone Numbers",
                "Related Email Addresses",
                "Notes",
                "Tasks"
            ].map((t, i) => (
                <p key={i} style={{ margin: i ? '10px 0 0' : 0, whiteSpace: 'pre-line', color: '#1e293b', fontSize: 15 }}>{t}</p>
            ))}
            </section>
            {submitError && <ErrorMessage message={submitError} />}
            <form onSubmit={handleSubmit} noValidate>

                <FormField
                    label="Text2"
                    name="firstName"
                    type="text"
                    value={formData.firstName}
                    onChange={handleChange} error={errors['firstName']} required
                />

                <FormField
                    label="Text4"
                    name="lastName"
                    type="text"
                    value={formData.lastName}
                    onChange={handleChange} error={errors['lastName']} required
                />

                <FormField
                    label="Text6"
                    name="middleName"
                    type="text"
                    value={formData.middleName}
                    onChange={handleChange} error={errors['middleName']}
                />

                <FormField
                    label="Text8"
                    name="preferredName"
                    type="text"
                    value={formData.preferredName}
                    onChange={handleChange} error={errors['preferredName']}
                />

                <FormField
                    label="Text10"
                    name="dateOfBirth"
                    type="date"
                    value={formData.dateOfBirth}
                    onChange={handleChange} error={errors['dateOfBirth']}
                />

                <FormField
                    label="Text12"
                    name="gender"
                    type="text"
                    value={formData.gender}
                    onChange={handleChange} error={errors['gender']}
                />

                <FormField
                    label="Text14"
                    name="nationalID"
                    type="text"
                    value={formData.nationalID}
                    onChange={handleChange} error={errors['nationalID']}
                />

                <FormField
                    label="Text16"
                    name="maritalStatus"
                    type="text"
                    value={formData.maritalStatus}
                    onChange={handleChange} error={errors['maritalStatus']}
                />

                <FormField
                    label="Text18"
                    name="jobTitle"
                    type="text"
                    value={formData.jobTitle}
                    onChange={handleChange} error={errors['jobTitle']}
                />

                <FormField
                    label="Text20"
                    name="hireDate"
                    type="date"
                    value={formData.hireDate}
                    onChange={handleChange} error={errors['hireDate']}
                />

                <FormField
                    label="Combo22"
                    name="organizationID"
                    type="select"
                    value={formData.organizationID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Combo24"
                    name="departmentID"
                    type="select"
                    value={formData.departmentID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Combo26"
                    name="positionID"
                    type="select"
                    value={formData.positionID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Combo28"
                    name="managerID"
                    type="select"
                    value={formData.managerID}
                    onChange={handleChange} disabled
                />

                <FormField
                    label="Check30"
                    name="isActive"
                    type="checkbox"
                    value={formData.isActive}
                    onChange={handleChange}
                />

                <FormField
                    label="Text32"
                    name="notes"
                    type="textarea"
                    value={formData.notes}
                    onChange={handleChange}
                    rows={4}
                />
                <div className="form-actions">
                    <Button type="submit">Save</Button>
                    <Button variant="secondary" onClick={() => navigate(`/people-detail`)}>Cancel</Button>
                </div>
            </form>
        </div>
    );
}

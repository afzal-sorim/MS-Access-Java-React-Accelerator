import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblEmergencyContactsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './EmergencyContactsManagePage.module.css';

export default function EmergencyContactsManagePage() {
    const navigate = useNavigate();
    const { data: emergencyContactsManage, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'contactName', label: 'Text4' },
        { key: 'relationship', label: 'Text6' },
        { key: 'phoneNumber', label: 'Text8' },
        { key: 'emailAddress', label: 'Text10' },
    ];

    return (
        <div className={`${styles.pageContainer} emergencycontactsmanage-page`}>
            <PageHeader title="People Manager - Emergency Contacts" />
            
            {!emergencyContactsManage || emergencyContactsManage.length === 0 ? (
                <EmptyState message="No emergencycontactsmanages found." />
            ) : (
                <DataTable 
                    data={emergencyContactsManage} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/emergency-contacts-manage/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/emergency-contacts-manage/new`)}>Add New</Button>
        </div>
    );
}

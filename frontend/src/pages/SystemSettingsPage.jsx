import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblSystemSettingsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './SystemSettingsPage.module.css';

export default function SystemSettingsPage() {
    const navigate = useNavigate();
    const { data: systemSettings, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'settingName', label: 'Text2' },
        { key: 'settingValue', label: 'Text4' },
    ];

    return (
        <div className={`${styles.pageContainer} systemsettings-page`}>
            <PageHeader title="People Manager - System Settings" />
            
            {!systemSettings || systemSettings.length === 0 ? (
                <EmptyState message="No systemsettingss found." />
            ) : (
                <DataTable 
                    data={systemSettings} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/system-settings/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/system-settings/new`)}>Add New</Button>
        </div>
    );
}

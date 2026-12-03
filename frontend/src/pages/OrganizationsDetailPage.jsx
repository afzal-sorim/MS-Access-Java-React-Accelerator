import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblOrganizationsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './OrganizationsDetailPage.module.css';

export default function OrganizationsDetailPage() {
    const navigate = useNavigate();
    const { data: organizationsDetail, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'organizationName', label: 'Text2' },
        { key: 'industry', label: 'Text4' },
        { key: 'website', label: 'Text6' },
        { key: 'isActive', label: 'Check10' },
    ];

    return (
        <div className={`${styles.pageContainer} organizationsdetail-page`}>
            <PageHeader title="People Manager - Organization Detail" />
            
            {!organizationsDetail || organizationsDetail.length === 0 ? (
                <EmptyState message="No organizationsdetails found." />
            ) : (
                <DataTable 
                    data={organizationsDetail} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/organizations-detail/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/organizations-detail/new`)}>Add New</Button>
        </div>
    );
}

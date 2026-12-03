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

import styles from './OrganizationsListPage.module.css';

export default function OrganizationsListPage() {
    const navigate = useNavigate();
    const { data: organizationsList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'organizationName', label: 'Text2' },
        { key: 'industry', label: 'Text4' },
        { key: 'website', label: 'Text6' },
        { key: 'isActive', label: 'Check8' },
    ];

    return (
        <div className={`${styles.pageContainer} organizationslist-page`}>
            <PageHeader title="Organizations" />
            
            {!organizationsList || organizationsList.length === 0 ? (
                <EmptyState message="No organizationslists found." />
            ) : (
                <DataTable 
                    data={organizationsList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/organizations-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/organizations-list/new`)}>Add New</Button>
        </div>
    );
}

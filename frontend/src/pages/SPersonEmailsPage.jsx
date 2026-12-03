import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblEmailsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './SPersonEmailsPage.module.css';

export default function SPersonEmailsPage() {
    const navigate = useNavigate();
    const { data: sPersonEmails, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'emailAddress', label: 'Text3' },
        { key: 'isPrimary', label: 'Check5' },
    ];

    return (
        <div className={`${styles.pageContainer} spersonemails-page`}>
            <PageHeader title="Emails" />
            
            {!sPersonEmails || sPersonEmails.length === 0 ? (
                <EmptyState message="No spersonemailss found." />
            ) : (
                <DataTable 
                    data={sPersonEmails} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/s-person-emails/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/s-person-emails/new`)}>Add New</Button>
        </div>
    );
}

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

import styles from './EmailsManagePage.module.css';

export default function EmailsManagePage() {
    const navigate = useNavigate();
    const { data: emailsManage, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'emailAddress', label: 'Text6' },
        { key: 'isPrimary', label: 'Check8' },
    ];

    return (
        <div className={`${styles.pageContainer} emailsmanage-page`}>
            <PageHeader title="People Manager - Emails" />
            
            {!emailsManage || emailsManage.length === 0 ? (
                <EmptyState message="No emailsmanages found." />
            ) : (
                <DataTable 
                    data={emailsManage} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/emails-manage/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/emails-manage/new`)}>Add New</Button>
        </div>
    );
}

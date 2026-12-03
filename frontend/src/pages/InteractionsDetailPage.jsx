import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblInteractionsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './InteractionsDetailPage.module.css';

export default function InteractionsDetailPage() {
    const navigate = useNavigate();
    const { data: interactionsDetail, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'interactionDate', label: 'Text4' },
        { key: 'interactionType', label: 'Text6' },
        { key: 'summary', label: 'Text8' },
        { key: 'followUpRequired', label: 'Check12' },
    ];

    return (
        <div className={`${styles.pageContainer} interactionsdetail-page`}>
            <PageHeader title="People Manager - Interaction Detail" />
            
            {!interactionsDetail || interactionsDetail.length === 0 ? (
                <EmptyState message="No interactionsdetails found." />
            ) : (
                <DataTable 
                    data={interactionsDetail} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/interactions-detail/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/interactions-detail/new`)}>Add New</Button>
        </div>
    );
}

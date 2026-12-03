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

import styles from './InteractionsListPage.module.css';

export default function InteractionsListPage() {
    const navigate = useNavigate();
    const { data: interactionsList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'interactionDate', label: 'Text2' },
        { key: 'interactionType', label: 'Text4' },
        { key: 'summary', label: 'Text6' },
        { key: 'followUpRequired', label: 'Check8' },
    ];

    return (
        <div className={`${styles.pageContainer} interactionslist-page`}>
            <PageHeader title="Interactions" />
            
            {!interactionsList || interactionsList.length === 0 ? (
                <EmptyState message="No interactionslists found." />
            ) : (
                <DataTable 
                    data={interactionsList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/interactions-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/interactions-list/new`)}>Add New</Button>
        </div>
    );
}

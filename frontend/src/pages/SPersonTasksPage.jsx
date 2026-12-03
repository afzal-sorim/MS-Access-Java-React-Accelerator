import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblTasksService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './SPersonTasksPage.module.css';

export default function SPersonTasksPage() {
    const navigate = useNavigate();
    const { data: sPersonTasks, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'title', label: 'Text1' },
        { key: 'dueDate', label: 'Text3' },
    ];

    return (
        <div className={`${styles.pageContainer} spersontasks-page`}>
            <PageHeader title="Tasks" />
            
            {!sPersonTasks || sPersonTasks.length === 0 ? (
                <EmptyState message="No spersontaskss found." />
            ) : (
                <DataTable 
                    data={sPersonTasks} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/s-person-tasks/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/s-person-tasks/new`)}>Add New</Button>
        </div>
    );
}

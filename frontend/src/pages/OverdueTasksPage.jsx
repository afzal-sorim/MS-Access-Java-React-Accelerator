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

import styles from './OverdueTasksPage.module.css';

export default function OverdueTasksPage() {
    const navigate = useNavigate();
    const { data: overdueTasks, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const sample = (overdueTasks && overdueTasks[0]) || {};
    const columns = Object.keys(sample)
        .filter((k) => sample[k] === null || typeof sample[k] !== 'object')
        .slice(0, 6)
        .map((k) => ({ key: k, label: k }));

    return (
        <div className={`${styles.pageContainer} overduetasks-page`}>
            <PageHeader title="Overdue Tasks" />
            
            {!overdueTasks || overdueTasks.length === 0 ? (
                <EmptyState message="No overduetaskss found." />
            ) : (
                <DataTable 
                    data={overdueTasks} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/overdue-tasks/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/overdue-tasks/new`)}>Add New</Button>
        </div>
    );
}

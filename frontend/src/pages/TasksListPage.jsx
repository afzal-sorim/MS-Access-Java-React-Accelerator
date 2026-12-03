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

import styles from './TasksListPage.module.css';

export default function TasksListPage() {
    const navigate = useNavigate();
    const { data: tasksList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const sample = (tasksList && tasksList[0]) || {};
    const columns = Object.keys(sample)
        .filter((k) => sample[k] === null || typeof sample[k] !== 'object')
        .slice(0, 6)
        .map((k) => ({ key: k, label: k }));

    return (
        <div className={`${styles.pageContainer} taskslist-page`}>
            <PageHeader title="Tasks" />
            
            {!tasksList || tasksList.length === 0 ? (
                <EmptyState message="No taskslists found." />
            ) : (
                <DataTable 
                    data={tasksList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/tasks-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/tasks-list/new`)}>Add New</Button>
        </div>
    );
}

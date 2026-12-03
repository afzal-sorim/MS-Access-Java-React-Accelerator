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

import styles from './TasksDetailPage.module.css';

export default function TasksDetailPage() {
    const navigate = useNavigate();
    const { data: tasksDetail, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'title', label: 'Text4' },
        { key: 'dueDate', label: 'Text8' },
        { key: 'completedDate', label: 'Text16' },
    ];

    return (
        <div className={`${styles.pageContainer} tasksdetail-page`}>
            <PageHeader title="People Manager - Task Detail" />
            
            {!tasksDetail || tasksDetail.length === 0 ? (
                <EmptyState message="No tasksdetails found." />
            ) : (
                <DataTable 
                    data={tasksDetail} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/tasks-detail/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/tasks-detail/new`)}>Add New</Button>
        </div>
    );
}

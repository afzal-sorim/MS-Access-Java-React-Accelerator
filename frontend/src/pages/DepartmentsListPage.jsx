import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblDepartmentsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './DepartmentsListPage.module.css';

export default function DepartmentsListPage() {
    const navigate = useNavigate();
    const { data: departmentsList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'departmentName', label: 'Text2' },
        { key: 'budget', label: 'Text6' },
        { key: 'isActive', label: 'Check8' },
    ];

    return (
        <div className={`${styles.pageContainer} departmentslist-page`}>
            <PageHeader title="Departments" />
            
            {!departmentsList || departmentsList.length === 0 ? (
                <EmptyState message="No departmentslists found." />
            ) : (
                <DataTable 
                    data={departmentsList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/departments-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/departments-list/new`)}>Add New</Button>
        </div>
    );
}

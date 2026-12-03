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

import styles from './DepartmentsDetailPage.module.css';

export default function DepartmentsDetailPage() {
    const navigate = useNavigate();
    const { data: departmentsDetail, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'departmentName', label: 'Text4' },
        { key: 'budget', label: 'Text8' },
        { key: 'isActive', label: 'Check10' },
    ];

    return (
        <div className={`${styles.pageContainer} departmentsdetail-page`}>
            <PageHeader title="People Manager - Department Detail" />
            
            {!departmentsDetail || departmentsDetail.length === 0 ? (
                <EmptyState message="No departmentsdetails found." />
            ) : (
                <DataTable 
                    data={departmentsDetail} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/departments-detail/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/departments-detail/new`)}>Add New</Button>
        </div>
    );
}

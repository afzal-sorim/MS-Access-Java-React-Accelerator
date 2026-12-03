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

import styles from './SOrgDepartmentsPage.module.css';

export default function SOrgDepartmentsPage() {
    const navigate = useNavigate();
    const { data: sOrgDepartments, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'departmentName', label: 'Text1' },
        { key: 'budget', label: 'Text5' },
        { key: 'isActive', label: 'Check7' },
    ];

    return (
        <div className={`${styles.pageContainer} sorgdepartments-page`}>
            <PageHeader title="Departments" />
            
            {!sOrgDepartments || sOrgDepartments.length === 0 ? (
                <EmptyState message="No sorgdepartmentss found." />
            ) : (
                <DataTable 
                    data={sOrgDepartments} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/s-org-departments/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/s-org-departments/new`)}>Add New</Button>
        </div>
    );
}

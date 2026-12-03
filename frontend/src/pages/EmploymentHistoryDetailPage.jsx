import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblEmploymentHistoryService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './EmploymentHistoryDetailPage.module.css';

export default function EmploymentHistoryDetailPage() {
    const navigate = useNavigate();
    const { data: employmentHistoryDetail, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'startDate', label: 'Text10' },
        { key: 'endDate', label: 'Text12' },
        { key: 'employmentType', label: 'Text14' },
        { key: 'salary', label: 'Text16' },
        { key: 'terminationReason', label: 'Text18' },
    ];

    return (
        <div className={`${styles.pageContainer} employmenthistorydetail-page`}>
            <PageHeader title="People Manager - Employment History Detail" />
            
            {!employmentHistoryDetail || employmentHistoryDetail.length === 0 ? (
                <EmptyState message="No employmenthistorydetails found." />
            ) : (
                <DataTable 
                    data={employmentHistoryDetail} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/employment-history-detail/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/employment-history-detail/new`)}>Add New</Button>
        </div>
    );
}

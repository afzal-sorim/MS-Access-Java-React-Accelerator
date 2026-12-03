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

import styles from './EmploymentHistoryListPage.module.css';

export default function EmploymentHistoryListPage() {
    const navigate = useNavigate();
    const { data: employmentHistoryList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const sample = (employmentHistoryList && employmentHistoryList[0]) || {};
    const columns = Object.keys(sample)
        .filter((k) => sample[k] === null || typeof sample[k] !== 'object')
        .slice(0, 6)
        .map((k) => ({ key: k, label: k }));

    return (
        <div className={`${styles.pageContainer} employmenthistorylist-page`}>
            <PageHeader title="Employment History" />
            
            {!employmentHistoryList || employmentHistoryList.length === 0 ? (
                <EmptyState message="No employmenthistorylists found." />
            ) : (
                <DataTable 
                    data={employmentHistoryList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/employment-history-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/employment-history-list/new`)}>Add New</Button>
        </div>
    );
}

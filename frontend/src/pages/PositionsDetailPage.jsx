import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblPositionsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './PositionsDetailPage.module.css';

export default function PositionsDetailPage() {
    const navigate = useNavigate();
    const { data: positionsDetail, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'positionTitle', label: 'Text4' },
        { key: 'minSalary', label: 'Text6' },
        { key: 'maxSalary', label: 'Text8' },
        { key: 'isActive', label: 'Check10' },
    ];

    return (
        <div className={`${styles.pageContainer} positionsdetail-page`}>
            <PageHeader title="People Manager - Position Detail" />
            
            {!positionsDetail || positionsDetail.length === 0 ? (
                <EmptyState message="No positionsdetails found." />
            ) : (
                <DataTable 
                    data={positionsDetail} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/positions-detail/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/positions-detail/new`)}>Add New</Button>
        </div>
    );
}

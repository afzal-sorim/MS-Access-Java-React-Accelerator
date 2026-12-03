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

import styles from './PositionsListPage.module.css';

export default function PositionsListPage() {
    const navigate = useNavigate();
    const { data: positionsList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'positionTitle', label: 'Text2' },
        { key: 'minSalary', label: 'Text4' },
        { key: 'maxSalary', label: 'Text6' },
        { key: 'isActive', label: 'Check8' },
    ];

    return (
        <div className={`${styles.pageContainer} positionslist-page`}>
            <PageHeader title="Positions" />
            
            {!positionsList || positionsList.length === 0 ? (
                <EmptyState message="No positionslists found." />
            ) : (
                <DataTable 
                    data={positionsList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/positions-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/positions-list/new`)}>Add New</Button>
        </div>
    );
}

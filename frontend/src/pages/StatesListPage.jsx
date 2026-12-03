import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblStatesService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './StatesListPage.module.css';

export default function StatesListPage() {
    const navigate = useNavigate();
    const { data: statesList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'stateName', label: 'Text2' },
        { key: 'stateCode', label: 'Text4' },
    ];

    return (
        <div className={`${styles.pageContainer} stateslist-page`}>
            <PageHeader title="States / Provinces" />
            
            {!statesList || statesList.length === 0 ? (
                <EmptyState message="No stateslists found." />
            ) : (
                <DataTable 
                    data={statesList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/states-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/states-list/new`)}>Add New</Button>
        </div>
    );
}

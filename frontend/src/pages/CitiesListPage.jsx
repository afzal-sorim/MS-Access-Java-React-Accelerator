import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblCitiesService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './CitiesListPage.module.css';

export default function CitiesListPage() {
    const navigate = useNavigate();
    const { data: citiesList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'cityName', label: 'Text2' },
    ];

    return (
        <div className={`${styles.pageContainer} citieslist-page`}>
            <PageHeader title="Cities" />
            
            {!citiesList || citiesList.length === 0 ? (
                <EmptyState message="No citieslists found." />
            ) : (
                <DataTable 
                    data={citiesList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/cities-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/cities-list/new`)}>Add New</Button>
        </div>
    );
}

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblCountriesService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './CountriesListPage.module.css';

export default function CountriesListPage() {
    const navigate = useNavigate();
    const { data: countriesList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'countryName', label: 'Text2' },
        { key: 'countryCode', label: 'Text4' },
        { key: 'isActive', label: 'Check6' },
    ];

    return (
        <div className={`${styles.pageContainer} countrieslist-page`}>
            <PageHeader title="Countries" />
            
            {!countriesList || countriesList.length === 0 ? (
                <EmptyState message="No countrieslists found." />
            ) : (
                <DataTable 
                    data={countriesList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/countries-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/countries-list/new`)}>Add New</Button>
        </div>
    );
}

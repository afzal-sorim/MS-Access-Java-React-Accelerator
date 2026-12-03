import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblLanguagesService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './LanguagesListPage.module.css';

export default function LanguagesListPage() {
    const navigate = useNavigate();
    const { data: languagesList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'languageName', label: 'Text2' },
        { key: 'nativeName', label: 'Text4' },
    ];

    return (
        <div className={`${styles.pageContainer} languageslist-page`}>
            <PageHeader title="Languages" />
            
            {!languagesList || languagesList.length === 0 ? (
                <EmptyState message="No languageslists found." />
            ) : (
                <DataTable 
                    data={languagesList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/languages-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/languages-list/new`)}>Add New</Button>
        </div>
    );
}

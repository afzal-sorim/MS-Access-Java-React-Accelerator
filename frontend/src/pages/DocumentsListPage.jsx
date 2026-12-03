import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblDocumentsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './DocumentsListPage.module.css';

export default function DocumentsListPage() {
    const navigate = useNavigate();
    const { data: documentsList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'documentName', label: 'Text2' },
        { key: 'category', label: 'Text4' },
        { key: 'filePath', label: 'Text6' },
        { key: 'uploadDate', label: 'Text8' },
    ];

    return (
        <div className={`${styles.pageContainer} documentslist-page`}>
            <PageHeader title="Documents" />
            
            {!documentsList || documentsList.length === 0 ? (
                <EmptyState message="No documentslists found." />
            ) : (
                <DataTable 
                    data={documentsList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/documents-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/documents-list/new`)}>Add New</Button>
        </div>
    );
}

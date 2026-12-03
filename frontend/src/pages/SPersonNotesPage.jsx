import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblNotesService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './SPersonNotesPage.module.css';

export default function SPersonNotesPage() {
    const navigate = useNavigate();
    const { data: sPersonNotes, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'subject', label: 'Text1' },
        { key: 'createdDate', label: 'Text5' },
    ];

    return (
        <div className={`${styles.pageContainer} spersonnotes-page`}>
            <PageHeader title="Notes" />
            
            {!sPersonNotes || sPersonNotes.length === 0 ? (
                <EmptyState message="No spersonnotess found." />
            ) : (
                <DataTable 
                    data={sPersonNotes} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/s-person-notes/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/s-person-notes/new`)}>Add New</Button>
        </div>
    );
}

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

import styles from './NotesListPage.module.css';

export default function NotesListPage() {
    const navigate = useNavigate();
    const { data: notesList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'subject', label: 'Text2' },
        { key: 'createdDate', label: 'Text6' },
    ];

    return (
        <div className={`${styles.pageContainer} noteslist-page`}>
            <PageHeader title="Notes" />
            
            {!notesList || notesList.length === 0 ? (
                <EmptyState message="No noteslists found." />
            ) : (
                <DataTable 
                    data={notesList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/notes-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/notes-list/new`)}>Add New</Button>
        </div>
    );
}

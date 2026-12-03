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

import styles from './NotesDetailPage.module.css';

export default function NotesDetailPage() {
    const navigate = useNavigate();
    const { data: notesDetail, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'subject', label: 'Text4' },
        { key: 'createdDate', label: 'Text10' },
    ];

    return (
        <div className={`${styles.pageContainer} notesdetail-page`}>
            <PageHeader title="People Manager - Note Detail" />
            
            {!notesDetail || notesDetail.length === 0 ? (
                <EmptyState message="No notesdetails found." />
            ) : (
                <DataTable 
                    data={notesDetail} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/notes-detail/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/notes-detail/new`)}>Add New</Button>
        </div>
    );
}

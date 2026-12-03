import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblPhoneNumbersService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './SPersonPhonesPage.module.css';

export default function SPersonPhonesPage() {
    const navigate = useNavigate();
    const { data: sPersonPhones, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'phoneNumber', label: 'Text3' },
        { key: 'extension', label: 'Text5' },
        { key: 'isPrimary', label: 'Check7' },
    ];

    return (
        <div className={`${styles.pageContainer} spersonphones-page`}>
            <PageHeader title="Phones" />
            
            {!sPersonPhones || sPersonPhones.length === 0 ? (
                <EmptyState message="No spersonphoness found." />
            ) : (
                <DataTable 
                    data={sPersonPhones} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/s-person-phones/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/s-person-phones/new`)}>Add New</Button>
        </div>
    );
}

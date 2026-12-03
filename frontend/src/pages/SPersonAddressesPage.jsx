import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblAddressesService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './SPersonAddressesPage.module.css';

export default function SPersonAddressesPage() {
    const navigate = useNavigate();
    const { data: sPersonAddresses, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'addressLine1', label: 'Text3' },
        { key: 'postalCode', label: 'Text7' },
        { key: 'isPrimary', label: 'Check9' },
    ];

    return (
        <div className={`${styles.pageContainer} spersonaddresses-page`}>
            <PageHeader title="Addresses" />
            
            {!sPersonAddresses || sPersonAddresses.length === 0 ? (
                <EmptyState message="No spersonaddressess found." />
            ) : (
                <DataTable 
                    data={sPersonAddresses} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/s-person-addresses/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/s-person-addresses/new`)}>Add New</Button>
        </div>
    );
}

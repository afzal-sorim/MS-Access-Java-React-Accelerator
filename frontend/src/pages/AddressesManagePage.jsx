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

import styles from './AddressesManagePage.module.css';

export default function AddressesManagePage() {
    const navigate = useNavigate();
    const { data: addressesManage, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'addressLine1', label: 'Text6' },
        { key: 'addressLine2', label: 'Text8' },
        { key: 'postalCode', label: 'Text16' },
        { key: 'isPrimary', label: 'Check18' },
    ];

    return (
        <div className={`${styles.pageContainer} addressesmanage-page`}>
            <PageHeader title="People Manager - Addresses" />
            
            {!addressesManage || addressesManage.length === 0 ? (
                <EmptyState message="No addressesmanages found." />
            ) : (
                <DataTable 
                    data={addressesManage} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/addresses-manage/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/addresses-manage/new`)}>Add New</Button>
        </div>
    );
}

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

import styles from './PhoneNumbersManagePage.module.css';

export default function PhoneNumbersManagePage() {
    const navigate = useNavigate();
    const { data: phoneNumbersManage, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'phoneNumber', label: 'Text6' },
        { key: 'extension', label: 'Text8' },
        { key: 'isPrimary', label: 'Check10' },
    ];

    return (
        <div className={`${styles.pageContainer} phonenumbersmanage-page`}>
            <PageHeader title="People Manager - Phone Numbers" />
            
            {!phoneNumbersManage || phoneNumbersManage.length === 0 ? (
                <EmptyState message="No phonenumbersmanages found." />
            ) : (
                <DataTable 
                    data={phoneNumbersManage} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/phone-numbers-manage/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/phone-numbers-manage/new`)}>Add New</Button>
        </div>
    );
}

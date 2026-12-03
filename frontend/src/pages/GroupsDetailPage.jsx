import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblGroupsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './GroupsDetailPage.module.css';

export default function GroupsDetailPage() {
    const navigate = useNavigate();
    const { data: groupsDetail, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'groupName', label: 'Text2' },
        { key: 'isActive', label: 'Check6' },
    ];

    return (
        <div className={`${styles.pageContainer} groupsdetail-page`}>
            <PageHeader title="People Manager - Group Detail" />
            
            {!groupsDetail || groupsDetail.length === 0 ? (
                <EmptyState message="No groupsdetails found." />
            ) : (
                <DataTable 
                    data={groupsDetail} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/groups-detail/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/groups-detail/new`)}>Add New</Button>
        </div>
    );
}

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

import styles from './GroupsListPage.module.css';

export default function GroupsListPage() {
    const navigate = useNavigate();
    const { data: groupsList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'groupName', label: 'Text2' },
        { key: 'isActive', label: 'Check6' },
    ];

    return (
        <div className={`${styles.pageContainer} groupslist-page`}>
            <PageHeader title="Groups" />
            
            {!groupsList || groupsList.length === 0 ? (
                <EmptyState message="No groupslists found." />
            ) : (
                <DataTable 
                    data={groupsList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/groups-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/groups-list/new`)}>Add New</Button>
        </div>
    );
}

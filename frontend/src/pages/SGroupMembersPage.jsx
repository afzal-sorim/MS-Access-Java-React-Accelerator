import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblGroupMembersService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './SGroupMembersPage.module.css';

export default function SGroupMembersPage() {
    const navigate = useNavigate();
    const { data: sGroupMembers, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'role', label: 'Text3' },
        { key: 'joinedDate', label: 'Text5' },
    ];

    return (
        <div className={`${styles.pageContainer} sgroupmembers-page`}>
            <PageHeader title="Members" />
            
            {!sGroupMembers || sGroupMembers.length === 0 ? (
                <EmptyState message="No sgroupmemberss found." />
            ) : (
                <DataTable 
                    data={sGroupMembers} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/s-group-members/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/s-group-members/new`)}>Add New</Button>
        </div>
    );
}

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblPersonRelationshipsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './RelationshipsManagePage.module.css';

export default function RelationshipsManagePage() {
    const navigate = useNavigate();
    const { data: relationshipsManage, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'relationshipType', label: 'Text6' },
    ];

    return (
        <div className={`${styles.pageContainer} relationshipsmanage-page`}>
            <PageHeader title="People Manager - Person Relationships" />
            
            {!relationshipsManage || relationshipsManage.length === 0 ? (
                <EmptyState message="No relationshipsmanages found." />
            ) : (
                <DataTable 
                    data={relationshipsManage} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/relationships-manage/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/relationships-manage/new`)}>Add New</Button>
        </div>
    );
}

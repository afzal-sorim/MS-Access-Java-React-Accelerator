import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblPersonLanguagesService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './PersonLanguagesManagePage.module.css';

export default function PersonLanguagesManagePage() {
    const navigate = useNavigate();
    const { data: personLanguagesManage, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'fluency', label: 'Text6' },
    ];

    return (
        <div className={`${styles.pageContainer} personlanguagesmanage-page`}>
            <PageHeader title="People Manager - Person Languages" />
            
            {!personLanguagesManage || personLanguagesManage.length === 0 ? (
                <EmptyState message="No personlanguagesmanages found." />
            ) : (
                <DataTable 
                    data={personLanguagesManage} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/person-languages-manage/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/person-languages-manage/new`)}>Add New</Button>
        </div>
    );
}

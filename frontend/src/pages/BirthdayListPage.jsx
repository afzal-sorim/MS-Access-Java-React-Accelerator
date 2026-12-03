import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblPeopleService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './BirthdayListPage.module.css';

export default function BirthdayListPage() {
    const navigate = useNavigate();
    const { data: birthdayList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const sample = (birthdayList && birthdayList[0]) || {};
    const columns = Object.keys(sample)
        .filter((k) => sample[k] === null || typeof sample[k] !== 'object')
        .slice(0, 6)
        .map((k) => ({ key: k, label: k }));

    return (
        <div className={`${styles.pageContainer} birthdaylist-page`}>
            <PageHeader title="Birthdays This Month" />
            
            {!birthdayList || birthdayList.length === 0 ? (
                <EmptyState message="No birthdaylists found." />
            ) : (
                <DataTable 
                    data={birthdayList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/birthday-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/birthday-list/new`)}>Add New</Button>
        </div>
    );
}

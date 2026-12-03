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

import styles from './PeopleDetailPage.module.css';

export default function PeopleDetailPage() {
    const navigate = useNavigate();
    const { data: peopleDetail, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'firstName', label: 'Text2' },
        { key: 'lastName', label: 'Text4' },
        { key: 'middleName', label: 'Text6' },
        { key: 'preferredName', label: 'Text8' },
        { key: 'dateOfBirth', label: 'Text10' },
        { key: 'gender', label: 'Text12' },
    ];

    return (
        <div className={`${styles.pageContainer} peopledetail-page`}>
            <PageHeader title="People Manager - Person Detail" />
            
            {!peopleDetail || peopleDetail.length === 0 ? (
                <EmptyState message="No peopledetails found." />
            ) : (
                <DataTable 
                    data={peopleDetail} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/people-detail/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/people-detail/new`)}>Add New</Button>
        </div>
    );
}

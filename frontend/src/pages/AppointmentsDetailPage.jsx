import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblAppointmentsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './AppointmentsDetailPage.module.css';

export default function AppointmentsDetailPage() {
    const navigate = useNavigate();
    const { data: appointmentsDetail, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'title', label: 'Text4' },
        { key: 'location', label: 'Text6' },
        { key: 'startDateTime', label: 'Text8' },
        { key: 'endDateTime', label: 'Text10' },
    ];

    return (
        <div className={`${styles.pageContainer} appointmentsdetail-page`}>
            <PageHeader title="People Manager - Appointment Detail" />
            
            {!appointmentsDetail || appointmentsDetail.length === 0 ? (
                <EmptyState message="No appointmentsdetails found." />
            ) : (
                <DataTable 
                    data={appointmentsDetail} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/appointments-detail/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/appointments-detail/new`)}>Add New</Button>
        </div>
    );
}

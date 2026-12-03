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

import styles from './AppointmentsListPage.module.css';

export default function AppointmentsListPage() {
    const navigate = useNavigate();
    const { data: appointmentsList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'title', label: 'Text2' },
        { key: 'location', label: 'Text4' },
        { key: 'startDateTime', label: 'Text6' },
        { key: 'endDateTime', label: 'Text8' },
    ];

    return (
        <div className={`${styles.pageContainer} appointmentslist-page`}>
            <PageHeader title="Appointments" />
            
            {!appointmentsList || appointmentsList.length === 0 ? (
                <EmptyState message="No appointmentslists found." />
            ) : (
                <DataTable 
                    data={appointmentsList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/appointments-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/appointments-list/new`)}>Add New</Button>
        </div>
    );
}

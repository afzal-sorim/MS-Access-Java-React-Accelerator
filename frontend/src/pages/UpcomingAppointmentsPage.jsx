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

import styles from './UpcomingAppointmentsPage.module.css';

export default function UpcomingAppointmentsPage() {
    const navigate = useNavigate();
    const { data: upcomingAppointments, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const sample = (upcomingAppointments && upcomingAppointments[0]) || {};
    const columns = Object.keys(sample)
        .filter((k) => sample[k] === null || typeof sample[k] !== 'object')
        .slice(0, 6)
        .map((k) => ({ key: k, label: k }));

    return (
        <div className={`${styles.pageContainer} upcomingappointments-page`}>
            <PageHeader title="Upcoming Appointments (next 14 days)" />
            
            {!upcomingAppointments || upcomingAppointments.length === 0 ? (
                <EmptyState message="No upcomingappointmentss found." />
            ) : (
                <DataTable 
                    data={upcomingAppointments} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/upcoming-appointments/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/upcoming-appointments/new`)}>Add New</Button>
        </div>
    );
}

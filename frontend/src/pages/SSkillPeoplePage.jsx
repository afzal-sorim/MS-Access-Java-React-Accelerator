import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblPersonSkillsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './SSkillPeoplePage.module.css';

export default function SSkillPeoplePage() {
    const navigate = useNavigate();
    const { data: sSkillPeople, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const sample = (sSkillPeople && sSkillPeople[0]) || {};
    const columns = Object.keys(sample)
        .filter((k) => sample[k] === null || typeof sample[k] !== 'object')
        .slice(0, 6)
        .map((k) => ({ key: k, label: k }));

    return (
        <div className={`${styles.pageContainer} sskillpeople-page`}>
            <PageHeader title="People" />
            
            {!sSkillPeople || sSkillPeople.length === 0 ? (
                <EmptyState message="No sskillpeoples found." />
            ) : (
                <DataTable 
                    data={sSkillPeople} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/s-skill-people/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/s-skill-people/new`)}>Add New</Button>
        </div>
    );
}

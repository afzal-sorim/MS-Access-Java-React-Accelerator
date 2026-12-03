import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getAll } from '../services/TblSkillsService';
import { useApi } from '../hooks/useApi';
import PageHeader from '../components/common/PageHeader';
import DataTable from '../components/common/DataTable';
import LoadingSpinner from '../components/common/LoadingSpinner';
import ErrorMessage from '../components/common/ErrorMessage';
import EmptyState from '../components/common/EmptyState';
import Button from '../components/common/Button';

import styles from './SkillsListPage.module.css';

export default function SkillsListPage() {
    const navigate = useNavigate();
    const { data: skillsList, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'skillName', label: 'Text2' },
        { key: 'skillCategory', label: 'Text4' },
    ];

    return (
        <div className={`${styles.pageContainer} skillslist-page`}>
            <PageHeader title="Skills" />
            
            {!skillsList || skillsList.length === 0 ? (
                <EmptyState message="No skillslists found." />
            ) : (
                <DataTable 
                    data={skillsList} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/skills-list/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/skills-list/new`)}>Add New</Button>
        </div>
    );
}

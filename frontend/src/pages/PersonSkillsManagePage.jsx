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

import styles from './PersonSkillsManagePage.module.css';

export default function PersonSkillsManagePage() {
    const navigate = useNavigate();
    const { data: personSkillsManage, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'proficiencyLevel', label: 'Text6' },
        { key: 'yearsExperience', label: 'Text8' },
        { key: 'certified', label: 'Check10' },
    ];

    return (
        <div className={`${styles.pageContainer} personskillsmanage-page`}>
            <PageHeader title="People Manager - Person Skills" />
            
            {!personSkillsManage || personSkillsManage.length === 0 ? (
                <EmptyState message="No personskillsmanages found." />
            ) : (
                <DataTable 
                    data={personSkillsManage} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/person-skills-manage/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/person-skills-manage/new`)}>Add New</Button>
        </div>
    );
}

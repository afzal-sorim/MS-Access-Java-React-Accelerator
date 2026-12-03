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

import styles from './SkillsDetailPage.module.css';

export default function SkillsDetailPage() {
    const navigate = useNavigate();
    const { data: skillsDetail, loading, error } = useApi(getAll);

    if (loading) return <LoadingSpinner />;
    if (error) return <ErrorMessage message={error} />;

    const columns = [
        { key: 'skillName', label: 'Text2' },
        { key: 'skillCategory', label: 'Text4' },
    ];

    return (
        <div className={`${styles.pageContainer} skillsdetail-page`}>
            <PageHeader title="People Manager - Skill Detail" />
            
            {!skillsDetail || skillsDetail.length === 0 ? (
                <EmptyState message="No skillsdetails found." />
            ) : (
                <DataTable 
                    data={skillsDetail} 
                    columns={columns} 
                    onRowClick={(row) => navigate(`/skills-detail/${row['id']}`)}
                />
            )}
            
            <Button onClick={() => navigate(`/skills-detail/new`)}>Add New</Button>
        </div>
    );
}

import React from 'react';
import PageHeader from '../components/common/PageHeader';
import Button from '../components/common/Button';

import styles from './DashboardPage.module.css';

export default function DashboardPage() {
    return (
        <div className={`${styles.pageContainer} dashboard-page`}>
            <PageHeader title="People Manager - Dashboard" />
            <p className="source-badge">Migrated from Access form <strong>frmDashboard</strong></p>

            <div className="button-group">
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">People Directory</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Tasks</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Appointments</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Reports</Button>
            </div>
        </div>
    );
}

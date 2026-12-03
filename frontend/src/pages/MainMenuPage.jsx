import React from 'react';
import PageHeader from '../components/common/PageHeader';
import Button from '../components/common/Button';

import styles from './MainMenuPage.module.css';

export default function MainMenuPage() {
    return (
        <div className={`${styles.pageContainer} mainmenu-page`}>
            <PageHeader title="People Manager - Main Menu" />
            <p className="source-badge">Migrated from Access form <strong>frmMainMenu</strong></p>

            <div className="button-group">
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">People Directory</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Dashboard</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">People Search</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">New / Edit Person</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Organizations</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Departments</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Positions</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Employment History</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Skills</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Languages</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Groups</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Notes</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Tasks</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Appointments</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Interactions</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Documents</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Reports</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">System Settings</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Exit Application</Button>
            </div>
        </div>
    );
}

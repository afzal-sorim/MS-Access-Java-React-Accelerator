import React from 'react';
import PageHeader from '../components/common/PageHeader';
import Button from '../components/common/Button';

import styles from './ReportsMenuPage.module.css';

export default function ReportsMenuPage() {
    return (
        <div className={`${styles.pageContainer} reportsmenu-page`}>
            <PageHeader title="People Manager - Reports & Prints" />
            <section className="form-static-text" style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderLeft: '4px solid #1762b5', borderRadius: 10, padding: '14px 18px', margin: '0 0 18px', lineHeight: 1.6 }}>
            {[
                "People Manager - Reports  Prints"
            ].map((t, i) => (
                <p key={i} style={{ margin: i ? '10px 0 0' : 0, whiteSpace: 'pre-line', color: '#1e293b', fontSize: 15 }}>{t}</p>
            ))}
            </section>
            <p className="source-badge">Migrated from Access form <strong>frmReportsMenu</strong></p>

            <div className="button-group">
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">RPT: People Directory</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">RPT: Address Book</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">RPT: Group Membership</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">RPT: People by City</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">RPT: Org Headcount</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">RPT: Skills Report</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Birthdays (form)</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Employment History (form)</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Overdue Tasks (form)</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Upcoming Appts (form)</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Recent Interactions (form)</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">All Documents (form)</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Back to Main Menu</Button>
            </div>
        </div>
    );
}

import React, { useState } from 'react';
import PageHeader from '../components/common/PageHeader';
import Button from '../components/common/Button';
import FormField from '../components/common/FormField';

import styles from './PeopleSearchPage.module.css';

export default function PeopleSearchPage() {
    const [formData, setFormData] = useState({});
    const handleChange = (e) => {
        const { name, value, type, checked } = e.target;
        setFormData((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }));
    };
    return (
        <div className={`${styles.pageContainer} peoplesearch-page`}>
            <PageHeader title="People Manager - Search People" />
            <section className="form-static-text" style={{ background: '#f8fafc', border: '1px solid #e2e8f0', borderLeft: '4px solid #1762b5', borderRadius: 10, padding: '14px 18px', margin: '0 0 18px', lineHeight: 1.6 }}>
            {[
                "Type part of a person's name and click Search. The People Directory opens with a filter applied. Leave the box empty to clear the filter."
            ].map((t, i) => (
                <p key={i} style={{ margin: i ? '10px 0 0' : 0, whiteSpace: 'pre-line', color: '#1e293b', fontSize: 15 }}>{t}</p>
            ))}
            </section>
            <p className="source-badge">Migrated from Access form <strong>frmPeopleSearch</strong></p>

                <FormField
                    label="Search"
                    name="txtSearch"
                    type="text"
                    value={formData.txtSearch}
                    onChange={handleChange}
                />
            <div className="button-group">
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Search</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Open Full Directory</Button>
                <Button disabled title="Not migrated: click handler is declared but its code-behind procedure was not found in the extracted module">Close</Button>
            </div>
        </div>
    );
}

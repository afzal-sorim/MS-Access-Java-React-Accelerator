import React, { useState } from 'react';
import { GitBranch, Upload } from 'lucide-react';
import Modal from './Modal';
import { pushToGit } from './apiClient';

/** Push the generated project to a git repository (token is never stored). */
export default function GitPushDialog({ jobId, projectName, onClose }) {
    const [form, setForm] = useState({
        repo_url: '', branch: 'access2java/generated', username: '', token: '',
        commit_message: `Generated ${projectName || 'application'} with Access2Java`,
    });
    const [busy, setBusy] = useState(false);
    const [result, setResult] = useState(null);
    const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

    const submit = async (e) => {
        e.preventDefault();
        setBusy(true);
        setResult(null);
        try {
            const payload = { ...form };
            if (!payload.token) delete payload.token;
            if (!payload.username) delete payload.username;
            const r = await pushToGit(jobId, payload);
            setResult({ ok: true, text: `Pushed commit ${r.commit.slice(0, 10)} to ${r.branch}.` });
        } catch (err) {
            setResult({ ok: false, text: err.message });
        } finally {
            setBusy(false);
        }
    };

    return (
        <Modal title="Push to Git repository" subtitle="Commits the generated project to a branch" onClose={onClose} width="560px">
            <form className="wb-form" onSubmit={submit}>
                <label>Repository URL
                    <input required value={form.repo_url} onChange={set('repo_url')} placeholder="https://github.com/org/repo.git" />
                </label>
                <label>Branch
                    <input required value={form.branch} onChange={set('branch')} />
                    <small>Created if missing; otherwise a new commit is added on top.</small>
                </label>
                <label>Commit message
                    <input required value={form.commit_message} onChange={set('commit_message')} />
                </label>
                <label>Username <small>(optional, HTTPS — falls back to GIT_USERNAME in .env if blank)</small>
                    <input value={form.username} onChange={set('username')} autoComplete="username" placeholder="e.g. raniarun973" />
                </label>
                <label>Access token <small>(optional, GitHub PAT — falls back to GIT_TOKEN in .env if blank)</small>
                    <input type="password" value={form.token} onChange={set('token')} autoComplete="off" placeholder="ghp_... or github_pat_... (Personal Access Token)" />
                </label>
                {result && <div className={result.ok ? 'wb-ok' : 'wb-error'}>{result.text}</div>}
                <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '.5rem' }}>
                    <button type="button" className="wb-btn" onClick={onClose}>Close</button>
                    <button type="submit" className="wb-btn primary" disabled={busy}>
                        {busy ? <><GitBranch size={14} />Pushing…</> : <><Upload size={14} />Push</>}
                    </button>
                </div>
            </form>
        </Modal>
    );
}

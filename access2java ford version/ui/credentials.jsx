/**
 * Download / export credential protection.
 *
 * - Credentials are configured once on the Settings page (gear icon next to "View BRD").
 * - Every BRD download/export and every generated-file download (schema.sql,
 *   ZIPs, ...) calls `requireCredentials()` which asks for the username + password and
 *   verifies them against the saved credentials before continuing.
 */
import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { ShieldCheck, Lock, X, Settings as SettingsIcon, CheckCircle2, AlertTriangle, Mail, Eye, EyeOff, Trash2, Save } from 'lucide-react';

const STORAGE_KEY = 'a2j.download.credentials';

async function hashPassword(username, password) {
    const text = `${username}::${password}`;
    if (window.crypto?.subtle && window.TextEncoder) {
        const buf = await window.crypto.subtle.digest('SHA-256', new TextEncoder().encode(text));
        return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, '0')).join('');
    }
    return btoa(unescape(encodeURIComponent(text)));
}

export function getSavedCredentials() {
    try {
        const raw = localStorage.getItem(STORAGE_KEY);
        return raw ? JSON.parse(raw) : null;
    } catch {
        return null;
    }
}

export function hasCredentials() {
    return !!getSavedCredentials()?.username;
}

export async function saveCredentials(username, password) {
    const hash = await hashPassword(username.trim(), password);
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ username: username.trim(), hash, updatedAt: Date.now() }));
}

export function clearCredentials() {
    localStorage.removeItem(STORAGE_KEY);
}

export async function verifyCredentials(username, password) {
    const saved = getSavedCredentials();
    if (!saved) return false;
    if ((username || '').trim() !== saved.username) return false;
    return (await hashPassword(saved.username, password)) === saved.hash;
}

/* ───────────────────────── shared modal UI ───────────────────────── */

const overlay = {
    position: 'fixed', inset: 0, background: 'rgba(15,23,42,0.55)', zIndex: 10000,
    display: 'flex', alignItems: 'center', justifyContent: 'center',
};
const card = {
    background: '#fff', borderRadius: 14, width: 380, maxWidth: '92vw', padding: '1.5rem',
    boxShadow: '0 20px 50px rgba(0,0,0,0.25)', fontFamily: 'inherit',
};
const input = {
    width: '100%', padding: '0.55rem 0.75rem', border: '1px solid #cbd5e1', borderRadius: 8,
    fontSize: '0.875rem', boxSizing: 'border-box', marginTop: 4,
};
const label = { display: 'block', fontSize: '0.8125rem', fontWeight: 600, color: '#334155', marginTop: '0.875rem' };
const btn = (primary) => ({
    padding: '0.55rem 1rem', borderRadius: 8, fontWeight: 700, fontSize: '0.8125rem', cursor: 'pointer',
    border: primary ? 'none' : '1px solid #cbd5e1', background: primary ? '#3730A3' : '#fff',
    color: primary ? '#fff' : '#334155',
});

function mount(render) {
    const host = document.createElement('div');
    document.body.appendChild(host);
    const root = createRoot(host);
    const close = () => { root.unmount(); host.remove(); };
    root.render(render(close));
}

/* ───────────── Toast notification ───────────── */

export function showToast(text, type = 'success') {
    const colors = type === 'success'
        ? { bg: '#ecfdf5', border: '#86efac', color: '#065f46', icon: '#16a34a' }
        : { bg: '#fef2f2', border: '#fecaca', color: '#b91c1c', icon: '#dc2626' };
    mount((close) => {
        setTimeout(close, 3000);
        return (
            <div role="status" style={{ position: 'fixed', top: 24, right: 24, zIndex: 10001, display: 'flex', alignItems: 'center', gap: 10,
                padding: '0.85rem 1.1rem', borderRadius: 12, background: colors.bg, border: `1px solid ${colors.border}`, color: colors.color,
                fontSize: '0.875rem', fontWeight: 600, boxShadow: '0 12px 30px rgba(15,23,42,0.18)', fontFamily: 'inherit', minWidth: 260 }}>
                {type === 'success' ? <CheckCircle2 size={20} color={colors.icon} /> : <AlertTriangle size={20} color={colors.icon} />}
                <span style={{ flex: 1 }}>{text}</span>
                <button onClick={close} aria-label="Dismiss" style={{ border: 'none', background: 'transparent', cursor: 'pointer', color: colors.color, display: 'flex' }}>
                    <X size={16} />
                </button>
            </div>
        );
    });
}

/* ───────────── Ford credential validation ───────────── */

const FORD_EMAIL_RE = /^[a-z][a-z0-9._-]{1,30}@ford\.com$/i;
const DUMMY_NAMES = /^(test|demo|dummy|admin|user|guest|sample|abc|xyz|qwerty|asdf|foo|bar|temp|example)\d*$/i;

/** Returns an error message, or null when the credentials look like valid Ford credentials. */
export function validateFordCredentials(username, password) {
    const u = (username || '').trim();
    if (!u || !password) return 'User name and password are required.';
    if (!FORD_EMAIL_RE.test(u)) return 'This is not a valid credential. Please use your E-mail (e.g. cdsid@ford.com).';
    if (DUMMY_NAMES.test(u.split('@')[0])) return 'This is not a valid credential. Dummy / test accounts are not allowed.';
    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)
        || /^(password|12345678|qwerty|admin|test|dummy)/i.test(password)) {
        return 'This is not a valid credential. Password must be at least 8 characters with letters and numbers.';
    }
    return null;
}

/** Mask a user name so it is never shown in full, e.g. "ka*****@ford.com". */
export function maskUsername(name = '') {
    const [local, domain] = name.split('@');
    const visible = local.slice(0, 2);
    return `${visible}${'•'.repeat(Math.max(3, local.length - 2))}${domain ? '@' + domain : ''}`;
}

function PasswordInput({ value, onChange, onEnter, autoComplete, placeholder }) {
    const [show, setShow] = useState(false);
    return (
        <div style={{ position: 'relative', marginTop: 6 }}>
            <input style={{ ...input, marginTop: 0, paddingRight: '3.5rem' }} type={show ? 'text' : 'password'}
                value={value} onChange={onChange} autoComplete={autoComplete} placeholder={placeholder}
                onKeyDown={e => e.key === 'Enter' && onEnter && onEnter()} />
            <button type="button" onClick={() => setShow(s => !s)}
                style={{ position: 'absolute', right: 8, top: '50%', transform: 'translateY(-50%)', border: 'none',
                    background: 'transparent', color: '#3730A3', fontSize: '0.75rem', fontWeight: 700, cursor: 'pointer' }}>
                {show ? 'Hide' : 'Show'}
            </button>
        </div>
    );
}

function SettingsDialog({ onClose }) {
    const [saved, setSaved] = useState(getSavedCredentials());
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [confirm, setConfirm] = useState('');
    const [msg, setMsg] = useState(null);

    const onSave = async () => {
        const err = validateFordCredentials(username, password);
        if (err) return setMsg({ err: true, text: err });
        if (password !== confirm) return setMsg({ err: true, text: 'Passwords do not match.' });
        await saveCredentials(username, password);
        setSaved(getSavedCredentials());
        setUsername(''); setPassword(''); setConfirm('');
        setMsg(null);
        showToast('Credentials saved successfully!');
        onClose();
    };

    const onClear = () => {
        clearCredentials();
        setSaved(null);
        setUsername(''); setPassword(''); setConfirm('');
        setMsg(null);
        showToast('Credentials removed successfully.');
    };

    const fieldLabel = { display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.85rem', fontWeight: 700, color: '#1e293b', marginTop: '1.1rem' };
    const iconInput = (child) => (
        <div style={{ position: 'relative', marginTop: 8 }}>
            <span style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', color: '#94a3b8', zIndex: 1, display: 'flex' }}>{child.icon}</span>
            {child.el}
        </div>
    );
    const fancyInput = { ...input, marginTop: 0, padding: '0.75rem 0.9rem 0.75rem 2.6rem', borderRadius: 10, fontSize: '0.9rem', border: '1px solid #cbd5e1' };

    return (
        <div style={{ ...overlay, background: 'rgba(30,41,82,0.45)', backdropFilter: 'blur(4px)' }} onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
            <div role="dialog" aria-label="Settings" style={{ display: 'flex', width: 680, maxWidth: '95vw', background: '#fff', borderRadius: 16,
                overflow: 'hidden', boxShadow: '0 30px 70px rgba(15,23,42,0.35)', fontFamily: 'inherit' }}>

                {/* Left panel */}
                <div style={{ width: 150, flexShrink: 0, padding: '2rem 1.25rem', display: 'flex', flexDirection: 'column',
                    background: 'linear-gradient(180deg,#e0e7ff 0%,#dbeafe 55%,#c7d2fe 100%)', position: 'relative' }}>
                    <div style={{ alignSelf: 'center', width: 96, height: 96, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
                        background: 'radial-gradient(circle,#ffffff 0%,rgba(255,255,255,0.35) 70%)', boxShadow: '0 0 0 10px rgba(99,102,241,0.12)' }}>
                        <ShieldCheck size={52} color="#4338ca" strokeWidth={1.8} />
                    </div>
                    <h3 style={{ margin: '1.75rem 0 0.5rem', fontSize: '1.2rem', lineHeight: 1.2, color: '#0f172a' }}>Security Settings</h3>
                    <p style={{ margin: 0, fontSize: '0.75rem', color: '#475569', lineHeight: 1.5 }}>Protect your BRD and file downloads with secure credentials.</p>
                    <div style={{ marginTop: 'auto', display: 'flex', gap: 6, alignItems: 'flex-start', fontSize: '0.68rem', color: '#475569' }}>
                        <Lock size={14} color="#4338ca" /> <span>Your data is safe and encrypted</span>
                    </div>
                </div>

                {/* Right panel */}
                <div style={{ flex: 1, padding: '1.75rem 1.75rem 1.5rem', position: 'relative' }}>
                    <button onClick={onClose} aria-label="Close" style={{ position: 'absolute', right: 16, top: 16, border: 'none', background: 'transparent',
                        cursor: 'pointer', color: '#475569', display: 'flex' }}><X size={20} /></button>

                    <div style={{ display: 'flex', gap: 14, alignItems: 'center' }}>
                        <div style={{ width: 44, height: 44, borderRadius: '50%', background: '#e0e7ff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                            <SettingsIcon size={22} color="#4338ca" />
                        </div>
                        <div>
                            <h3 style={{ margin: 0, fontSize: '1.25rem', color: '#0f172a' }}>Database Access</h3>
                            <p style={{ margin: '0.2rem 0 0', fontSize: '0.8rem', color: '#64748b' }}>Enter your Ford credentials to access BRD and files.</p>
                        </div>
                    </div>

                    <div style={{ marginTop: '1.25rem', display: 'flex', alignItems: 'center', gap: 10, padding: '0.8rem 1rem', borderRadius: 10,
                        background: saved ? '#ecfdf5' : '#fff7ed', border: `1px solid ${saved ? '#86efac' : '#fed7aa'}`,
                        fontSize: '0.85rem', color: saved ? '#065f46' : '#9a3412' }}>
                        {saved ? <CheckCircle2 size={20} color="#16a34a" /> : <AlertTriangle size={20} color="#ea580c" />}
                        <span>{saved ? <>Configured for <b>{maskUsername(saved.username)}</b></> : 'No credentials configured yet'}</span>
                    </div>

                    <label style={fieldLabel}><Mail size={15} color="#475569" /> E-mail</label>
                    {iconInput({ icon: <Mail size={16} />, el: (
                        <input style={fancyInput} value={username} placeholder="cdsid@ford.com" onChange={e => setUsername(e.target.value)} autoComplete="off" />
                    ) })}

                    <label style={fieldLabel}><Lock size={15} color="#475569" /> Password</label>
                    <FancyPassword value={password} onChange={e => setPassword(e.target.value)} placeholder="Min. 8 characters, letters & numbers" baseStyle={fancyInput} />

                    <label style={fieldLabel}><Lock size={15} color="#475569" /> Confirm Password</label>
                    <FancyPassword value={confirm} onChange={e => setConfirm(e.target.value)} placeholder="Re-enter password" baseStyle={fancyInput} onEnter={onSave} />

                    {msg && <div style={{ marginTop: '0.9rem', padding: '0.55rem 0.75rem', borderRadius: 8, fontSize: '0.8rem',
                        background: msg.err ? '#fef2f2' : '#f0fdf4', color: msg.err ? '#b91c1c' : '#15803d',
                        border: `1px solid ${msg.err ? '#fecaca' : '#bbf7d0'}` }}>{msg.text}</div>}

                    <div style={{ borderTop: '1px solid #e2e8f0', margin: '1.25rem 0 1rem' }} />
                    <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
                        {saved && (
                            <button onClick={onClear} style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '0.7rem 1.1rem', borderRadius: 10,
                                border: '1px solid #fca5a5', background: '#fef2f2', color: '#dc2626', fontWeight: 700, cursor: 'pointer' }}>
                                <Trash2 size={16} /> Remove
                            </button>
                        )}
                        <div style={{ marginLeft: 'auto', display: 'flex', gap: '0.75rem' }}>
                            <button onClick={onClose} style={{ padding: '0.7rem 1.4rem', borderRadius: 10, border: '1px solid #cbd5e1',
                                background: '#f8fafc', color: '#334155', fontWeight: 700, cursor: 'pointer' }}>Cancel</button>
                            <button onClick={onSave} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '0.7rem 1.3rem', borderRadius: 10, border: 'none',
                                background: 'linear-gradient(135deg,#2563eb,#4338ca)', color: '#fff', fontWeight: 700, cursor: 'pointer',
                                boxShadow: '0 6px 16px rgba(67,56,202,0.35)' }}>
                                <Save size={16} /> Save credentials
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}

function FancyPassword({ value, onChange, placeholder, baseStyle, onEnter }) {
    const [show, setShow] = useState(false);
    return (
        <div style={{ position: 'relative', marginTop: 8 }}>
            <span style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', color: '#94a3b8', display: 'flex' }}><Lock size={16} /></span>
            <input style={{ ...baseStyle, paddingRight: '5rem' }} type={show ? 'text' : 'password'} value={value} onChange={onChange}
                placeholder={placeholder} autoComplete="new-password" onKeyDown={e => e.key === 'Enter' && onEnter && onEnter()} />
            <button type="button" onClick={() => setShow(s => !s)} style={{ position: 'absolute', right: 12, top: '50%', transform: 'translateY(-50%)',
                display: 'flex', alignItems: 'center', gap: 5, border: 'none', background: 'transparent', color: '#2563eb', fontWeight: 700,
                fontSize: '0.8rem', cursor: 'pointer' }}>
                {show ? <EyeOff size={16} color="#64748b" /> : <Eye size={16} color="#64748b" />} {show ? 'Hide' : 'Show'}
            </button>
        </div>
    );
}

function PromptDialog({ action, onResult }) {
    const configured = hasCredentials();
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState(null);

    const submit = async () => {
        if (!FORD_EMAIL_RE.test((username || '').trim())) return setError('This is not a valid credential. Please use your E-mail.');
        if (await verifyCredentials(username, password)) onResult(true);
        else setError('Invalid user name or password.');
    };

    const fieldLabel = { display: 'flex', alignItems: 'center', gap: 8, fontSize: '0.85rem', fontWeight: 700, color: '#1e293b', marginTop: '1.1rem' };
    const fancyInput = { ...input, marginTop: 0, padding: '0.75rem 0.9rem 0.75rem 2.6rem', borderRadius: 10, fontSize: '0.9rem', border: '1px solid #cbd5e1' };
    const primaryBtn = { display: 'flex', alignItems: 'center', gap: 8, padding: '0.7rem 1.3rem', borderRadius: 10, border: 'none',
        background: 'linear-gradient(135deg,#2563eb,#4338ca)', color: '#fff', fontWeight: 700, cursor: 'pointer', boxShadow: '0 6px 16px rgba(67,56,202,0.35)' };
    const cancelBtn = { padding: '0.7rem 1.4rem', borderRadius: 10, border: '1px solid #cbd5e1', background: '#f8fafc', color: '#334155', fontWeight: 700, cursor: 'pointer' };

    return (
        <div style={{ ...overlay, background: 'rgba(30,41,82,0.45)', backdropFilter: 'blur(4px)' }}>
            <div role="dialog" aria-label="Enter credentials" style={{ display: 'flex', width: 680, maxWidth: '95vw', background: '#fff', borderRadius: 16,
                overflow: 'hidden', boxShadow: '0 30px 70px rgba(15,23,42,0.35)', fontFamily: 'inherit' }}>

                {/* Left panel */}
                <div style={{ width: 150, flexShrink: 0, padding: '2rem 1.25rem', display: 'flex', flexDirection: 'column',
                    background: 'linear-gradient(180deg,#e0e7ff 0%,#dbeafe 55%,#c7d2fe 100%)' }}>
                    <div style={{ alignSelf: 'center', width: 96, height: 96, borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
                        background: 'radial-gradient(circle,#ffffff 0%,rgba(255,255,255,0.35) 70%)', boxShadow: '0 0 0 10px rgba(99,102,241,0.12)' }}>
                        <ShieldCheck size={52} color="#4338ca" strokeWidth={1.8} />
                    </div>
                    <h3 style={{ margin: '1.75rem 0 0.5rem', fontSize: '1.2rem', lineHeight: 1.2, color: '#0f172a' }}>Secure Access</h3>
                    <p style={{ margin: 0, fontSize: '0.75rem', color: '#475569', lineHeight: 1.5 }}>Verify your identity before downloading or exporting files.</p>
                    <div style={{ marginTop: 'auto', display: 'flex', gap: 6, alignItems: 'flex-start', fontSize: '0.68rem', color: '#475569' }}>
                        <Lock size={14} color="#4338ca" /> <span>Your data is safe and encrypted</span>
                    </div>
                </div>

                {/* Right panel */}
                <div style={{ flex: 1, padding: '1.75rem 1.75rem 1.5rem', position: 'relative' }}>
                    <button onClick={() => onResult(false)} aria-label="Close" style={{ position: 'absolute', right: 16, top: 16, border: 'none',
                        background: 'transparent', cursor: 'pointer', color: '#475569', display: 'flex' }}><X size={20} /></button>

                    <div style={{ display: 'flex', gap: 14, alignItems: 'center' }}>
                        <div style={{ width: 44, height: 44, borderRadius: '50%', background: '#e0e7ff', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                            <Lock size={22} color="#4338ca" />
                        </div>
                        <div>
                            <h3 style={{ margin: 0, fontSize: '1.25rem', color: '#0f172a' }}>Credentials Required</h3>
                            <p style={{ margin: '0.2rem 0 0', fontSize: '0.8rem', color: '#64748b' }}>Enter your Ford credentials to {action}.</p>
                        </div>
                    </div>

                    {!configured ? (
                        <>
                            <div style={{ marginTop: '1.25rem', display: 'flex', alignItems: 'center', gap: 10, padding: '0.8rem 1rem', borderRadius: 10,
                                background: '#fff7ed', border: '1px solid #fed7aa', fontSize: '0.85rem', color: '#9a3412' }}>
                                <AlertTriangle size={20} color="#ea580c" />
                                <span>No credentials are configured. Please set your E-mail and password in Settings first.</span>
                            </div>
                            <div style={{ borderTop: '1px solid #e2e8f0', margin: '1.25rem 0 1rem' }} />
                            <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'flex-end' }}>
                                <button style={cancelBtn} onClick={() => onResult(false)}>Cancel</button>
                                <button style={primaryBtn} onClick={() => { onResult(false); openSettings(); }}>
                                    <SettingsIcon size={16} /> Open Settings
                                </button>
                            </div>
                        </>
                    ) : (
                        <>
                            <div style={{ marginTop: '1.25rem', display: 'flex', alignItems: 'center', gap: 10, padding: '0.8rem 1rem', borderRadius: 10,
                                background: '#eff6ff', border: '1px solid #bfdbfe', fontSize: '0.85rem', color: '#1e40af' }}>
                                <ShieldCheck size={20} color="#2563eb" />
                                <span>Protected action, verification required.</span>
                            </div>

                            <label style={fieldLabel}><Mail size={15} color="#475569" /> E-mail</label>
                            <div style={{ position: 'relative', marginTop: 8 }}>
                                <span style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', color: '#94a3b8', display: 'flex' }}><Mail size={16} /></span>
                                <input style={fancyInput} value={username} autoFocus placeholder="cdsid@ford.com"
                                    onChange={e => setUsername(e.target.value)} autoComplete="off" />
                            </div>

                            <label style={fieldLabel}><Lock size={15} color="#475569" /> Password</label>
                            <FancyPassword value={password} onChange={e => setPassword(e.target.value)} placeholder="Enter your password"
                                baseStyle={fancyInput} onEnter={submit} />

                            {error && <div style={{ marginTop: '0.9rem', padding: '0.55rem 0.75rem', borderRadius: 8, fontSize: '0.8rem',
                                background: '#fef2f2', color: '#b91c1c', border: '1px solid #fecaca' }}>{error}</div>}

                            <div style={{ borderTop: '1px solid #e2e8f0', margin: '1.25rem 0 1rem' }} />
                            <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'flex-end' }}>
                                <button style={cancelBtn} onClick={() => onResult(false)}>Cancel</button>
                                <button style={primaryBtn} onClick={submit}><CheckCircle2 size={16} /> Verify &amp; Continue</button>
                            </div>
                        </>
                    )}
                </div>
            </div>
        </div>
    );
}

/** Open the Settings page (credential configuration). */
export function openSettings() {
    mount((close) => <SettingsDialog onClose={close} />);
}

/**
 * Ask the user for the saved credentials. Resolves `true` when verified, `false` when cancelled.
 * @param {string} action e.g. "download the BRD"
 */
export function requireCredentials(action = 'continue') {
    return new Promise((resolve) => {
        mount((close) => <PromptDialog action={action} onResult={(ok) => { close(); resolve(ok); }} />);
    });
}

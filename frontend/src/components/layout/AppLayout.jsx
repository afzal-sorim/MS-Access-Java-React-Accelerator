import React, { useMemo, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import { APP_NAME, NAV_ITEMS, colorFor, initials } from './navItems';

export default function AppLayout({ children }) {
    const [query, setQuery] = useState('');
    const location = useLocation();
    const q = query.trim().toLowerCase();
    const filtered = useMemo(
        () => NAV_ITEMS.filter((i) => !q || i.label.toLowerCase().includes(q)),
        [q],
    );
    const dataItems = filtered.filter((i) => i.data);
    const otherItems = filtered.filter((i) => !i.data);
    const current = NAV_ITEMS.find((i) => i.path !== '/' && location.pathname.startsWith(i.path));

    const renderLink = (i) => (
        <NavLink key={i.path} to={i.path} title={i.label}
                 className={({ isActive }) => (isActive ? 'active' : '')}>
            <span className="nav-dot" style={{ background: colorFor(i.label) }}>{initials(i.label)}</span>
            {i.label}
        </NavLink>
    );

    return (
        <div className="app">
            <aside className="sidebar">
                <div className="sidebar-brand">
                    <span className="logo">{initials(APP_NAME)}</span>
                    <span>{APP_NAME}</span>
                </div>
                <input className="sidebar-search" placeholder="Search screens…"
                       value={query} onChange={(e) => setQuery(e.target.value)} />
                <nav className="sidebar-nav">
                    <NavLink to="/" end className={({ isActive }) => (isActive ? 'active' : '')}>
                        <span className="nav-dot">⌂</span>Home
                    </NavLink>
                    {dataItems.length > 0 && <div className="sidebar-section">Data</div>}
                    {dataItems.map(renderLink)}
                    {otherItems.length > 0 && <div className="sidebar-section">Screens</div>}
                    {otherItems.map(renderLink)}
                  <a href="/data">Data</a>
      </nav>
            </aside>
            <div className="main">
                <header className="topbar">
                    <div className="topbar-title">{current ? current.label : 'Home'}</div>
                    <div className="topbar-user"><span className="avatar">U</span>User</div>
                </header>
                <main className="content">{children}</main>
            </div>
        </div>
    );
}

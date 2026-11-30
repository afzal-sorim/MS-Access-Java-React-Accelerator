import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import WizardApp from './WizardApp';
import './index.css';

export default function App() {
    return (
        <Router>
            <Routes>
                <Route path="/wizard/*" element={<WizardApp />} />

                <Route path="/" element={<Navigate to="/wizard" replace />} />
                <Route path="/login" element={<Navigate to="/wizard" replace />} />
            </Routes>
        </Router>
    );
}

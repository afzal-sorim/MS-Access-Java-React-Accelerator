import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import WizardApp from './WizardApp';
import LoginPage from './login/LoginPage';
import SignUpPage from './login/SignUpPage';
import ForgotPasswordPage from './login/ForgotPasswordPage';
import ResetPasswordPage from './login/ResetPasswordPage';
import SocialCallback from './login/SocialCallback';
import { AuthProvider } from './context/AuthContext';
import './index.css';

export default function App() {
    return (
        <AuthProvider>
            <Router>
                <Routes>
                    <Route path="/wizard/*" element={<WizardApp />} />
                    <Route path="/login" element={<LoginPage />} />
                    <Route path="/signup" element={<SignUpPage />} />
                    <Route path="/forgot-password" element={<ForgotPasswordPage />} />
                    <Route path="/reset-password" element={<ResetPasswordPage />} />
                    <Route path="/auth/callback" element={<SocialCallback />} />

                    <Route path="/" element={<Navigate to="/login" replace />} />
                </Routes>
            </Router>
        </AuthProvider>
    );
}

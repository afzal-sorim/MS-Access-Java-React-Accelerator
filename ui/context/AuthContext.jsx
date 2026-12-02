import React, { createContext, useContext, useState } from 'react';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
    const [user, setUser] = useState({
        name: 'Administrator',
        email: 'admin@access2java.com',
        role: 'admin'
    });

    const socialLogin = async (provider, code) => {
        const callbackPaths = {
            google: '/auth/google/callback',
            github: '/auth/github/callback',
        };
        const callbackPath = callbackPaths[provider];
        if (!callbackPath) {
            throw new Error(`Unsupported sign-in provider: ${provider}`);
        }

        const apiBase = import.meta.env.VITE_API_URL
            ? `${import.meta.env.VITE_API_URL}/api`
            : '/api';
        const redirectUri = `${window.location.origin}/auth/callback`;
        const query = new URLSearchParams({ code, redirect_uri: redirectUri });
        const authResponse = await fetch(`${apiBase}${callbackPath}?${query}`);
        const authData = await authResponse.json();
        if (!authResponse.ok) {
            throw new Error(authData.detail || 'Social sign-in failed.');
        }

        const userResponse = await fetch(`${apiBase}/auth/me`, {
            headers: { Authorization: `Bearer ${authData.access_token}` },
        });
        const currentUser = await userResponse.json();
        if (!userResponse.ok) {
            throw new Error(currentUser.detail || 'Could not load the signed-in user.');
        }

        localStorage.setItem('access_token', authData.access_token);
        setUser(currentUser);
    };

    const logout = () => {
        localStorage.removeItem('access_token');
        setUser(null);
    };

    return (
        <AuthContext.Provider value={{ user, setUser, logout, socialLogin }}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (!context) {
        return {
            user: { name: 'Administrator', email: 'admin@access2java.com', role: 'admin' },
            logout: () => {}
        };
    }
    return context;
}

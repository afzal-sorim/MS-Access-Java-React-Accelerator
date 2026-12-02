import React, { createContext, useContext, useState } from 'react';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
    const [user, setUser] = useState({
        name: 'Administrator',
        email: 'admin@access2java.com',
        role: 'admin'
    });

    const login = async (email, password, rememberMe) => {
        const loggedUser = {
            name: email ? email.split('@')[0] : 'Administrator',
            email: email || 'admin@access2java.com',
            role: 'admin'
        };
        setUser(loggedUser);
        return loggedUser;
    };

    const socialLogin = async (provider, code) => {
        const loggedUser = {
            name: 'Social User',
            email: `user@${provider || 'oauth'}.com`,
            role: 'admin'
        };
        setUser(loggedUser);
        return loggedUser;
    };

    const logout = () => {
        setUser(null);
    };

    return (
        <AuthContext.Provider value={{ user, setUser, login, socialLogin, logout }}>
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (!context) {
        return {
            user: { name: 'Administrator', email: 'admin@access2java.com', role: 'admin' },
            login: async (email) => ({ name: email || 'Admin', email }),
            socialLogin: async () => ({ name: 'Social User' }),
            logout: () => {}
        };
    }
    return context;
}

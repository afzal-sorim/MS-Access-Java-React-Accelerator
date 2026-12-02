import React, { createContext, useContext, useState } from 'react';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
    const [user, setUser] = useState({
        name: 'Administrator',
        email: 'admin@access2java.com',
        role: 'admin'
    });

    const logout = () => {
        setUser(null);
    };

    return (
        <AuthContext.Provider value={{ user, setUser, logout }}>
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

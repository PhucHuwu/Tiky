"use client";

import { createContext, useContext, useState, useEffect, ReactNode } from "react";

interface User {
    user_id: number;
    location?: string;
    age?: number;
}

interface UserContextType {
    user: User | null;
    isLoggedIn: boolean;
    login: (userId: number) => Promise<boolean>;
    logout: () => void;
    loading: boolean;
}

const UserContext = createContext<UserContextType | undefined>(undefined);

export function UserProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null);
    const [loading, setLoading] = useState(true);

    // Load user from localStorage on mount
    useEffect(() => {
        const savedUser = localStorage.getItem("tiky_user");
        if (savedUser) {
            try {
                setUser(JSON.parse(savedUser));
            } catch {
                localStorage.removeItem("tiky_user");
            }
        }
        setLoading(false);
    }, []);

    const login = async (userId: number): Promise<boolean> => {
        try {
            // Validate user exists by checking if they have any ratings
            const response = await fetch(`http://localhost:8000/api/recommendations/user/${userId}/history?page=1&page_size=1`);

            if (response.ok) {
                const userData: User = { user_id: userId };
                setUser(userData);
                localStorage.setItem("tiky_user", JSON.stringify(userData));
                return true;
            }

            // If no history, still allow login (user might be new)
            const userData: User = { user_id: userId };
            setUser(userData);
            localStorage.setItem("tiky_user", JSON.stringify(userData));
            return true;
        } catch (error) {
            console.error("Login failed:", error);
            return false;
        }
    };

    const logout = () => {
        setUser(null);
        localStorage.removeItem("tiky_user");
    };

    return <UserContext.Provider value={{ user, isLoggedIn: !!user, login, logout, loading }}>{children}</UserContext.Provider>;
}

export function useUser() {
    const context = useContext(UserContext);
    if (context === undefined) {
        throw new Error("useUser must be used within a UserProvider");
    }
    return context;
}

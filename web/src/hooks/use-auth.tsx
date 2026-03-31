import { createContext, useContext, useState, useCallback, type ReactNode } from "react";
import { setApiKey, clearApiKey, apiFetch } from "@/lib/api";

interface AuthContextType {
  isAuthenticated: boolean;
  login: (key: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [isAuthenticated, setIsAuthenticated] = useState(
    () => !!localStorage.getItem("admin_api_key")
  );

  const login = useCallback(async (key: string) => {
    setApiKey(key);
    try {
      await apiFetch("/admin/accounts");
      setIsAuthenticated(true);
    } catch {
      clearApiKey();
      setIsAuthenticated(false);
      throw new Error("Invalid API key");
    }
  }, []);

  const logout = useCallback(() => {
    clearApiKey();
    setIsAuthenticated(false);
  }, []);

  return (
    <AuthContext.Provider value={{ isAuthenticated, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be inside AuthProvider");
  return ctx;
}

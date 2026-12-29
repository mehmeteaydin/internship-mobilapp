import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  adminApi,
  ApiClientError,
  isAuthFailureError,
  setTransientErrorHandler,
  setUnauthorizedHandler,
} from "@/lib/api/client";
import type { AdminUser } from "@/lib/api/types";

interface AuthContextValue {
  admin: AdminUser | null;
  loading: boolean;
  connectionError: string | null;
  retryConnection: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function classifyAuthError(err: unknown): "unauthorized" | "transient" {
  return isAuthFailureError(err) ? "unauthorized" : "transient";
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [admin, setAdmin] = useState<AdminUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [connectionError, setConnectionError] = useState<string | null>(null);

  const verifySession = useCallback(async () => {
    try {
      const user = await adminApi.me();
      setAdmin(user);
      setConnectionError(null);
    } catch (err) {
      if (classifyAuthError(err) === "unauthorized") {
        setAdmin(null);
        setConnectionError(null);
      } else {
        setConnectionError(formatApiError(err));
      }
    }
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setAdmin(null);
      setConnectionError(null);
    });
    setTransientErrorHandler((msg) => setConnectionError(msg));
    void verifySession().finally(() => setLoading(false));
    return () => {
      setUnauthorizedHandler(null);
      setTransientErrorHandler(null);
    };
  }, [verifySession]);

  const retryConnection = useCallback(async () => {
    await verifySession();
  }, [verifySession]);

  const login = async (email: string, password: string) => {
    const res = await adminApi.login(email, password);
    setAdmin(res.admin);
    setConnectionError(null);
  };

  const logout = async () => {
    try {
      await adminApi.logout();
    } finally {
      setAdmin(null);
      setConnectionError(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{ admin, loading, connectionError, retryConnection, login, logout }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}

export function formatApiError(err: unknown): string {
  if (err instanceof ApiClientError) {
    return `${err.envelope.code}: ${err.envelope.message}`;
  }
  if (err instanceof Error) return err.message;
  return "Beklenmeyen bir hata oluştu.";
}

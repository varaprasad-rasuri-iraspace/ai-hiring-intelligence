// Supabase client for authentication
// This module provides auth utilities for the frontend

const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL;
const SUPABASE_ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

export interface User {
  id: string;
  email?: string;
  role?: string;
}

export interface AuthState {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
}

export interface AuthConfig {
  enabled: boolean;
  providers: string[];
  message: string;
}

// Check if Supabase is configured
export function isAuthEnabled(): boolean {
  return Boolean(SUPABASE_URL && SUPABASE_ANON_KEY);
}

// Get stored auth token
export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("sb_auth_token");
}

// Store auth token
export function setStoredToken(token: string): void {
  if (typeof window === "undefined") return;
  localStorage.setItem("sb_auth_token", token);
}

// Clear auth token
export function clearStoredToken(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem("sb_auth_token");
}

// Get auth headers for API requests
export function getAuthHeaders(): Record<string, string> {
  const token = getStoredToken();
  if (!token) return {};
  return {
    Authorization: `Bearer ${token}`,
  };
}

// Sign up with email/password
export async function signUp(
  email: string,
  password: string
): Promise<{ user: User; session: { access_token: string } } | { error: string }> {
  if (!isAuthEnabled()) {
    return { error: "Authentication not configured" };
  }

  try {
    const response = await fetch(`${SUPABASE_URL}/auth/v1/signup`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        apikey: SUPABASE_ANON_KEY!,
      },
      body: JSON.stringify({ email, password }),
    });

    const data = await response.json();

    if (!response.ok) {
      return { error: data.msg || data.message || "Sign up failed" };
    }

    return {
      user: { id: data.user.id, email: data.user.email },
      session: { access_token: data.session.access_token },
    };
  } catch (error) {
    return { error: error instanceof Error ? error.message : "Sign up failed" };
  }
}

// Sign in with email/password
export async function signIn(
  email: string,
  password: string
): Promise<{ user: User; session: { access_token: string } } | { error: string }> {
  if (!isAuthEnabled()) {
    return { error: "Authentication not configured" };
  }

  try {
    const response = await fetch(`${SUPABASE_URL}/auth/v1/token?grant_type=password`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        apikey: SUPABASE_ANON_KEY!,
      },
      body: JSON.stringify({ email, password }),
    });

    const data = await response.json();

    if (!response.ok) {
      return { error: data.msg || data.message || "Sign in failed" };
    }

    return {
      user: { id: data.user.id, email: data.user.email },
      session: { access_token: data.access_token },
    };
  } catch (error) {
    return { error: error instanceof Error ? error.message : "Sign in failed" };
  }
}

// Sign out
export async function signOut(): Promise<{ success: boolean }> {
  clearStoredToken();
  return { success: true };
}

// Get current user from backend
export async function getCurrentUser(): Promise<{
  authenticated: boolean;
  user: User | null;
  message: string;
}> {
  const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  try {
    const response = await fetch(`${API_BASE_URL}/auth/me`, {
      headers: {
        ...getAuthHeaders(),
      },
    });

    return await response.json();
  } catch {
    return {
      authenticated: false,
      user: null,
      message: "Failed to get current user",
    };
  }
}

// Get auth config from backend
export async function getAuthConfig(): Promise<AuthConfig> {
  const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  try {
    const response = await fetch(`${API_BASE_URL}/auth/config`);
    return await response.json();
  } catch {
    return {
      enabled: false,
      providers: [],
      message: "Failed to get auth config",
    };
  }
}

// Sign in with magic link (email)
export async function signInWithMagicLink(
  email: string
): Promise<{ success: boolean } | { error: string }> {
  if (!isAuthEnabled()) {
    return { error: "Authentication not configured" };
  }

  try {
    const response = await fetch(`${SUPABASE_URL}/auth/v1/magiclink`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        apikey: SUPABASE_ANON_KEY!,
      },
      body: JSON.stringify({ email }),
    });

    if (!response.ok) {
      const data = await response.json();
      return { error: data.msg || data.message || "Failed to send magic link" };
    }

    return { success: true };
  } catch (error) {
    return { error: error instanceof Error ? error.message : "Failed to send magic link" };
  }
}
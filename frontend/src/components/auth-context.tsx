"use client";

import {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  ReactNode,
} from "react";
import {
  User,
  AuthState,
  getStoredToken,
  setStoredToken,
  clearStoredToken,
  getCurrentUser,
  getAuthConfig,
  signIn,
  signUp,
  signOut as apiSignOut,
  AuthConfig,
} from "@/lib/supabase";

interface AuthContextType extends AuthState {
  signIn: (email: string, password: string) => Promise<{ error?: string }>;
  signUp: (email: string, password: string) => Promise<{ error?: string }>;
  signOut: () => Promise<void>;
  authConfig: AuthConfig | null;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [authConfig, setAuthConfig] = useState<AuthConfig | null>(null);

  // Initialize auth state
  useEffect(() => {
    const initAuth = async () => {
      try {
        // Get auth config first
        const config = await getAuthConfig();
        setAuthConfig(config);

        // If auth is not enabled, we're done
        if (!config.enabled) {
          setIsLoading(false);
          return;
        }

        // Check for existing token
        const token = getStoredToken();
        if (!token) {
          setIsLoading(false);
          return;
        }

        // Verify token with backend
        const result = await getCurrentUser();
        if (result.authenticated && result.user) {
          setUser(result.user);
        } else {
          // Token invalid, clear it
          clearStoredToken();
        }
      } catch (error) {
        console.error("Auth initialization failed:", error);
      } finally {
        setIsLoading(false);
      }
    };

    void initAuth();
  }, []);

  const handleSignIn = useCallback(
    async (email: string, password: string): Promise<{ error?: string }> => {
      if (!authConfig?.enabled) {
        return { error: "Authentication not configured" };
      }

      const result = await signIn(email, password);

      if ("error" in result) {
        return { error: result.error };
      }

      // Store token and update state
      setStoredToken(result.session.access_token);
      setUser(result.user);
      return {};
    },
    [authConfig]
  );

  const handleSignUp = useCallback(
    async (email: string, password: string): Promise<{ error?: string }> => {
      if (!authConfig?.enabled) {
        return { error: "Authentication not configured" };
      }

      const result = await signUp(email, password);

      if ("error" in result) {
        return { error: result.error };
      }

      // Store token and update state
      setStoredToken(result.session.access_token);
      setUser(result.user);
      return {};
    },
    [authConfig]
  );

  const handleSignOut = useCallback(async () => {
    await apiSignOut();
    clearStoredToken();
    setUser(null);
  }, []);

  const value: AuthContextType = {
    user,
    isLoading,
    isAuthenticated: user !== null,
    signIn: handleSignIn,
    signUp: handleSignUp,
    signOut: handleSignOut,
    authConfig,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}

// Higher-order component for protected routes
export function withAuth<P extends object>(
  Component: React.ComponentType<P>,
  options?: { fallback?: ReactNode }
): React.ComponentType<P> {
  return function ProtectedComponent(props: P) {
    const { isLoading, isAuthenticated, authConfig } = useAuth();

    // Still loading
    if (isLoading) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-gray-50">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
            <p className="mt-4 text-gray-600">Loading...</p>
          </div>
        </div>
      );
    }

    // Auth not enabled - show content anyway (development mode)
    if (!authConfig?.enabled) {
      return <Component {...props} />;
    }

    // Not authenticated - show fallback or redirect
    if (!isAuthenticated) {
      return options?.fallback || (
        <div className="min-h-screen flex items-center justify-center bg-gray-50">
          <div className="bg-white rounded-xl shadow-sm p-8 text-center max-w-md">
            <div className="w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg className="w-8 h-8 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
              </svg>
            </div>
            <h3 className="text-lg font-medium text-gray-900 mb-2">Authentication Required</h3>
            <p className="text-gray-500 mb-6">Please sign in to access this page.</p>
            <a
              href="/login"
              className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
            >
              Sign In
            </a>
          </div>
        </div>
      );
    }

    // Authenticated - render component
    return <Component {...props} />;
  };
}
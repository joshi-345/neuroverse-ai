import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

export type Role = "clinician" | "researcher" | "admin";
export interface SessionUser { id: string; email: string; role: Role; consentAcceptedAt?: string; }
interface AuthContextValue { user: SessionUser | null; loading: boolean; login(email: string, password: string): Promise<void>; signup(email: string, password: string): Promise<void>; logout(): Promise<void>; acceptConsent(): Promise<void>; }
const AuthContext = createContext<AuthContextValue | null>(null);

async function request(path: string, init?: RequestInit): Promise<Response> { return fetch(path, { credentials: "same-origin", headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) }, ...init }); }

async function parseError(response: Response): Promise<string> {
  try {
    const payload = await response.json() as { error?: string };
    return payload.error ?? "Authentication failed";
  } catch {
    return response.statusText || "Authentication failed";
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<SessionUser | null>(null);
  const [loading, setLoading] = useState(true);
  const refresh = useCallback(async () => { const response = await request("/api/auth/me"); setUser(response.ok ? await response.json() : null); }, []);
  useEffect(() => {
    void refresh().finally(() => setLoading(false));
    const interval = window.setInterval(() => { void refresh(); }, 60_000);
    return () => window.clearInterval(interval);
  }, [refresh]);
  const authenticate = async (path: string, email: string, password: string, role?: Role) => { const response = await request(path, { method: "POST", body: JSON.stringify(role ? { email, password, role } : { email, password }) }); if (!response.ok) throw new Error(await parseError(response)); setUser(await response.json()); };
  return <AuthContext.Provider value={{ user, loading, login: (email, password) => authenticate("/api/auth/login", email, password), signup: (email, password) => authenticate("/api/auth/signup", email, password, "researcher"), logout: async () => { await request("/api/auth/logout", { method: "POST" }); setUser(null); }, acceptConsent: async () => { const response = await request("/api/auth/consent", { method: "POST" }); if (!response.ok) throw new Error("Unable to record consent"); setUser(await response.json()); } }}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue { const context = useContext(AuthContext); if (!context) throw new Error("useAuth must be used inside AuthProvider"); return context; }

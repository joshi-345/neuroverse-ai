import type { ReactNode } from "react";
import { LogOut, ShieldAlert } from "lucide-react";
import { useAuth, type Role } from "./auth";
import { LoginPage } from "./LoginPage";

export function AuthGate({ children, roles }: { children: ReactNode; roles: Role[] }) {
  const { user, loading, logout, acceptConsent } = useAuth();
  if (loading) return <main className="min-h-screen grid place-items-center bg-slate-950 text-slate-300">Restoring secure session…</main>;
  if (!user) return <LoginPage />;
  if (!roles.includes(user.role)) return <main className="min-h-screen grid place-items-center bg-slate-950 p-6 text-slate-100"><section className="max-w-md rounded-xl border border-slate-800 bg-slate-900 p-6 text-center space-y-4"><ShieldAlert className="mx-auto text-amber-400" /><h1 className="font-bold">Restricted workspace</h1><p className="text-sm text-slate-400">Your {user.role} role cannot display patient data. Request clinician access from an administrator.</p><button onClick={() => void logout()} className="text-sm text-amber-300"><LogOut className="mr-1 inline h-4 w-4" />Sign out</button></section></main>;
  if (!user.consentAcceptedAt) return <main className="min-h-screen grid place-items-center bg-slate-950 p-6 text-slate-100"><section className="max-w-xl rounded-xl border border-slate-800 bg-slate-900 p-6 space-y-4"><h1 className="font-bold">Patient-data access confirmation</h1><p className="text-sm leading-6 text-slate-300">You are about to access research decision-support information containing patient data. Confirm that you have a legitimate treatment, research, or operational purpose and that applicable consent and institutional policies are satisfied.</p><div className="flex gap-3"><button onClick={() => void acceptConsent()} className="rounded bg-amber-400 px-4 py-2 font-semibold text-slate-950">Confirm and continue</button><button onClick={() => void logout()} className="rounded border border-slate-700 px-4 py-2">Sign out</button></div></section></main>;
  return <>{children}</>;
}

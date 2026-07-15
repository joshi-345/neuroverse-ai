import { createHmac, randomBytes, scryptSync, timingSafeEqual } from "crypto";
import type { NextFunction, Request, Response } from "express";

export type Role = "clinician" | "researcher" | "admin";
export interface AuthUser { id: string; email: string; role: Role; }
interface StoredUser extends AuthUser { passwordHash: string; salt: string; }
interface SessionPayload extends AuthUser { exp: number; consentAcceptedAt?: string; }

declare global { namespace Express { interface Request { auth?: SessionPayload; } } }

const users = new Map<string, StoredUser>();
const secret = process.env.AUTH_JWT_SECRET || (process.env.NODE_ENV === "production" ? "" : "development-only-change-me");
const sessionLifetimeSeconds = 60 * 60 * 8;

function encode(value: object): string { return Buffer.from(JSON.stringify(value)).toString("base64url"); }
function decode<T>(value: string): T { return JSON.parse(Buffer.from(value, "base64url").toString("utf8")) as T; }
function sign(value: string): string { return createHmac("sha256", secret).update(value).digest("base64url"); }

function makeToken(payload: SessionPayload): string {
  const body = encode(payload);
  return `${body}.${sign(body)}`;
}

function readToken(request: Request): SessionPayload | null {
  if (!secret) return null;
  const cookie = request.headers.cookie?.split(";").map((part) => part.trim()).find((part) => part.startsWith("nv_session="));
  if (!cookie) return null;
  const [body, signature] = cookie.slice("nv_session=".length).split(".");
  const expected = Buffer.from(sign(body));
  const received = Buffer.from(signature);
  if (!body || !signature || expected.length !== received.length || !timingSafeEqual(expected, received)) return null;
  const payload = decode<SessionPayload>(body);
  return payload.exp > Math.floor(Date.now() / 1000) ? payload : null;
}

function issueSession(response: Response, user: AuthUser, consentAcceptedAt?: string): void {
  const payload: SessionPayload = { ...user, exp: Math.floor(Date.now() / 1000) + sessionLifetimeSeconds, consentAcceptedAt };
  response.cookie("nv_session", makeToken(payload), { httpOnly: true, sameSite: "strict", secure: process.env.NODE_ENV === "production", maxAge: sessionLifetimeSeconds * 1000, path: "/" });
}

export function signup(email: string, password: string, role: Role = "researcher"): AuthUser {
  const normalized = email.trim().toLowerCase();
  if (!/^\S+@\S+\.\S+$/.test(normalized)) throw new Error("A valid email address is required");
  if (password.length < 12) throw new Error("Password must be at least 12 characters");
  if (users.has(normalized)) throw new Error("An account already exists for this email");
  const salt = randomBytes(16).toString("hex");
  const user: StoredUser = { id: randomBytes(16).toString("hex"), email: normalized, role, salt, passwordHash: scryptSync(password, salt, 64).toString("hex") };
  users.set(normalized, user);
  return { id: user.id, email: user.email, role: user.role };
}

export function login(email: string, password: string): AuthUser | null {
  const user = users.get(email.trim().toLowerCase());
  if (!user) return null;
  const candidate = scryptSync(password, user.salt, 64).toString("hex");
  if (!timingSafeEqual(Buffer.from(candidate), Buffer.from(user.passwordHash))) return null;
  return { id: user.id, email: user.email, role: user.role };
}

export function createSession(response: Response, user: AuthUser, consentAcceptedAt?: string): void { issueSession(response, user, consentAcceptedAt); }
export function clearSession(response: Response): void { response.clearCookie("nv_session", { httpOnly: true, sameSite: "strict", secure: process.env.NODE_ENV === "production", path: "/" }); }

export function requireAuth(roles?: Role[]) {
  return (request: Request, response: Response, next: NextFunction): void => {
    const session = readToken(request);
    if (!session) { response.status(401).json({ error: "Session missing or expired" }); return; }
    if (roles && !roles.includes(session.role)) { response.status(403).json({ error: "Your role is not authorized for this action" }); return; }
    request.auth = session;
    next();
  };
}

export function requireConsent(request: Request, response: Response, next: NextFunction): void {
  if (!request.auth?.consentAcceptedAt) { response.status(428).json({ error: "Patient-data consent is required" }); return; }
  next();
}

export function currentSession(request: Request): SessionPayload | null { return readToken(request); }

# Authentication and authorization

NeuroVerse uses an Express-managed, signed session cookie (`nv_session`) rather
than a token in browser storage. It is `HttpOnly`, `SameSite=Strict`, scoped to
the application path, and marked `Secure` in production. Sessions expire after
eight hours; the frontend checks session status every minute and returns to the
sign-in page after expiry.

## Roles

- `clinician` and `admin` may enter the patient-data workspace after recording
  an access confirmation.
- `researcher` may use research endpoints but is deliberately blocked from the
  patient-data workspace.
- Sign-up creates a `researcher` account. Clinician/admin role assignment must
  be controlled by an institutional identity/provisioning system; self-service
  privilege escalation is not permitted.

## Deployment requirement

The current credential store is an in-process development adapter. It hashes
passwords with scrypt but does not persist users across restart. Before any
deployment, replace that adapter with a durable identity provider or database
backed store and set a high-entropy `AUTH_JWT_SECRET`. The module boundary in
`server/auth.ts` is intentionally suitable for that SSO/OIDC replacement.

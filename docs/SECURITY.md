# Threat model and security posture

| Threat | Implemented control | Residual limitation |
|---|---|---|
| Cross-user access | Every dataset/run access is owner scoped; account existence checked on every request | No organizational RBAC or DB RLS |
| Password theft | Scrypt with random salt; no plaintext stored | No MFA, password-reset or email verification |
| Forged token | HS256, issuer/audience/expiration; random local secret or configured server secret | No individual session revocation; logout clears browser memory |
| SQL injection and destructive actions | Fixed SQL templates with bound parameters; no arbitrary model SQL or raw DB connection endpoint | PostgreSQL app role can perform approved writes; dedicated analyst read-only role is future hardening |
| Prompt injection | Enumerated intent; fixed tools; local rejection of destructive requests; no arbitrary generated code | Classifier can misroute a legitimate question; user verifies results |
| Data leakage to LLM | Optional explicit consent and question only; provider secrets server-side | Sensitive question wording still reaches provider |
| XSS | Escape untrusted UI text, same-origin JS and CSP, no arbitrary rendered HTML | Independent browser security tests needed |
| Resource abuse | Input length, file/row limits, local rate limiter, provider timeout, bounded graph | Single-process limit; add proxy/body limits, background workers and shared quotas |
| Data integrity | Quality metrics, fixed deterministic analytics, validation checks, persisted audit | Audit records not tamper-proof, no cryptographic signing |
| Data retention | User deletion cascades; dataset deletion removes reports | Backups, external logs and retention policy are not present |

The system is designed to run on loopback, not expose publicly. HTTPS/TLS, trusted-origin configuration, key rotation, backup/restore, proper PostgreSQL roles/policies, secret storage, operational monitoring and review are prerequisites for production. Don't ingest confidential data without authorization and safeguards. Store synthetic data in demonstrations.

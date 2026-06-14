# Security Review Checklist for Pull Requests

Use this checklist when reviewing a PR to ensure security concerns are addressed.

- [ ] **Input Validation**
  - Are all external inputs validated and sanitized?
  - Are any SQL/NoSQL queries built using string interpolation?
  - Are file paths constructed from user data safely (no path traversal)?

- [ ] **Authentication & Authorization**
  - Does the change affect authentication logic or session handling?
  - Are privilege checks present for newly added endpoints or commands?
  - Are JWTs or other tokens verified correctly?

- [ ] **Cryptography**
  - No hard‑coded secrets, API keys, or passwords.
  - Are cryptographic primitives used from a vetted library (`cryptography`, `hashlib` with proper modes)?
  - Is randomness sourced from a secure RNG (`secrets` or `os.urandom`)?

- [ ] **Code Execution & Deserialization**
  - Avoid `eval`, `exec`, `pickle.load`, `yaml.load` with unsafe loader.
  - Ensure any deserialization uses safe alternatives (`json`, `yaml.safe_load`).

- [ ] **Data Exposure**
  - No sensitive data (PII, secrets) logged or returned in API responses.
  - Error messages do not leak internal details.

- [ ] **Dependency Safety**
  - Verify updated dependencies do not introduce known CVEs (handled by CI, but double‑check for major version bumps).

- [ ] **Miscellaneous**
  - Ensure `git‑secrets` pre‑commit hook is active.
  - Confirm that any new scripts have proper shebangs and do not execute with elevated privileges.

> If any item is unchecked, request clarification or remediation before merging.

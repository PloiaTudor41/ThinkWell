# Security Policy

We take security seriously. If you discover a security vulnerability in this project, please follow these steps to report it responsibly:

1. **Do not** publish the details publicly.
2. Email the security team at **security@thinkwell.example.com** (or open a private issue if you do not have an email).
3. Include:
   - A concise description of the vulnerability.
   - Steps to reproduce or a proof‑of‑concept.
   - The impact you believe it could have.
4. We will acknowledge receipt within 48 hours and aim to provide a fix or mitigation timeline as quickly as possible.

---

### Supported Security Tools
- **Bandit** – static analysis for common Python security issues.
- **Safety** – scans dependencies for known vulnerabilities.
- **Semgrep** – custom security‑audit rules.
- **Git‑Secrets** – prevents committing secrets.

All of these are enforced in our CI pipeline (see `.github/workflows/security.yml`).

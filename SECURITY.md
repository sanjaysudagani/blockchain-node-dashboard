# Security Policy

## Supported Versions

Security fixes are applied to the latest release on the default branch.

## Reporting A Vulnerability

Please do not open a public issue for a suspected vulnerability. Use GitHub's
private vulnerability reporting feature for this repository.

Include:

- affected version or commit
- reproduction steps
- potential impact
- suggested mitigation if known

## Security Principles

- RPC probes are read-only.
- The project does not store private keys.
- The project does not sign or submit transactions.
- Public example endpoints are for demonstrations only.
- Secrets and private RPC URLs should be injected at runtime and kept out of
  source control.

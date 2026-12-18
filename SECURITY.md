# Security Policy

This repository contains defensive detection specifications, Sigma rules, synthetic audit log fixtures, and local verification tooling. It does not include offensive code, exploit payloads, or scanning utilities.

## Supported Versions

Only the `main` branch is actively maintained.

## Reporting a Vulnerability or Rule Defect

If you find a security issue in the Python tooling (for example, unsafe YAML loading, path traversal, or command injection) or a critical logic flaw in a detection rule that causes silent bypasses:

1. Open a private security advisory on GitHub for `Protector47/cloud-detection-engineering-reference`, or contact the maintainer through [protector47.com](https://www.protector47.com/).
2. Include the affected file path, reproduction steps, and a minimal synthetic event if applicable.
3. Do not include real customer logs, live credentials, account IDs, or tenant identifiers in reports or pull requests.

Reports are reviewed on a best-effort basis and fixed on `main` with accompanying regression fixtures.

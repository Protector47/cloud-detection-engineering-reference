# Triage and Containment Runbook

When a control-plane alert fires, prioritize preserving telemetry and revoking active credentials before cleaning up modified resources.

## 1. Verify Telemetry Integrity First

- If the alert involves `StopLogging`, `DeleteSink`, `diagnosticSettings/delete`, or webhook deletion, assume an attacker may be creating a blind spot.
- Re-enable logging or restore the sink immediately, then pull raw provider logs (CloudTrail Event History, Entra Audit API, GCP Cloud Logging) to inspect the gap.

## 2. Identify the Actor and Blast Radius

- Capture the exact principal (`userIdentity.arn`, `initiatedBy`, `principalEmail`, or `user.username`), source IP, user agent, and authentication method (MFA, OIDC, static key, or session token).
- Pivot on the principal and source IP across the prior 24 hours to list every read, create, and policy mutation call.
- Check for persistence artifacts: newly created IAM access keys, Entra app secrets or federated credentials, GCP service account keys, or Kubernetes `ClusterRoleBinding` objects.

## 3. Contain Active Access

- **AWS**: Attach an explicit deny-all inline policy or revoke active STS sessions (`aws:TokenIssueTime` condition), deactivate newly created access keys, and rotate compromised IAM credentials.
- **Azure / Entra ID**: Revoke user refresh tokens (`revokeSignInSessions`), disable the compromised user or service principal, and delete unauthorized app secrets or federated credentials.
- **GCP**: Disable the service account or delete newly minted user-managed keys, revoke OAuth sessions for workspace users, and restore any KMS key scheduled for destruction (`RestoreCryptoKeyVersion`).
- **Kubernetes**: Delete unauthorized `ClusterRoleBinding` or `RoleBinding` objects, evict malicious privileged pods, and rotate exposed ServiceAccount tokens or workload secrets.

## 4. Document and Feed Back into Detections

- Save sanitized copies of the triggering events as synthetic fixtures under `fixtures/`.
- Add regression tests if a real incident exposed a field variation or bypass in an existing Sigma rule.

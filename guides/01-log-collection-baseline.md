# Log Collection Baseline

Control-plane detections only fire when the underlying audit streams are complete, immutable, and delivered to a central sink outside the workload account.

## AWS CloudTrail

- Enable an Organization Trail covering all regions and global service events (IAM, STS, CloudFront).
- Deliver logs to a dedicated Log Archive account S3 bucket with Object Lock (Compliance or Governance mode) and SSE-KMS encryption.
- Enable CloudTrail log file validation so tampering with stored digests is detectable.
- Keep management events enabled for both Read and Write operations. Add S3 and Lambda data events only for high-value buckets or functions to control ingest cost.

## Azure and Entra ID

- Export Entra ID `AuditLogs`, `SignInLogs`, `NonInteractiveUserSignInLogs`, and `ServicePrincipalSignInLogs` to a central Log Analytics workspace or SIEM via Diagnostic Settings.
- At the subscription and management group level, forward Azure Activity Logs (`Administrative`, `Security`, `Policy`) using Azure Policy so new subscriptions inherit forwarding automatically.
- Restrict `Microsoft.Insights/diagnosticSettings/delete` via custom RBAC roles and resource locks on the logging workspace.

## GCP Audit Logs

- Admin Activity audit logs are enabled by default and cannot be disabled, but they are only retained in the local project bucket unless exported.
- Create an aggregated Organization Sink (with `includeChildren=true`) writing `_Required` and `_Default` audit logs to a central security project (Cloud Storage with Bucket Lock or BigQuery/SIEM).
- Enable Data Access audit logs selectively for IAM, KMS, Secret Manager, and sensitive GCS buckets.

## Kubernetes Audit Logs

- Configure the kube-apiserver audit policy to log `RequestResponse` for `clusterrolebindings`, `rolebindings`, `mutatingwebhookconfigurations`, `validatingwebhookconfigurations`, and `pods/exec`.
- Log `Metadata` (not `RequestResponse`) for `secrets` and `configmaps` so secret material is not duplicated into log storage.
- For managed clusters (EKS, AKS, GKE), enable control-plane `audit` log export to the cloud logging backend and verify retention matches incident response requirements.

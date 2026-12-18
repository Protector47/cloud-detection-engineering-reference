# Tuning and False Positives

High-severity control-plane rules fail in practice when teams suppress entire alert types instead of scoping narrow, verifiable exclusions.

## Scope Exclusions to Verified Automation Identities

- Never exclude a whole account, subscription, project, or namespace when a single automation principal is noisy.
- Bind exclusions to immutable principal identifiers: AWS IAM role ARN plus session name pattern, Entra ID application ID, GCP service account email, or Kubernetes `system:serviceaccount:<ns>:<name>`.
- Review exclusions quarterly. Remove temporary migration exceptions as soon as the change window closes.

## Separate Denied Attempts from Successful Changes

- Most rules in `rules/` filter out `AccessDenied`, `PERMISSION_DENIED` (gRPC status code 7), or HTTP `403` to keep high-severity paging focused on actual state changes.
- Keep denied attempts in a separate low-priority hunting query or threshold alert (for example, 10+ denied IAM or RBAC mutations from one principal in 5 minutes) to catch reconnaissance and privilege probing without paging on-call for misconfigured CI jobs.

## Handle IaC and GitOps Pipelines Cleanly

- Terraform, Pulumi, Crossplane, and ArgoCD routinely modify IAM policies, webhooks, and diagnostic settings.
- Tag or route expected IaC changes through dedicated automation identities that can only be assumed by protected CI/CD branches with OIDC subject pinning.
- Alert at critical severity whenever a human user or non-IaC role performs a control-plane mutation on a resource managed by GitOps.

## Avoid Over-Filtering Break-Glass Accounts

- Break-glass identities (AWS Root, Entra emergency access accounts, Kubernetes cluster-admin break-glass groups) should never be excluded from alerting.
- Expected break-glass usage is rare enough that every invocation warrants immediate ticket correlation and out-of-band confirmation.

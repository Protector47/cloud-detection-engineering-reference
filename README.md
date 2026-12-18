![Cloud Detection Engineering Reference](assets/banner.svg)

# Cloud Detection Engineering Reference

[![CI](https://github.com/Protector47/cloud-detection-engineering-reference/actions/workflows/ci.yml/badge.svg)](https://github.com/Protector47/cloud-detection-engineering-reference/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Cross-cloud control-plane detection engineering reference covering AWS CloudTrail, Azure / Entra ID, GCP Audit Logs, and Kubernetes Audit. Every catalog entry pairs concrete control-plane signals with false-positive notes, triage steps, and verification queries. Sixteen core detections ship with standalone Sigma rules and synthetic JSONL replay fixtures tested in CI.

## What Is Inside

- **Detection Catalog (`detections/`)**: 32 structured YAML detection specifications across AWS, Azure/Entra, GCP, and Kubernetes (8 per platform), mapped to 1 or 2 high-level tactics each.
- **Sigma Rules (`rules/`)**: 16 Sigma YAML rules (4 per platform) with explicit exclusions for common benign automation and denied calls.
- **Synthetic Fixtures (`fixtures/`)**: 40 synthetic JSONL audit events covering every Sigma rule with both positive (alert-triggering) and negative (benign/filtered) scenarios.
- **Replay Engine (`tools/replay_check.py`)**: Standalone Python 3 CLI (stdlib + PyYAML) that evaluates Sigma rules against JSONL streams, supporting nested dotted field resolution, modifiers (`|contains`, `|startswith`, `|endswith`, `|all`), and boolean/quantifier conditions.
- **Defender Guides (`guides/`)**: Practical baselines for log collection, false-positive tuning, triage and containment, and safe detection testing.
- **Generated Index (`docs/detection-index.md`)**: Auto-generated Markdown table kept in sync with `detections/*.yaml` by CI.

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Verify all 40 synthetic audit events against all 16 Sigma rules
python3 tools/replay_check.py --verify-fixtures

# Validate catalog schema, Sigma metadata, and positive/negative fixture coverage
python3 scripts/validate_catalog.py

# Check dash policy and generated index freshness
python3 scripts/check_dashes.py
python3 scripts/build_index.py --check

# Run full pytest suite
pytest -v
```

Scan any local JSONL audit log stream with the included Sigma rules:

```bash
python3 tools/replay_check.py --rules rules/ --input fixtures/aws_cloudtrail.jsonl
```

## Platform Coverage

| Platform | Catalog File | Detections | Sigma Rules | Synthetic Fixtures |
| --- | --- | ---: | ---: | ---: |
| AWS CloudTrail | [`detections/01-aws-cloudtrail.yaml`](detections/01-aws-cloudtrail.yaml) | 8 | 4 | [`fixtures/aws_cloudtrail.jsonl`](fixtures/aws_cloudtrail.jsonl) (10) |
| Azure / Entra ID | [`detections/02-azure-entra-activity.yaml`](detections/02-azure-entra-activity.yaml) | 8 | 4 | [`fixtures/azure_entra_activity.jsonl`](fixtures/azure_entra_activity.jsonl) (10) |
| GCP Audit Logs | [`detections/03-gcp-audit-logs.yaml`](detections/03-gcp-audit-logs.yaml) | 8 | 4 | [`fixtures/gcp_audit.jsonl`](fixtures/gcp_audit.jsonl) (10) |
| Kubernetes Audit | [`detections/04-kubernetes-audit.yaml`](detections/04-kubernetes-audit.yaml) | 8 | 4 | [`fixtures/k8s_audit.jsonl`](fixtures/k8s_audit.jsonl) (10) |
| **Total** | [`docs/detection-index.md`](docs/detection-index.md) | **32** | **16** | **40** |

## Defender Guides

1. [Log Collection Baseline](guides/01-log-collection-baseline.md)
2. [Tuning and False Positives](guides/02-tuning-and-false-positives.md)
3. [Triage and Containment Runbook](guides/03-triage-and-containment-runbook.md)
4. [Testing Detections Safely](guides/04-testing-detections-safely.md)

## Repository Scope

This repository is strictly defensive. All fixtures are synthetic and contain placeholder identifiers only. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md) for contribution standards and reporting guidelines.

---

Maintained by [Protector47](https://github.com/Protector47) | [protector47.com](https://www.protector47.com/)

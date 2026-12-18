# Testing Detections Safely

Validate detection logic offline with synthetic fixtures before touching any live cloud environment.

## Offline Synthetic Replay (Default)

Use `tools/replay_check.py` to test every Sigma rule against synthetic JSONL audit streams without needing cloud credentials or incurring API calls:

```bash
python3 tools/replay_check.py --verify-fixtures
```

Every rule in `rules/` must have:
- At least one **positive** event that matches the rule and triggers the expected rule UUID.
- At least one **negative** event (for example, a denied API call, an approved IaC principal, or a non-matching parameter) that must not trigger any rule.

## Scanning Exported Log Samples

To run the repository rules against a local JSONL export from your SIEM or log archive:

```bash
python3 tools/replay_check.py --rules rules/ --input /path/to/exported-events.jsonl --json
```

Strip secrets, tokens, and real account identifiers before sharing or committing any sample event.

## Live Sandbox Validation

When validating end-to-end SIEM ingestion and alerting pipelines:
- Run tests only in an isolated, dedicated detection-engineering sandbox account, subscription, project, or ephemeral kind/k3s cluster.
- Use read-safe or reversible mutations (for example, creating and immediately deleting a tagged test bucket or non-privileged test role) during a logged test window.
- Measure two metrics for every test: **detection accuracy** (did the rule fire with the expected fields?) and **time to alert** (latency from cloud API call to SIEM alert).

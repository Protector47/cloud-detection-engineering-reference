# Contributing

Contributions that improve detection accuracy, reduce false positives, or expand synthetic fixture coverage are welcome. All content must stay strictly defensive.

## Adding or Updating a Detection

1. Add or edit the entry in the relevant file under `detections/`.
   - Use a unique sequential ID (`AWS-DET-xxx`, `AZ-DET-xxx`, `GCP-DET-xxx`, `K8S-DET-xxx`).
   - Keep `tactic` to 1 or 2 high-level parent tactics (for example: `Defense Evasion`, `Privilege Escalation`, `Persistence`, `Credential Access`, `Impact`).
   - Include concrete `false_positives`, `triage_steps`, and a concise `verification_query`.
2. If you add a Sigma rule under `rules/`:
   - Link it from the catalog entry using `rule_file`.
   - Use a unique UUID in `id` and high-level `attack.<tactic>` tags only.
   - Add at least one positive (alert-triggering) and one negative (benign or filtered) synthetic event to the matching file under `fixtures/`.
3. Regenerate the Markdown index:
   ```bash
   python3 scripts/build_index.py
   ```

## Writing Style

- Write short, direct engineering notes.
- Do not use em dashes (U+2014) or en dashes (U+2013) anywhere in repository files. Use commas, periods, colons, or parentheses instead.
- Never commit real cloud account IDs, tenant IDs, secrets, or production log excerpts. Use synthetic placeholders such as `111122223333` or `example.internal`.

## Local Verification

Run all checks before opening a pull request:

```bash
python3 scripts/check_dashes.py
python3 scripts/validate_catalog.py
python3 scripts/build_index.py --check
python3 tools/replay_check.py --verify-fixtures
pytest -v
```

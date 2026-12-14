# Code Review Guidelines

**Owner:** Rohan Iyer (Principal Engineer) · **Last reviewed:** May 2026

## For authors
- Keep PRs under **400 changed lines**. Split bigger changes.
- Write a description: what changed, why, and how you tested it. Link the Jira ticket (e.g. `LED-1234`).
- Every PR needs **1 approval**. Changes to payments-service or database migrations need **2 approvals**, one from the owning team.

## For reviewers
- Respond within **1 working day**.
- Prefix optional comments with `nit:`.
- Check for tests, error handling, logging of sensitive data (never log card numbers, UPI IDs or PAN), and backwards compatibility.

## Merging
Squash and merge. The author merges after approval, not the reviewer.

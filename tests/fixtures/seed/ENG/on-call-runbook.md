# On-call Runbook

**Owner:** Platform team · **Last reviewed:** September 2026

## Rotation
- One primary and one secondary on-call engineer per week. Handover is **Monday 11:00 IST**.
- Schedule and paging run through **PagerDuty**. On-call allowance is **₹5,000 per week**.

## Severity levels
| Severity | Example | Response time |
|---|---|---|
| SEV1 | Payments down for all customers | Acknowledge in 5 minutes |
| SEV2 | One feature broken for many customers | 15 minutes |
| SEV3 | Minor bug, workaround exists | Next working day |

## When you are paged
1. Acknowledge in PagerDuty.
2. For SEV1/SEV2, open an incident channel in Slack with `/incident new`.
3. Check the Grafana "Ledgerly Overview" dashboard and Sentry for recent errors.
4. If a recent deploy is the likely cause, **roll back first, debug later** (see [[Deployment Process]]).
5. Escalate to the secondary after 20 minutes without progress, and to the Engineering Manager (Neha Kapoor) for any SEV1.

## After the incident
A blameless postmortem is required for every SEV1 and SEV2, published within **5 working days**.

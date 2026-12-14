# Postmortem: Payments Outage, 12 March 2026

**Severity:** SEV1 · **Duration:** 47 minutes (14:05 to 14:52 IST) · **Author:** Kiran Das

## Summary
UPI payments failed for all customers for 47 minutes. About 1,900 payment attempts failed. Card payments were not affected.

## Root cause
A config change set the Razorpay webhook secret from the wrong environment variable. Payment confirmations from Razorpay failed signature checks, so payments-service marked them as failed.

## Timeline
- 13:58 Config change deployed with a routine release
- 14:05 Alert: UPI success rate below 50%
- 14:11 On-call acknowledged and opened #inc-0312-payments
- 14:40 Cause found in payments-service logs
- 14:52 Rollback completed; success rate back to normal

## What went well
Alerting fired within 7 minutes. Rollback worked first time.

## Action items
| Action | Owner | Status |
|---|---|---|
| Validate secrets at service startup | Kiran Das | Done |
| Add a staging test that sends a real signed webhook | Payments team | Done |
| Reconcile and retry the failed payments | Support + Payments | Done |

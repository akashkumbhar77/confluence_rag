@@@ ENG | Engineering Home | Backend Deployment History
What was deployed to production, what was rolled back and why. The rules for deploying are in [[Deployment Process]].

- [[Production Deployment Log: January to June 2026]]
- [[Production Deployment Log: July to September 2026]]
- [[Production Deployment Log: October to December 2026]]
- [[Rollback Log 2026]]
- [[Backend Database Migration Log 2026]]

**Owner:** Platform team

@@@ ENG | Backend Deployment History | Production Deployment Log: January to June 2026
**Owner:** Platform team · **Last reviewed:** July 2026

Only notable deployments are listed. Small changes are in the #deploys channel. Versions are image tags.

## January to March 2026

| Date | Service | Version | Change | Deployed by | Result |
|---|---|---|---|---|---|
| Mon 5 Jan | api-gateway | 2026.01.1 | Opens `/mobile/v3` to all app versions | Manish Gupta | OK |
| Wed 14 Jan | invoice-service | 2026.01.3 | New PDF layout for Khata 3.0 | Shreya Ghosh | OK |
| Tue 10 Feb | notify-service | 2026.02.2 | Reminder schedule API for the mobile app | Manish Gupta | OK |
| Thu 12 Mar | payments-service | 2026.03.2 | Routine release with a configuration change | Kiran Das | Rolled back at 14:52, SEV1 |
| Tue 17 Mar | payments-service | 2026.03.3 | Checks all secrets at startup | Kiran Das | OK |
| Wed 25 Mar | invoice-service | 2026.03.5 | Prepares invoice series for the new financial year | Shreya Ghosh | OK |

## April to June 2026

| Date | Service | Version | Change | Deployed by | Result |
|---|---|---|---|---|---|
| Wed 1 Apr | invoice-service | 2026.04.1 | Fix for slow invoice numbering | Shreya Ghosh | OK, hotfix for SEV2 |
| Tue 7 Apr | payments-service | 2026.04.2 | `GET /payments/{id}` supports app polling | Kiran Das | OK |
| Mon 11 May | api-gateway | 2026.05.1 | GSTIN lookup endpoint with caching | Manish Gupta | OK |
| Wed 20 May | notify-service | 2026.05.3 | Backup SMS route for OTP messages | Manish Gupta | OK |
| Tue 16 Jun | web-app | 2026.06.2 | Dashboard charts rewritten | Frontend team | Rolled back, see the rollback log |
| Thu 18 Jun | web-app | 2026.06.3 | Dashboard charts, fixed | Frontend team | OK |

@@@ ENG | Backend Deployment History | Production Deployment Log: July to September 2026
**Owner:** Platform team · **Last reviewed:** October 2026

## July 2026

| Date | Service | Version | Change | Deployed by | Result |
|---|---|---|---|---|---|
| Wed 1 Jul | api-gateway | 2026.07.1 | Switches off `/mobile/v2`, returns 410 Gone | Manish Gupta | OK |
| Tue 14 Jul | invoice-service | 2026.07.2 | PDF workers split from the API | Shreya Ghosh | OK |
| Thu 23 Jul | payments-service | 2026.07.4 | Nightly reconciliation with Razorpay | Kiran Das | OK |

## August 2026

| Date | Service | Version | Change | Deployed by | Result |
|---|---|---|---|---|---|
| Mon 3 Aug | notify-service | 2026.08.1 | Two reminder templates for experiment E-04 | Manish Gupta | OK |
| Tue 18 Aug | notify-service | 2026.08.2 | Kafka client upgrade | Manish Gupta | Rolled back, SEV2 |
| Mon 24 Aug | notify-service | 2026.08.4 | Duplicate protection, Kafka client upgrade again | Manish Gupta | OK |

## September 2026

| Date | Service | Version | Change | Deployed by | Result |
|---|---|---|---|---|---|
| Tue 1 Sep | invoice-service | 2026.09.1 | Tally export for a full year, ledger mapping | Shreya Ghosh | OK |
| Mon 14 Sep | invoice-service | 2026.09.3 | Outstanding ageing report | Shreya Ghosh | OK |
| Tue 22 Sep | api-gateway | 2026.09.2 | Stricter OTP limits: 3 requests per 15 minutes | Manish Gupta | OK |

## Summary for the quarter

| Metric | July | August | September |
|---|---|---|---|
| Production deployments | 61 | 57 | 64 |
| Rollbacks | 1 | 2 | 0 |
| Change failure rate | 1.6% | 3.5% | 0% |
| Median time from merge to production | 5.2 h | 5.6 h | 4.8 h |

@@@ ENG | Backend Deployment History | Production Deployment Log: October to December 2026
**Owner:** Platform team · **Last reviewed:** 16 December 2026

## October 2026

| Date | Service | Version | Change | Deployed by | Result |
|---|---|---|---|---|---|
| Tue 6 Oct | payments-service | 2026.10.1 | QR code expiry raised from 5 to 15 minutes | Kiran Das | OK |
| Mon 19 Oct | api-gateway | 2026.10.3 | Per-business rate limits | Manish Gupta | Rolled back, see the rollback log |
| Wed 21 Oct | api-gateway | 2026.10.4 | Per-business rate limits, sync excluded | Manish Gupta | OK |
| Mon 26 Oct | notify-service | 2026.10.2 | Reminders off for one customer | Manish Gupta | OK |

## November 2026

| Date | Service | Version | Change | Deployed by | Result |
|---|---|---|---|---|---|
| Tue 17 Nov | notify-service | 2026.11.1 | Daily summary at 8 pm IST | Manish Gupta | OK |
| Mon 23 Nov | all services | 2026.11.x | Base image updates for a security fix | Platform team | OK |

## December 2026

| Date | Service | Version | Change | Deployed by | Result |
|---|---|---|---|---|---|
| Thu 3 Dec | invoice-service | 2026.12.1 | Partial credit notes | Shreya Ghosh | OK |
| Tue 8 Dec | payments-service | 2026.12.1 | Refund events sent to Kafka | Kiran Das | OK |
| Mon 14 Dec | invoice-service | 2026.12.2 | Alert when totals from one app version are rejected, test mode | Shreya Ghosh | OK |

The last deployment window before the code freeze is Thursday 17 December 2026, 10:00 to 17:00 IST. Normal deployments start again on Monday 4 January 2027.

@@@ ENG | Backend Deployment History | Rollback Log 2026
**Owner:** Platform team · **Last reviewed:** December 2026

## Rollbacks in 2026

| Date | Service | From → to | Reason | Time to roll back |
|---|---|---|---|---|
| Thu 12 Mar | payments-service | 2026.03.2 → 2026.03.1 | Wrong Razorpay webhook secret, SEV1 | 12 min after the cause was found |
| Tue 16 Jun | web-app | 2026.06.2 → 2026.06.1 | Charts blank in Safari 16 | 9 min |
| Thu 16 Jul | invoice-service | 2026.07.3 → 2026.07.2 | PDF workers ran out of memory on 100-line invoices | 14 min |
| Tue 18 Aug | notify-service | 2026.08.2 → 2026.08.1 | Duplicate reminders, SEV2 | 11 min |
| Wed 26 Aug | web-app | 2026.08.5 → 2026.08.4 | Excel import rejected files with Hindi column names | 8 min |
| Mon 19 Oct | api-gateway | 2026.10.3 → 2026.10.2 | Rate limit blocked the first sync of large businesses | 7 min |

## What the rollbacks have in common

- Four of six problems appeared only with production-sized or non-English data. The staging seed now includes a business with 20,000 invoices and Hindi names.
- Every rollback used the "Rollback" workflow. Nobody needed to change a database by hand, because migrations are backwards compatible.

@@@ ENG | Backend Deployment History | Backend Database Migration Log 2026
**Owner:** Rohan Iyer (Principal Engineer) · **Last reviewed:** December 2026

Larger PostgreSQL migrations. All follow "expand, then contract".

## Migrations

| Date | Table | Change | How | Duration |
|---|---|---|---|---|
| February 2026 | `reminders` | New table for schedules | Normal migration | Seconds |
| April 2026 | `invoice_series` | One counter row per series instead of one per business | Expand, copy, contract over two weeks | 25 min copy |
| July 2026 | `invoices` | Split into partitions by financial year | Copied in batches at night, switched over on Sun 12 July | 6 nights |
| August 2026 | `reminder_sends` | Unique key on invoice and date | Index built with `CONCURRENTLY` | 18 min |
| December 2026 | `credit_note_items` | New table for partial credit notes | Normal migration | Seconds |

## The invoices table split

- Size before: 96 million rows, 210 GB with indexes
- Sales summary query for a large business: 2.8 s before, 0.4 s after
- The Sunday switch-over was an approved exception to the deployment window. Writes were paused for 40 seconds.
- The old table was dropped on Thu 13 August, after a month without problems

@@@ ENG | Engineering Home | Services
One page per backend service: what it does, how it runs, its main endpoints and its known problems.

- [[Service: api-gateway]]
- [[Service: invoice-service]]
- [[Service: payments-service]]
- [[Service: notify-service]]
- [[Service: web-app]]
- [[Kafka Topic Catalogue]]

**Owner:** Rohan Iyer (Principal Engineer)

@@@ ENG | Services | Service: api-gateway
**Owner:** Platform team (Manish Gupta) · **Language:** Go · **Last reviewed:** December 2026

## What it does

Every request from the apps and the web dashboard enters here. It checks access tokens, applies rate limits and passes the request to the right service.

## How it runs

| Setting | Value |
|---|---|
| Pods | 6 to 24, scaled on CPU |
| Normal traffic | 900 requests per second; peak 2,600 on the 1st of the month |
| Latency p95 added by the gateway | 18 ms |
| Availability target | 99.95% per month |

## Rate limits

| Limit | Value |
|---|---|
| Per user | 120 requests per minute |
| Per business | 600 requests per minute, `/sync` not counted |
| OTP requests | 3 per number per 15 minutes |
| Public API (Business plan) | 60 requests per minute per key |

## Known problems

- If Redis is down, rate limits are skipped and login still works, but logout on other devices is delayed by up to 15 minutes.
- A first sync for a large business can take over 100 requests. That is why `/sync` is excluded from the business limit.

@@@ ENG | Services | Service: invoice-service
**Owner:** Billing backend team (Shreya Ghosh) · **Language:** Python (FastAPI) · **Last reviewed:** December 2026

## What it does

Stores invoices and credit notes, gives invoice numbers, checks GST totals, and makes PDFs, reports and Tally files.

## How it runs

| Setting | Value |
|---|---|
| API pods | 4 to 16 |
| PDF worker pods | 3 to 20, scaled on queue length |
| Invoices per month | 4.1 million from mobile |
| PDF time p95 | 2.1 s |
| Availability target | 99.9% per month |

## Invoice numbering

Numbers come from the `invoice_series` table. The service locks the row for that series, adds one and saves the invoice in the same transaction, so numbers have no gaps and no duplicates. There is one row per branch and financial year.

## GST check

The service recalculates every invoice. If its total differs from the app's by even one paisa, it answers `422 TOTAL_MISMATCH` and saves nothing.

## Known problems

- PDFs with 100 line items need about 600 MB of memory per worker.
- On 1 April, every business gets a new series at once. Follow [[Runbook: Financial Year Rollover]].

@@@ ENG | Services | Service: payments-service
**Owner:** Payments backend team (Kiran Das) · **Language:** Go · **Last reviewed:** December 2026

## What it does

Creates payment links and QR codes through Razorpay, receives Razorpay's webhooks, and records payments.

## How it runs

| Setting | Value |
|---|---|
| Pods | 4 to 12 |
| Payments per day | About 46,000 |
| UPI success rate, normal | 91% to 94% |
| Time from payment to confirmation, p95 | 6 s |
| Availability target | 99.95% per month |

## Life of a payment

`created` → `pending` → `succeeded` or `failed` → sometimes `refunded`

Only a webhook with a valid signature, or the nightly reconciliation, can move a payment to `succeeded`.

## Safety rules

- Secrets are checked at startup. If one is missing or wrong, the pod does not start and the old version keeps running.
- Webhooks are saved before they are processed, so they can be replayed.
- The same webhook can arrive more than once; the Razorpay event ID prevents double payments.
- Reconciliation runs at 02:30 IST and compares the last three days with Razorpay.

@@@ ENG | Services | Service: notify-service
**Owner:** Platform team (Manish Gupta) · **Language:** Python · **Last reviewed:** December 2026

## What it does

Sends push notifications, WhatsApp, SMS and email, and runs the payment reminder schedule.

## Providers

| Channel | Main | Backup |
|---|---|---|
| WhatsApp | Meta WhatsApp Business API | SMS for overdue reminders only |
| SMS and OTP | MSG91 | Second SMS route since May 2026 |
| Email | Amazon SES | None |
| Push | FCM and APNs | None |

## Volumes in November 2026

| Channel | Messages |
|---|---|
| WhatsApp | 2.9 million |
| SMS | 1.1 million |
| Push | 6.4 million |
| Email | 0.5 million |

## How reminders are sent

1. A job runs every 10 minutes between 9 am and 9 pm IST and picks reminders that are due.
2. It writes a row to `reminder_sends`. A unique key on invoice and date stops a second reminder on the same day.
3. Only if the row was written, the message is sent.

Step 2 was added after the duplicate reminders in August 2026.

@@@ ENG | Services | Service: web-app
**Owner:** Frontend team · **Language:** TypeScript (Next.js) · **Last reviewed:** November 2026

## What it does

The customer dashboard at app.ledgerly.example, and the public payment pages that open from a payment link.

## Only on the web, not in the mobile apps

- User roles and invoice approvals (Business plan)
- API keys (Business plan)
- SSO settings (Enterprise)
- Excel import on any device
- Full customer data export and customer data removal requests

## How it runs

| Setting | Value |
|---|---|
| Pods | 3 to 10 |
| Page load p75 | 1.9 s |
| Browsers | Last two versions of Chrome, Edge and Firefox; Safari 16 and newer |

## Payment pages

Payment pages are built separately from the dashboard, so a dashboard problem cannot stop payments. They must load in under 2 seconds on a 3G connection.

@@@ ENG | Services | Kafka Topic Catalogue
**Owner:** Platform team · **Last reviewed:** December 2026

Topics are named domain, entity, event. Messages are JSON with a schema in the monorepo under `schemas/events/`.

## Topics

| Topic | Sent by | Read by | Kept for |
|---|---|---|---|
| `invoices.invoice.sent` | invoice-service | notify-service | 7 days |
| `invoices.invoice.cancelled` | invoice-service | notify-service, payments-service | 7 days |
| `invoices.credit_note.issued` | invoice-service | payments-service | 7 days |
| `payments.payment.succeeded` | payments-service | invoice-service, notify-service | 30 days |
| `payments.payment.failed` | payments-service | notify-service | 7 days |
| `payments.payment.refunded` | payments-service | invoice-service | 30 days |
| `customers.customer.merged` | invoice-service | payments-service, notify-service | 7 days |
| `notifications.message.failed` | notify-service | notify-service (SMS fallback) | 3 days |

## Rules

- Readers must handle the same message twice. Kafka can deliver a message more than once.
- New fields are always optional. Removing a field needs a new topic version.
- Messages hold IDs and amounts, never names or phone numbers.
- A message that fails five times goes to a topic ending in `.dlq`, and the owning team is alerted.

@@@ ENG | Engineering Home | Backend Incidents
Every SEV1 and SEV2 in the backend, with its postmortem. Mobile app incidents are in the PRODUCT space.

- [[Backend Incident Log 2026]]
- [[Postmortem: Payments Outage, 12 March 2026]]
- [[Postmortem: Slow Invoice Numbering, 1 April 2026]]
- [[Postmortem: Duplicate WhatsApp Reminders, 18 August 2026]]

**Owner:** Platform team

@@@ ENG | Backend Incidents | Backend Incident Log 2026
**Owner:** Platform team · **Last reviewed:** December 2026

## SEV1 and SEV2 in 2026

| Date | Severity | What happened | Length | Cause |
|---|---|---|---|---|
| Thu 12 Mar | SEV1 | UPI payments failed for everyone | 47 min | Wrong webhook secret after a configuration change |
| Wed 1 Apr | SEV2 | Sending invoices was slow or timed out | 85 min | Lock on the numbering table at the start of the financial year |
| Tue 18 Aug | SEV2 | Some customers got the same reminder several times | 38 min | Kafka client upgrade replayed messages |

## Yearly numbers

| Metric | 2025 | 2026 |
|---|---|---|
| SEV1 | 3 | 1 |
| SEV2 | 7 | 2 |
| Average time to recover | 71 min | 57 min |
| Postmortems published within 5 working days | 6 of 10 | 3 of 3 |

@@@ ENG | Backend Incidents | Postmortem: Slow Invoice Numbering, 1 April 2026
**Severity:** SEV2 · **Duration:** 85 minutes (10:20 to 11:45 IST) · **Author:** Shreya Ghosh · **Published:** 7 April 2026

## Summary

On the first day of the new financial year, sending an invoice took up to 40 seconds and 9% of attempts timed out. Invoices sent from the mobile apps stayed on "Number pending" and went through later. About 11,000 web users saw an error. No number was skipped or used twice.

## Root cause

When a business sent its first invoice of the year, the service created the new series row while holding a lock on one shared row for the whole business table. On a normal day this happens a few times an hour. On 1 April it happened 30,000 times in an hour, and requests queued behind each other.

## Timeline

- 10:20 Latency alert for invoice-service
- 10:26 On-call acknowledged and opened an incident channel
- 10:55 Lock found in the database dashboard
- 11:30 Hotfix 2026.04.1 deployed: series rows created in bulk for all active businesses
- 11:45 Latency back to normal

## What went well

Mobile users hardly noticed, because the apps send invoices from the outbox and try again.

## Action items

| Action | Owner | Status |
|---|---|---|
| One counter row per series, without a shared lock | Shreya Ghosh | Done, April 2026 |
| Create next year's series a week before 1 April | Shreya Ghosh | Done |
| Write a rollover runbook with a load test | Rohan Iyer | Done |

@@@ ENG | Backend Incidents | Postmortem: Duplicate WhatsApp Reminders, 18 August 2026
**Severity:** SEV2 · **Duration:** 38 minutes (11:10 to 11:48 IST) · **Author:** Manish Gupta · **Published:** 24 August 2026

## Summary

6,240 customers of 1,870 businesses received the same payment reminder between two and five times. The extra messages cost about ₹9,000. Several business owners were embarrassed in front of their customers and called support.

## Root cause

notify-service 2026.08.2 upgraded the Kafka client. The new version changed a default setting, so a reader starting for the first time began at the oldest message instead of the newest. Reminder messages from earlier that morning were read again. The service checked for duplicates only in memory, and that memory was empty after the restart.

## Timeline

- 11:10 Deployment of 2026.08.2 finishes
- 11:22 Support reports four calls about repeated messages
- 11:37 Reminder sending switched off
- 11:48 Rolled back to 2026.08.1, sending back on

## Action items

| Action | Owner | Status |
|---|---|---|
| Unique key on invoice and date in the database | Manish Gupta | Done, 24 August |
| Set the start position explicitly in every Kafka reader | Platform team | Done |
| Alert when reminders per minute are over three times normal | Manish Gupta | Done |
| Apology message to affected businesses | Customer Success | Done, 19 August |

@@@ ENG | Engineering Home | Runbooks
Step-by-step guides for known situations. Start with [[On-call Runbook]] if you are paged and unsure.

- [[Runbook: UPI Success Rate Drop]]
- [[Runbook: Financial Year Rollover]]
- [[Runbook: Reminders Not Sending]]
- [[Runbook: Database Restore]]
- [[Alert Catalogue]]

**Owner:** Platform team

@@@ ENG | Runbooks | Runbook: UPI Success Rate Drop
**Owner:** Payments backend team (Kiran Das) · **Last reviewed:** October 2026

**Alert:** UPI success rate below 80% for 5 minutes (warning) or below 50% (SEV1).

## Step 1: Find out who is failing

1. Open the Grafana dashboard "Payments".
2. Check the panel "Success rate by bank". If one bank is down, it is not our fault: go to step 4.
3. Check the Razorpay status page.

## Step 2: Check webhooks

- Panel "Webhook signature failures" should be zero. If it is not, the webhook secret is wrong. Roll back the last payments-service deployment.
- Panel "Webhooks waiting" should be under 200.

## Step 3: Check our last deployment

If payments-service or api-gateway changed in the last two hours, roll back first and look for the cause later.

## Step 4: Protect users

- Ask the mobile on-call to turn on `mobile_payments_collect_kill_switch` if the problem will last over 15 minutes.
- Post a message on the status page and tell #support.

## Step 5: After recovery

Run the reconciliation job by hand (`make reconcile DAYS=1`) so that paid invoices are marked as paid.

@@@ ENG | Runbooks | Runbook: Financial Year Rollover
**Owner:** Billing backend team (Shreya Ghosh) · **Last reviewed:** December 2026

The financial year starts on 1 April. Invoice numbers restart and traffic is about three times normal. The next rollover is Thursday 1 April 2027.

## Checklist

| When | Task | Owner |
|---|---|---|
| By 15 March | Load test: 200 first invoices per second on staging | Shreya Ghosh |
| 25 March | Create next year's series for all active businesses (`make create-series FY=2027-28`) | Shreya Ghosh |
| 30 March | Last deployment of invoice-service before the rollover | Shreya Ghosh |
| 31 March, 18:00 | Raise minimum pods: invoice-service API 12, api-gateway 16 | Manish Gupta |
| 1 April, 09:00 to 13:00 | Billing and Platform engineers watch the dashboards together | Both teams |
| 3 April | Set pods back to normal | Manish Gupta |

## If sending invoices is slow on 1 April

1. Check locks on `invoice_series` in the database dashboard.
2. Check that series rows exist for 2027-28. If not, run the create-series command again; it is safe to repeat.
3. Tell #support that mobile invoices will show "Number pending" and go through by themselves.

@@@ ENG | Runbooks | Runbook: Reminders Not Sending
**Owner:** Platform team (Manish Gupta) · **Last reviewed:** September 2026

**Alert:** no reminders sent for 30 minutes between 9 am and 9 pm IST.

## Checks in order

1. **Is sending switched off?** Look for `REMINDERS_ENABLED` in the notify-service configuration. It is switched off by hand during incidents and sometimes forgotten.
2. **Is the job running?** The panel "Reminder job" should show one run every 10 minutes.
3. **Is Meta rejecting messages?** Check the panel "WhatsApp errors". Error 131049 means Meta is limiting marketing messages; a template may have the wrong category.
4. **Is a template paused?** Meta pauses templates that many people block. Switch to the older template in the admin tool.

## After fixing

Reminders missed on the same day go out automatically. Reminders from earlier days are not sent late; the next one in the schedule is used.

@@@ ENG | Runbooks | Runbook: Database Restore
**Owner:** Rohan Iyer (Principal Engineer) · **Last reviewed:** November 2026

## Backups

| Type | How often | Kept for |
|---|---|---|
| RDS automatic backup with point-in-time restore | Continuous | 35 days |
| Monthly snapshot | 1st of each month | 8 years |
| Copy in Hyderabad (ap-south-2) | Daily | 35 days |

Targets: lose at most 5 minutes of data, and be running again within 2 hours.

## Restore steps

1. Get approval from Rohan Iyer or the Engineering Manager.
2. Stop writes: switch api-gateway to read-only mode.
3. Restore to a **new** RDS instance. Never overwrite the old one.
4. Check the row counts for invoices and payments against Grafana.
5. Point the services to the new instance and restart them.
6. Run payment reconciliation for the missing period.
7. Mobile apps send their outbox again by themselves.

## Practice restores

| Date | Time to recover | Notes |
|---|---|---|
| Wed 13 May 2026 | 2 h 25 min | Missed the target; DNS change was slow |
| Wed 11 November 2026 | 1 h 32 min | Target met after scripting the DNS change |

@@@ ENG | Runbooks | Alert Catalogue
**Owner:** Platform team · **Last reviewed:** December 2026

## Alerts that page someone

| Alert | Limit | Severity | First step |
|---|---|---|---|
| UPI success rate | Below 50% for 5 min | SEV1 | [[Runbook: UPI Success Rate Drop]] |
| api-gateway errors | Over 5% for 5 min | SEV1 | Check the last deployment |
| Invoice send latency p95 | Over 5 s for 10 min | SEV2 | Check database locks |
| Reminders stopped | None for 30 min in the daytime | SEV2 | [[Runbook: Reminders Not Sending]] |
| Reminders too many | Over 3 times normal | SEV2 | Switch reminders off, then look |
| Database storage | Over 85% | SEV2 | Increase storage in Terraform |

## Alerts that only post to Slack

| Alert | Limit | Channel |
|---|---|---|
| PDF queue | Over 500 waiting | #alerts-billing |
| Messages in a `.dlq` topic | Any | Owning team's channel |
| Payments found only by reconciliation | Over 20 a night | #alerts-payments |
| Certificate expiry | Under 21 days | #alerts-platform |

In November 2026 there were 23 pages, 4 of them outside working hours. 3 were false alarms.

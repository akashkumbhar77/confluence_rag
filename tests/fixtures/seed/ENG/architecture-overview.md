# Architecture Overview

**Owner:** Rohan Iyer (Principal Engineer) · **Last reviewed:** October 2026

Brightleaf's product, **Ledgerly**, is a B2B invoicing and payments platform for small businesses.

## Services
| Service | Language | Purpose | Team |
|---|---|---|---|
| web-app | TypeScript (Next.js) | Customer dashboard | Frontend |
| api-gateway | Go | Auth, rate limiting, routing | Platform |
| invoice-service | Python (FastAPI) | Invoice creation, PDFs, GST calculation | Billing |
| payments-service | Go | UPI and card payments via Razorpay | Payments |
| notify-service | Python | Email (SES), SMS and WhatsApp messages | Platform |

## Data
- **PostgreSQL 16** on AWS RDS (Mumbai, ap-south-1) is the main database.
- **Redis** for sessions and caching.
- Events flow through **Kafka** (Amazon MSK). Topic naming: `<service>.<entity>.<event>`, e.g. `payments.payment.succeeded`.

## Infrastructure
Everything runs on **AWS EKS** (Kubernetes). Infrastructure is managed with Terraform in the `infra` repo. Logs and metrics go to Grafana Cloud; errors go to Sentry.

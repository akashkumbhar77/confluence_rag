# Deployment Process

**Owner:** Platform team · **Last reviewed:** November 2026

## Normal releases
1. Merge to `main` after an approved PR and green CI (GitHub Actions).
2. CI builds a Docker image and deploys it to **staging** automatically.
3. Check your change on staging (https://staging.ledgerly.example).
4. Deploy to production by running the **"Promote to prod"** workflow in GitHub Actions. Argo CD rolls it out.

## Deploy windows
- Production deploys are allowed **Monday to Thursday, 10:00 to 17:00 IST**.
- **No deploys on Fridays, weekends or public holidays** unless it is a hotfix for a SEV1 or SEV2 incident.
- Code freeze: from **20 December to 2 January** every year.

## Rollback
Run the **"Rollback"** workflow with the previous image tag, or in Argo CD choose History → Rollback. Post in #deploys when you roll back.

## Database migrations
Migrations must be backwards compatible (expand, then contract). Migrations that lock large tables need approval from the database owner, Rohan Iyer.

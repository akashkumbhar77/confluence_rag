# Local Development Setup

**Owner:** Platform team · **Last reviewed:** July 2026

## Requirements
- macOS or Ubuntu 22.04+
- Docker Desktop (or Docker Engine) and **mise** for tool versions
- Access to the GitHub org `brightleaf-labs` (request via [[Software Access Requests]])

## Steps
1. Clone the monorepo: `git clone git@github.com:brightleaf-labs/ledgerly.git`
2. Run `mise install` to get the right Go, Node and Python versions.
3. Run `make dev-up` to start Postgres, Redis and Kafka in Docker.
4. Run `make seed` to load sample customers and invoices.
5. Start the web app with `make web`; it runs on http://localhost:3000.

## Common problems
- **Port 5432 already in use:** stop your local Postgres (`brew services stop postgresql`).
- **Kafka container keeps restarting:** give Docker at least 8 GB of memory.
- **Login fails locally:** use the test user `dev@ledgerly.example` with password `devpassword`.

# VPN Setup Guide

**Owner:** Sameer Khan (IT) · **Last reviewed:** August 2026

Brightleaf uses **Tailscale** as its VPN. You need it to reach staging, internal dashboards and the production database read replica.

## Setup
1. Install Tailscale from https://tailscale.com/download.
2. Sign in with your **Google Workspace** account (@brightleaf.example).
3. IT approves new devices within 1 working day. Ping #it-help if it takes longer.

## When to use it
- Always on public or hotel Wi-Fi.
- Required for staging and Grafana.
- Not needed for Slack, Google Workspace, Jira or Confluence.

## Troubleshooting
- **Connected but staging won't load:** run `tailscale status`; if your device shows "expired", sign in again.
- **Slow connection:** turn off "Use exit node" unless IT asked you to use it.

@@@ PRODUCT | Ledgerly Mobile (Product & Developer Handbook) Home | 13. Release History
What we shipped, when, how the rollout went and what went wrong. One page per release train, with its hotfixes on the same page.

- [[Release Calendar 2026]]: every release on one page
- [[Releases Before 5.0 (2022 to 2025)]]
- [[App Version Adoption and Forced Updates]]
- [[Release 5.15 Plan]]

**Owner:** Mobile Core team · The release captains write the page within two days of the rollout reaching 100%.

@@@ PRODUCT | 13. Release History | Release Calendar 2026
**Owner:** Vikram Nair (Android Lead) · **Last reviewed:** 16 December 2026

## All 2026 mobile releases

| Version | Rollout start | Headline change | Android captain | iOS captain | Hotfixes |
|---|---|---|---|---|---|
| 5.0.0 | Wed 21 Jan | Khata 3.0 redesign, move to API v3 | Vikram Nair | Sneha Pillai | 5.0.1 |
| 5.1.0 | Wed 4 Mar | Reminder schedule visible in the app | Karthik Reddy | Pooja Das | None |
| 5.2.0 | Wed 8 Apr | Payment status polling, Collect kill switch | Karthik Reddy | Nikhil Bhat | None |
| 5.3.0 | Wed 13 May | iOS home screen widget, GSTIN lookup | Imran Sheikh | Ayesha Khan | None |
| 5.4.0 | Wed 24 Jun | Devanagari receipt scanning, v2 API removed | Rahul Menon | Divya Shetty | None |
| 5.5.0 | Wed 22 Jul | Faster start and invoice list; first two-week train | Tanvi Kulkarni | Joel D'Souza | None |
| 5.6.0 | Wed 5 Aug | Biometric app lock | Lakshmi Narayan | Nikhil Bhat | None |
| 5.7.0 | Wed 19 Aug | Merge duplicate customers | Imran Sheikh | Pooja Das | None |
| 5.8.0 | Wed 2 Sep | Tally ledger mapping (Android) | Rahul Menon | Ayesha Khan | 5.8.1 (iOS only) |
| 5.9.0 | Wed 16 Sep | Outstanding ageing report | Karthik Reddy | Divya Shetty | None |
| 5.10.0 | Wed 30 Sep | Penetration test fixes | Tanvi Kulkarni | Joel D'Souza | None |
| 5.11.0 | Wed 14 Oct | targetSdk 35 (Android 15) | Vikram Nair | Nikhil Bhat | 5.11.1 (Android only) |
| 5.12.0 | Wed 28 Oct | Turn off reminders for one customer | Lakshmi Narayan | Pooja Das | None |
| 5.13.0 | Wed 25 Nov | Daily summary notification | Imran Sheikh | Ayesha Khan | None |
| 5.14.0 | Wed 9 Dec | Credit notes from the invoice screen | Rahul Menon | Joel D'Souza | 5.14.1, 5.14.2 |

## Why the gaps are uneven

- **January to June:** we had no fixed schedule. A release went out when its main feature was ready, which meant five to six weeks between releases.
- **From 5.5 (22 July):** trains run every two weeks, as described in [[Release Train]]. See decision D-07 in the [[Product Decision Log]].
- **11 November:** no train. Regression would have fallen in Diwali week (Diwali was Sunday 8 November), so the train was skipped and its changes moved to 5.13.
- **23 December:** no train because of the code freeze. 5.15 follows on 6 January 2027.

## 2026 totals

- 15 planned releases and 5 hotfix versions (5.0.1, 5.8.1, 5.11.1, 5.14.1, 5.14.2)
- 4 of the 15 planned releases needed a hotfix; causes are in the [[Mobile Incident Log 2026]]
- 3 rollouts halted (5.0.0, 5.11.0 and 5.14.0) and one iOS phased release paused (5.8.0)

@@@ PRODUCT | 13. Release History | Releases Before 5.0 (2022 to 2025)
**Owner:** Vikram Nair (Android Lead) · **Last reviewed:** January 2026

Detailed release notes for versions before 5.0 were not kept. This page records the milestones we could confirm from git tags and store listings.

| Version | Date | Milestone |
|---|---|---|
| 1.0 | September 2022 | First public Android app: invoices and customers, online only |
| 1.4 | January 2023 | First iOS app |
| 2.0 | August 2023 | UPI payment links; first Compose screens on Android |
| 3.0 | February 2024 | Offline-first: local database and outbox on both platforms |
| 3.5 | August 2024 | Android codebase split into modules; receipt scanning (Latin script) |
| 4.0 | January 2025 | Dark mode on both platforms |
| 4.3 | June 2025 | Tally export on Android |
| 4.6 | October 2025 | Multi-branch invoice series for Business plan |

## What we learned from this period

- The online-only 1.x app was the largest source of churn. In the 2023 exit survey, 31% of businesses that left named "does not work without internet". That led to [[ADR-003: Local Database as the Source of Truth]].
- 3.0 took seven months. It was the last big-bang release before 5.0, and 5.0 repeated some of its problems.

@@@ PRODUCT | 13. Release History | Release 5.0
**Status:** Complete · **Captains:** Vikram Nair (Android), Sneha Pillai (iOS) · **Release ticket:** LMOB-REL-5.0 · **Last reviewed:** February 2026

## What shipped in 5.0.0

- **Khata 3.0 redesign** of every screen on both platforms (LMOB-1180, owner Meera Joshi)
- **API v3:** both apps moved from `/mobile/v2` to `/mobile/v3` (LMOB-1204, owner Vikram Nair)
- **New bottom navigation** with four tabs: Home, Invoices, Customers, More. Reports moved under More (LMOB-1222)
- Database schema version 18

## Rollout of 5.0.0

| Date (2026) | Android | iOS | Notes |
|---|---|---|---|
| Wed 21 Jan | 1% | Phased day 1 | |
| Fri 23 Jan | 5% | Phased day 3 | |
| Mon 26 Jan | 10%, then halted 17:20 | Paused 17:30 | Hindi totals cut off, S1 |
| Tue 27 Jan | 5.0.1 at 20% | 5.0.1 submitted, expedited | |
| Wed 28 Jan | 5.0.1 at 100% | 5.0.1 released to all | |

## Hotfix 5.0.1

Fixed invoice totals losing their last digits in Hindi and Marathi at large font sizes. See [[Postmortem: Hindi Invoice Totals Cut Off (January 2026)]].

## Results after 30 days

| Metric | Before (4.8) | After (5.0.1) |
|---|---|---|
| Crash-free users, Android | 99.58% | 99.71% |
| Crash-free users, iOS | 99.74% | 99.80% |
| Median time to create an invoice | 74 s | 58 s |
| Reports opened per week | 100% (baseline) | 71% |

The drop in report usage came from moving Reports under More. We added a "See all reports" link to the Home dashboard in 5.1, and usage recovered to 94% of the baseline by April.

@@@ PRODUCT | 13. Release History | Release 5.1
**Status:** Complete · **Captains:** Karthik Reddy (Android), Pooja Das (iOS) · **Release ticket:** LMOB-REL-5.1 · **Last reviewed:** March 2026

## What shipped in 5.1.0

- **Upcoming reminder schedule** on the invoice screen, read-only from the new `reminders` table (LMOB-1301, Karthik Reddy)
- **Reminder settings** per business in Settings → Reminders (LMOB-1304, Pooja Das)
- **"See all reports" link** on the Home dashboard (LMOB-1322, Divya Shetty)
- Database schema version 19 adds the `reminders` table

## Rollout of 5.1.0

Started Wed 4 March 2026 and reached 100% on Tue 10 March on both platforms. No halt and no hotfix.

## Results

- Crash-free users after 7 days: 99.74% on Android, 99.83% on iOS.
- 38% of Growth plan businesses opened the reminder settings within a month.
- Support tickets asking "did my reminder go out?" fell from 210 to 90 a month.

## Known issues at release

- The reminder schedule showed times in UTC on devices set to a non-Indian time zone (LMOB-1349, S3). Fixed in 5.2.

@@@ PRODUCT | 13. Release History | Release 5.2
**Status:** Complete · **Captains:** Karthik Reddy (Android), Nikhil Bhat (iOS) · **Release ticket:** LMOB-REL-5.2 · **Last reviewed:** April 2026

## Why this release changed shape

5.2 was planned as a customer management release. After the backend payments outage on 12 March 2026, payment safety work took priority and the customer work moved to 5.7.

## What shipped in 5.2.0

- **Payment status polling:** the "Collect now" screen polls `GET /payments/{id}` every 3 seconds for up to 2 minutes instead of waiting only for the push (LMOB-1366, Karthik Reddy)
- **Kill switch** `mobile_payments_collect_kill_switch` hides "Collect now" during a payments incident (LMOB-1371, Nikhil Bhat)
- **"Payment is being confirmed" state** replaces the old "Payment failed" message when the server has not answered yet (LMOB-1372, Meera Joshi and Pooja Das)
- Reminder times always shown in IST (LMOB-1349)

## Rollout of 5.2.0

Started Wed 8 April 2026, 100% on Tue 14 April. The kill switch was tested in production on Thu 9 April with five internal businesses; "Collect now" disappeared within 15 minutes on all devices.

## Results

- Payments confirmed on screen without the user refreshing went from 81% to 96%.
- Crash-free users: 99.76% on Android, 99.84% on iOS.

@@@ PRODUCT | 13. Release History | Release 5.3
**Status:** Complete · **Captains:** Imran Sheikh (Android), Ayesha Khan (iOS) · **Release ticket:** LMOB-REL-5.3 · **Last reviewed:** May 2026

## What shipped in 5.3.0

- **iOS home screen widget** showing today's collections and the overdue total (LMOB-1402, Ayesha Khan). Android parity ticket: LMOB-1403, planned for Q1 2027.
- **GSTIN lookup:** entering a GSTIN offers to fill in the registered name and address (LMOB-1410, Pooja Das)
- **Bengali and Gujarati** translations (LMOB-1395, Lakshmi Narayan)

## Rollout of 5.3.0

Started Wed 13 May 2026 and reached 100% on Tue 19 May. Apple rejected the first iOS build on Tue 12 May because the review account's OTP had expired. The build was approved on the morning of Wed 13 May after we replied in Resolution Center.

## Results

- 12% of iOS users added the widget in the first month. They open the app 1.6 times as often as other iOS users.
- GSTIN typing errors at invoice send fell from 2.3% to 0.6%.
- Crash-free users: 99.77% on Android, 99.85% on iOS.

## Follow-up

The review account now uses a fixed OTP, so an expired code cannot block a review again.

@@@ PRODUCT | 13. Release History | Release 5.4
**Status:** Complete · **Captains:** Rahul Menon (Android), Divya Shetty (iOS) · **Release ticket:** LMOB-REL-5.4 · **Last reviewed:** July 2026

## What shipped in 5.4.0

- **Devanagari receipt scanning:** bills printed in Hindi or Marathi are recognised (LMOB-1455, Divya Shetty)
- **Low-confidence fields** are highlighted and must be confirmed (LMOB-1458, Rahul Menon)
- **Kill switch** `mobile_ocr_kill_switch` (LMOB-1461)
- **Removed the last v2 API code paths** (LMOB-1470, Vikram Nair), ready for the v2 switch-off on 1 July

## Rollout of 5.4.0

Started Wed 24 June 2026, 100% on Tue 30 June. The minimum supported version was raised to 5.0.0 on 1 July, the day `/mobile/v2` was switched off. See [[App Version Adoption and Forced Updates]].

## Results

- Receipt scans per week rose from 41,000 to 68,000.
- Fields filled correctly without edits: 72% for Devanagari bills, 86% for Latin-script bills.
- Android download size grew by 2.1 MB because of the Devanagari model.
- Crash-free users: 99.75% on Android, 99.84% on iOS.

@@@ PRODUCT | 13. Release History | Release 5.5
**Status:** Complete · **Captains:** Tanvi Kulkarni (Android), Joel D'Souza (iOS) · **Release ticket:** LMOB-REL-5.5 · **Last reviewed:** August 2026

5.5 was the first release on the two-week train schedule.

## What shipped in 5.5.0

- **Baseline profiles** for app start and the invoice list on Android (LMOB-1502, Tanvi Kulkarni)
- **Invoice list paging:** the list loads 50 invoices at a time from the database (LMOB-1507, Imran Sheikh and Joel D'Souza)
- **R8 full mode** for Android release builds (LMOB-1511, Vikram Nair)
- Database schema version 20 adds an index on `invoices(status, due_date)`

## Rollout of 5.5.0

Started Wed 22 July 2026, 100% on Tue 28 July. No halt and no hotfix.

## Performance before and after

| Metric | 5.4 | 5.5 |
|---|---|---|
| Android cold start p90 | 1.84 s | 1.38 s |
| iOS cold start p90 | 1.02 s | 0.96 s |
| Janky frames, invoice list on Redmi A3 | 3.1% | 0.8% |
| Memory on Redmi A3 with 500 invoices | 241 MB | 168 MB |
| Android ANR rate | 0.34% | 0.22% |

@@@ PRODUCT | 13. Release History | Release 5.6
**Status:** Complete · **Captains:** Lakshmi Narayan (Android), Nikhil Bhat (iOS) · **Release ticket:** LMOB-REL-5.6 · **Last reviewed:** August 2026

## What shipped in 5.6.0

- **Biometric app lock** behind flag `mobile_settings_app_lock` (LMOB-1533, Lakshmi Narayan and Nikhil Bhat). Described in [[Biometric App Lock]].
- **Blurred app switcher preview** while locked (LMOB-1536)

## Flag rollout for app lock

| Date (2026) | Share of businesses |
|---|---|
| Wed 5 Aug | Internal only |
| Mon 10 Aug | 10% |
| Thu 13 Aug | 50% |
| Mon 17 Aug | 100% |

The flag was removed in 5.8.

## Results

- 19% of active users turned app lock on within a month.
- Crash-free users: 99.79% on Android, 99.86% on iOS.
- The first design locked the app immediately in the background. Beta users who switched to WhatsApp to share an invoice found this annoying, so the delay was set to 5 minutes before launch.

@@@ PRODUCT | 13. Release History | Release 5.7
**Status:** Complete · **Captains:** Imran Sheikh (Android), Pooja Das (iOS) · **Release ticket:** LMOB-REL-5.7 · **Last reviewed:** September 2026

## What shipped in 5.7.0

- **Merge duplicate customers** with the same phone number or GSTIN (LMOB-1571, Pooja Das)
- **Archive a customer** who has invoices, because they cannot be deleted (LMOB-1574, Imran Sheikh)
- Database schema version 21 adds `customers.archived_at`

## Rollout of 5.7.0

Started Wed 19 August 2026, 100% on Tue 25 August. Merging was behind flag `mobile_customers_merge`, at 100% from Thu 27 August.

## Results

- 8,400 merges in the first month, on 5,100 businesses.
- Two support tickets asked to undo a merge. We do not support undo; the confirmation text was made clearer in 5.8 (LMOB-1602).
- Crash-free users: 99.78% on Android, 99.85% on iOS.

@@@ PRODUCT | 13. Release History | Release 5.8
**Status:** Complete · **Captains:** Rahul Menon (Android), Ayesha Khan (iOS) · **Release ticket:** LMOB-REL-5.8 · **Last reviewed:** September 2026

## What shipped in 5.8.0

- **Tally ledger mapping:** users can rename tax and customer ledgers in Settings → Tally mapping (Android, LMOB-1610, Rahul Menon)
- **Tally export for a full financial year** in one file; the limit was three months before (Android, LMOB-1612)
- **iOS sync engine rewritten as an actor** to prepare for Swift 6 (LMOB-1620, Sneha Pillai)
- Removed the `mobile_settings_app_lock` flag
- Database schema version 22 adds an index on `outbox(state)`

## Rollout of 5.8.0

Started Wed 2 September 2026. Android reached 100% on Tue 8 September. The iOS phased release was replaced by 5.8.1 on the same day.

## Hotfix 5.8.1 (iOS only)

Released Tue 8 September 2026. Fixed invoices that stayed unsent on iOS after a background sync was cut off. See [[Postmortem: iOS Invoices Stuck in the Outbox (September 2026)]].

## Results

- Tally exports rose from 3,900 to 6,200 a week.
- Crash-free users: 99.80% on Android, 99.83% on iOS.

@@@ PRODUCT | 13. Release History | Release 5.9
**Status:** Complete · **Captains:** Karthik Reddy (Android), Divya Shetty (iOS) · **Release ticket:** LMOB-REL-5.9 · **Last reviewed:** September 2026

## What shipped in 5.9.0

- **Outstanding by customer report** with ageing buckets 0-30, 31-60, 61-90 and 90+ days, as PDF and Excel (LMOB-1655, Divya Shetty)
- **GSTR-1 summary in Excel** as well as PDF (LMOB-1658, Rahul Menon)
- **Outbox recovery check** at every launch, a follow-up from 5.8.1 (LMOB-1667, Sneha Pillai)

## Rollout of 5.9.0

Started Wed 16 September 2026, 100% on Tue 22 September. No halt and no hotfix.

## Results

- 22,000 businesses exported the ageing report in its first month.
- The recovery check repaired 412 stuck outbox rows in the first week, all left over from iOS 5.8.0.
- Crash-free users: 99.81% on Android, 99.86% on iOS.

@@@ PRODUCT | 13. Release History | Release 5.10
**Status:** Complete · **Captains:** Tanvi Kulkarni (Android), Joel D'Souza (iOS) · **Release ticket:** LMOB-REL-5.10 · **Last reviewed:** October 2026

## What shipped in 5.10.0

5.10 fixed both medium findings from the August 2026 penetration test.

- **Deep links respected the app lock:** opening an invoice link could show the invoice for a moment before the unlock screen appeared (LMOB-1701, Nikhil Bhat and Lakshmi Narayan)
- **Invoice PDFs deleted on logout:** generated PDFs stayed on the device after logging out (LMOB-1702, Tanvi Kulkarni)
- **Backup certificate pin** replaced with one from a different CA (LMOB-1710, Vikram Nair)

The four low findings are tracked under LMOB-1705. Three were closed by 5.13. The last one, moving away from EncryptedSharedPreferences, is planned for Q1 2027: see [[RFC: Move Token Storage to DataStore and Tink]].

## Rollout of 5.10.0

Started Wed 30 September 2026, 100% on Tue 6 October. No halt and no hotfix.

## Results

- The testing company confirmed both fixes on Thu 8 October.
- Crash-free users: 99.80% on Android, 99.87% on iOS.

@@@ PRODUCT | 13. Release History | Release 5.11
**Status:** Complete · **Captains:** Vikram Nair (Android), Nikhil Bhat (iOS) · **Release ticket:** LMOB-REL-5.11 · **Last reviewed:** October 2026

## What shipped in 5.11.0

- **targetSdk 35** on Android: edge-to-edge screens and predictive back (LMOB-1733, Vikram Nair)
- **Generated PDFs moved to the cache folder** on Android (LMOB-1739). This caused the crash below.
- **Swift 6 strict concurrency** in the Payments and Customers packages (LMOB-1744, Joel D'Souza)

## Rollout of 5.11.0

| Date (2026) | Android | iOS |
|---|---|---|
| Wed 14 Oct | 1% | Phased day 1 |
| Thu 15 Oct | 5% | Phased day 2 |
| Fri 16 Oct | 20% at 10:30, halted at 14:05 | Phased day 3 |
| Sat 17 Oct | 5.11.1 at 100% by 15:40 | Phased day 4 |
| Tue 20 Oct | 5.11.1 at 100% | 100% |

## Hotfix 5.11.1 (Android only)

Fixed the crash when sharing an invoice PDF on Android 15. iOS was not affected and stayed on 5.11.0. See [[Postmortem: Android 15 PDF Share Crash (October 2026)]] and [[Retro: Release 5.11]].

## Results after 5.11.1

- Crash-free users on Android recovered from 99.1% to 99.79%. iOS stayed at 99.87%.
- 37 one-star Play Store reviews mentioned the crash. Support replied to all of them.

@@@ PRODUCT | 13. Release History | Release 5.12
**Status:** Complete · **Captains:** Lakshmi Narayan (Android), Pooja Das (iOS) · **Release ticket:** LMOB-REL-5.12 · **Last reviewed:** November 2026

## What shipped in 5.12.0

- **Turn off reminders for one customer** (LMOB-1770, Karthik Reddy). This was the most requested reminder change in 2026.
- **"Share invoice PDF" end-to-end test** and the `file_paths.xml` lint check, both actions from the 5.11 postmortem (LMOB-1762, LMOB-1763)
- Database schema version 23 adds `customers.reminders_enabled`

## Rollout of 5.12.0

Started Wed 28 October 2026, 100% on Tue 3 November. No halt and no hotfix.

## Results

- 14% of Growth plan businesses turned reminders off for at least one customer, usually a relative or a long-standing client.
- Businesses turning reminders off completely fell from 6.1% to 3.4%.
- Crash-free users: 99.81% on Android, 99.87% on iOS.

@@@ PRODUCT | 13. Release History | Release 5.13
**Status:** Complete · **Captains:** Imran Sheikh (Android), Ayesha Khan (iOS) · **Release ticket:** LMOB-REL-5.13 · **Last reviewed:** December 2026

5.13 carried four weeks of work because the 11 November train was skipped for Diwali.

## What shipped in 5.13.0

- **Daily summary notification** at 8 pm IST, opt-in (LMOB-1791, Pooja Das)
- **Top 5 customers who owe you** card on the Home dashboard (LMOB-1796, Divya Shetty)
- **QR code shown first** on the "Collect now" screen on both platforms, after the experiment succeeded (LMOB-1803). See [[Experiment: QR Code First on Collect Now]].
- Closed three low findings from the penetration test (LMOB-1705)

## Rollout of 5.13.0

Started Wed 25 November 2026, 100% on Tue 1 December. No halt and no hotfix.

## Results

- 21% of active users opted in to the daily summary in two weeks.
- Crash-free users: 99.82% on Android, 99.88% on iOS.

## Known issues at release

- The daily summary arrives even when nothing was collected (LMOB-1822, S4). Planned for 5.15.

@@@ PRODUCT | 13. Release History | Release 5.14
**Status:** 5.14.2 is the current production version · **Captains:** Rahul Menon (Android), Joel D'Souza (iOS) · **Release ticket:** LMOB-REL-5.14 · **Last reviewed:** 16 December 2026

## What shipped in 5.14.0

- **Create a credit note from the invoice screen** (Invoices → ⋮ → Create credit note). Before this, users had to use the web dashboard (LMOB-1835, Rahul Menon and Divya Shetty)
- **Partial credit notes** for selected line items (LMOB-1838)
- **Default flag values moved to a shared file** in ledgerly-mobile-contracts (LMOB-1841, Joel D'Souza)

## Rollout of 5.14.0 and its hotfixes

| Date (2026) | What happened |
|---|---|
| Wed 9 Dec, 11:00 | 5.14.0 starts: Android 1%, iOS phased day 1 |
| Thu 10 Dec, 10:15 | Android at 5% |
| Thu 10 Dec, 12:40 | Wrong credit note totals found in triage; both rollouts stopped |
| Thu 10 Dec, 20:30 | 5.14.1 on Android at 20%; iOS submitted for expedited review |
| Fri 11 Dec, 11:00 | 5.14.1 at 100% on both platforms |
| Fri 11 Dec, 18:10 | Support reports "Collect now" missing for newly logged-in users |
| Sat 12 Dec, 13:00 | 5.14.2 on Android at 20%; iOS submitted for expedited review |
| Sun 13 Dec, 10:30 | 5.14.2 at 100% on both platforms |

## Hotfix 5.14.1

Fixed the round-off amount being added instead of subtracted on credit notes. See [[Postmortem: Wrong Round-off on Credit Notes (December 2026)]].

## Hotfix 5.14.2

Fixed "Collect now" being hidden on devices with no saved feature flags. See [[Postmortem: Collect Now Missing After Login (December 2026)]].

## Early results for 5.14.2

- Crash-free users on 15 December: 99.82% on Android, 99.88% on iOS.
- Android cold start p90 is 1.31 s; iOS is 0.94 s.
- 3,100 credit notes were created in the app in the first week.

@@@ PRODUCT | 13. Release History | Release 5.15 Plan
**Status:** Planned · **Captains:** Tanvi Kulkarni (Android), Nikhil Bhat (iOS) · **Release ticket:** LMOB-REL-5.15 · **Last reviewed:** 16 December 2026

## Key dates for 5.15

The holiday code freeze (20 December to 2 January) falls inside the normal regression period, so the branch cut is two weeks earlier than usual.

| Date | What happens |
|---|---|
| Wed 16 Dec 2026, 18:00 IST | Branch cut for `release/5.15` |
| Thu 17 Dec to Fri 18 Dec 2026 | First half of QA regression |
| 20 Dec 2026 to 2 Jan 2027 | Code freeze: no merges to the release branch |
| Mon 4 Jan 2027 | Second half of regression and fix verification |
| Tue 5 Jan 2027 | QA sign-off and store submission |
| Wed 6 Jan 2027 | Production rollout starts |

## Planned for 5.15

- **Token storage on DataStore and Tink** (Android), behind a flag: [[RFC: Move Token Storage to DataStore and Tink]] (LMOB-1850, Lakshmi Narayan)
- **Android home screen widget**, internal beta only: [[PRD: Android Home Screen Widget]] (LMOB-1403, Karthik Reddy)
- **Skip the daily summary when nothing was collected** (LMOB-1822, Pooja Das)
- **Credit note totals checked against shared test vectors** (LMOB-1861, Rahul Menon)

## Not in 5.15

Voice invoice. The first beta is planned for 5.17, with rollout from Wed 3 February 2027.

## Risks for 5.15

- Regression is split across the freeze. Both captains re-run the critical flows on Mon 4 Jan 2027 before anything else.
- Two hotfixes followed 5.14. The EM has asked for a smaller release, so nothing is added after the branch cut.

@@@ PRODUCT | 13. Release History | App Version Adoption and Forced Updates
**Owner:** Aditya Rao (Product Manager, Mobile) · **Last reviewed:** December 2026

## How fast users update

| Time after 100% rollout | Android | iOS |
|---|---|---|
| 7 days | 58% | 71% |
| 14 days | 74% | 84% |
| 30 days | 88% | 93% |
| 60 days | 95% | 97% |

Android is slower mainly because low-storage phones pause automatic updates.

## Versions in use on 15 December 2026

| Version | Share of active users |
|---|---|
| 5.14.x | 39% |
| 5.13 | 34% |
| 5.12 | 12% |
| 5.11.x | 6% |
| 5.5 to 5.10 | 7% |
| 5.0 to 5.4 | 2% |

## Forced update history

| Date | Minimum version | Reason |
|---|---|---|
| 1 July 2026 | 5.0.0 | `/mobile/v2` switched off. Announced on 1 January 2026, six months ahead |

## The July 2026 v2 switch-off

- On 1 June, 4.1% of active users were still on 4.x. We showed an in-app notice in six languages and sent two WhatsApp messages.
- On 1 July, 0.9% were left. They saw the blocking "Update required" screen.
- 310 support tickets came in during the first week. Most were from phones with no free storage, so support got a script for freeing up space.
- Unsynced invoices on 4.x were safe: the update keeps the local database and sends them after login.

@@@ PRODUCT | Ledgerly Mobile (Product & Developer Handbook) Home | 14. Mobile Incidents
Every production incident that stopped a rollout or needed a hotfix.

- [[Mobile Incident Log 2026]]
- [[Postmortem: Hindi Invoice Totals Cut Off (January 2026)]]
- [[Postmortem: iOS Invoices Stuck in the Outbox (September 2026)]]
- [[Postmortem: Android 15 PDF Share Crash (October 2026)]] (in section 11)
- [[Postmortem: Wrong Round-off on Credit Notes (December 2026)]]
- [[Postmortem: Collect Now Missing After Login (December 2026)]]

**Owner:** Neha Kapoor (Engineering Manager, Mobile)

@@@ PRODUCT | 14. Mobile Incidents | Mobile Incident Log 2026
**Owner:** Neha Kapoor (Engineering Manager, Mobile) · **Last reviewed:** 16 December 2026

## Incidents in 2026

| Found | Version | Problem | Severity | Rollout halted | Fixed in | Time to fix |
|---|---|---|---|---|---|---|
| 26 Jan | 5.0.0, both | Totals cut off in Hindi and Marathi | S1 | Yes, at 10% | 5.0.1 | 25 hours |
| 7 Sep | 5.8.0, iOS | Invoices stuck in the outbox | S1 | Paused at phased day 6 | 5.8.1 | 27 hours |
| 16 Oct | 5.11.0, Android | Crash when sharing a PDF on Android 15 | S1 | Yes, at 20% | 5.11.1 | 26 hours |
| 10 Dec | 5.14.0, both | Credit note round-off had the wrong sign | S1 | Yes, at 5% | 5.14.1 | 8 hours |
| 11 Dec | 5.14.1, both | "Collect now" missing after login | S1 | Already at 100% | 5.14.2 | 19 hours |

Time to fix runs from the report or alert to the first users getting the fix, except 5.11.1, which runs to full release.

## Patterns we see

- **Four of five were not crashes**, so Crashlytics could not alert us. All four were found by support or triage.
- **Two involved money on screen.** Both would have been caught by tests with realistic amounts in Hindi and with credit notes.
- **Three of five came from a side change** (the iOS sync rewrite, the PDF folder move and the shared flag file), not the headline feature of the release.

## Actions agreed from the yearly review

| Action | Owner | Due |
|---|---|---|
| Weekend release captain cover | Neha Kapoor | January 2027 |
| Alert when "Collect now" taps per active user drop by 30% | Karthik Reddy | January 2027 |
| Add credit notes to the shared GST test vectors | Rahul Menon | 5.15 |
| Test every release on a fresh install with no cached data | Farhan Qureshi | 5.15 |

@@@ PRODUCT | 14. Mobile Incidents | Postmortem: Hindi Invoice Totals Cut Off (January 2026)
**Severity:** S1 · **Version:** 5.0.0, Android and iOS · **Author:** Meera Joshi and Sneha Pillai · **Published:** 2 February 2026

## Summary of the Hindi totals bug

After the Khata 3.0 redesign, the total on the invoice screen lost its last digits for users on Hindi or Marathi with a large font size. ₹1,25,000 could appear as "₹1,25,0". Saved amounts and PDFs were always correct. About 2,300 users saw a wrong total.

## Root cause

`KhataAmountText` had a fixed width of 160 dp in the first Khata 3.0 version. Noto Sans Devanagari labels beside it are wider than the English ones, which squeezed the amount. The component clipped the text instead of shrinking or wrapping it.

## Timeline (IST)

- Wed 21 Jan, 11:00: 5.0.0 rollout starts
- Mon 26 Jan, 16:45: support escalates three Zendesk tickets with screenshots
- Mon 26 Jan, 17:20: Android rollout halted at 10%; iOS paused at 17:30
- Mon 26 Jan, 21:00: fix merged
- Tue 27 Jan, 17:45: 5.0.1 reaches the first Android users
- Wed 28 Jan, 14:00: 5.0.1 at 100% on both platforms

## Why we didn't catch it

Screenshot tests covered Hindi and the largest font size separately, never together.

## Action items

| Action | Owner | Status |
|---|---|---|
| `KhataAmountText` shrinks to fit and never clips | Meera Joshi | Done in 5.0.1 |
| Screenshot set includes Hindi at the largest font size | Sneha Pillai | Done in 5.1 |
| "Any wrong amount of money is S1" added to the severity rules | Farhan Qureshi | Done |

@@@ PRODUCT | 14. Mobile Incidents | Postmortem: iOS Invoices Stuck in the Outbox (September 2026)
**Severity:** S1 · **Version:** iOS 5.8.0 · **Author:** Sneha Pillai · **Published:** 11 September 2026

## Summary of the stuck invoices

On iOS 5.8.0, some invoices stayed on "Number pending" and never reached the server. About 640 businesses were affected, with 2,150 invoices delayed by up to four days. No data was lost; every invoice was sent after the update.

## Root cause

The sync engine was rewritten as a Swift actor in 5.8.0. When iOS stopped a background sync early, the `expirationHandler` cancelled the task, but the outbox row stayed in state `sending`. The next sync only picked up rows in state `pending`, so the row was skipped forever. Because rows are sent in order, later rows for the same invoice waited too.

## Timeline (IST)

- Wed 2 Sep, 11:00: 5.8.0 phased release starts
- Mon 7 Sep, 11:30: a user sends diagnostics after a customer complains about a missing invoice
- Mon 7 Sep, 12:15: cause suspected during triage; phased release paused
- Mon 7 Sep, 18:00: fix merged with a test that cancels a sync halfway
- Tue 8 Sep, 14:30: 5.8.1 approved by Apple and released to all users

## Why we didn't catch it

- Unit tests covered success and failure but not cancellation.
- Crashlytics records rows that reach `needs_attention`. These rows never failed 10 times, so nothing was reported.

## Action items

| Action | Owner | Status |
|---|---|---|
| Reset `sending` rows to `pending` at launch | Sneha Pillai | Done in 5.8.1 |
| Outbox recovery check on both platforms | Sneha Pillai | Done in 5.9 |
| Non-fatal report when a row is older than 24 hours | Tanvi Kulkarni | Done in 5.9 |
| Cancellation tests for every background task | Joel D'Souza | Done in 5.10 |

@@@ PRODUCT | 14. Mobile Incidents | Postmortem: Wrong Round-off on Credit Notes (December 2026)
**Severity:** S1 · **Version:** 5.14.0, Android and iOS · **Author:** Rahul Menon · **Published:** 15 December 2026

## Summary of the credit note bug

5.14.0 added credit notes to the app. When the original invoice had a round-off line, the credit note total shown on the device was wrong by up to ₹1. The server recalculates totals and rejected these credit notes, so no wrong credit note was issued. 212 users saw an error when they tried to save one.

## Root cause

A credit note reverses each line of the invoice, including round-off. The app reversed the sign of the item lines but added the round-off with its original sign. For an invoice of ₹1,180.40 rounded to ₹1,180 (round-off −₹0.40), the app showed a credit note of ₹1,180.80 before rounding instead of ₹1,180.

Both platforms had the same mistake because both followed the same wrong example in the specification.

## Timeline (IST)

- Wed 9 Dec, 11:00: 5.14.0 starts at 1%
- Thu 10 Dec, 10:15: Android at 5%
- Thu 10 Dec, 12:40: Farhan Qureshi spots a cluster of server rejections during bug triage; both rollouts are stopped
- Thu 10 Dec, 15:30: fix merged on both platforms
- Thu 10 Dec, 20:30: 5.14.1 reaches Android users
- Fri 11 Dec, 11:00: 5.14.1 at 100% on both platforms

## What went well

The server check stopped any wrong document from being issued. Finding the bug at 5% kept the impact small, and the first users had a fix in under 8 hours.

## Why we didn't catch it

The 412 shared GST test vectors cover invoices only. QA tested credit notes with whole-rupee invoices, which have no round-off line.

## Action items

| Action | Owner | Status |
|---|---|---|
| Correct the example in the credit note specification | Rahul Menon | Done |
| Add credit note cases to the shared test vectors | Rahul Menon | In progress, 5.15 |
| Add amounts with paise to the QA test data | Ritu Agarwal | Done |
| Alert when the server rejects over 1% of invoices or credit notes from one app version | Shreya Ghosh | In progress |

@@@ PRODUCT | 14. Mobile Incidents | Postmortem: Collect Now Missing After Login (December 2026)
**Severity:** S1 · **Version:** 5.14.1, Android and iOS · **Author:** Joel D'Souza · **Published:** 16 December 2026

## Summary of the missing button

After 5.14.1 reached everyone, users who had just installed the app or logged in again did not see "Collect now" until feature flags loaded. Usually that took seconds, but on weak connections it could take up to 15 minutes. About 5,800 businesses were affected over two days. Payment links kept working.

## Root cause

5.14.0 moved default flag values into a shared JSON file. Kill switches work the other way round from normal flags: on means the feature is disabled. The file set every missing flag to on for internal testing, and that value was merged by mistake. With no saved flags, the app read `mobile_payments_collect_kill_switch` as on and hid the button.

The bug was already in 5.14.0, but only 5% of Android users had it, and few of them were logging in for the first time.

## Timeline (IST)

- Fri 11 Dec, 11:00: 5.14.1 at 100%
- Fri 11 Dec, 18:10: support reports nine similar tickets
- Fri 11 Dec, 19:30: cause found by testing a fresh install
- Sat 12 Dec, 13:00: 5.14.2 reaches the first Android users
- Sun 13 Dec, 10:30: 5.14.2 at 100% on both platforms

## Why we didn't catch it

- All QA devices had saved flags from earlier builds.
- The hotfix smoke test does not include a fresh install.
- A missing button causes no crash and no error, so no alert fired.

## Action items

| Action | Owner | Status |
|---|---|---|
| All kill switches default to off, with a unit test | Joel D'Souza | Done in 5.14.2 |
| Add a fresh install to the hotfix smoke test | Farhan Qureshi | Done |
| Alert on a drop in "Collect now" taps | Karthik Reddy | January 2027 |
| CODEOWNERS approval for the default flags file | Vikram Nair | Done |

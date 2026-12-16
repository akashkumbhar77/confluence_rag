@@@ PRODUCT | Ledgerly Mobile (Product & Developer Handbook) Home | 15. Product Development
How ideas become features: plans, specifications, experiments, research and decisions.

- Process: [[From Idea to Launch]], [[Beta Programme]]
- Plans: [[Mobile OKRs Q4 2026]], [[Q1 2027 Delivery Plan]]
- Specifications: [[PRD: Voice Invoice in Hindi]], [[PRD: Android Home Screen Widget]], [[PRD: E-invoicing (IRN Generation)]], [[PRD: Tally Export on iOS]], [[Discovery: Inventory Lite]]
- Technical proposals: [[RFC: Move Token Storage to DataStore and Tink]], [[RFC: Raise the Minimum iOS Version to 17]]
- Learning: [[Experiment Log 2026]], [[User Research: Summary of 2026 Interviews]], [[Customer Feedback Themes 2026]]
- Decisions: [[Product Decision Log]]

**Owner:** Aditya Rao (Product Manager, Mobile)

@@@ PRODUCT | 15. Product Development | From Idea to Launch
**Owner:** Aditya Rao (Product Manager, Mobile) · **Last reviewed:** November 2026

## The six stages

| Stage | Output | Who decides to continue | Typical time |
|---|---|---|---|
| 1. Intake | One-paragraph problem statement in the LMOB "Ideas" board | PM | Reviewed weekly |
| 2. Discovery | Interviews, data, rough sketches | PM and Lead Designer | 1 to 3 weeks |
| 3. Specification | PRD and Figma file | PM, EM and platform leads | 1 to 2 weeks |
| 4. Build | Code behind a feature flag, tests, analytics | Owning team | 1 to 4 trains |
| 5. Beta | Feedback from the beta group | PM and QA Lead | 1 to 2 trains |
| 6. Launch and review | Flag at 100%, results after 30 days | PM | 30 days |

## What a PRD must contain

1. The problem, with evidence (interviews, tickets or data)
2. Who it is for, using our [[User Personas]]
3. What is in scope and what is not
4. Behaviour offline
5. Success metrics with a number and a date
6. Plan availability (Starter, Growth, Business)
7. Open questions, each with an owner

## How we prioritise

We score ideas with RICE (reach, impact, confidence, effort) once a quarter. Two things override the score: legal requirements, and bugs that put money or data at risk.

## When we stop a feature

If a launched feature misses its success metric by more than half after 60 days, the PM proposes to fix it or remove it. In 2026 we removed one feature this way: invoice themes (decision D-09 in the [[Product Decision Log]]).

@@@ PRODUCT | 15. Product Development | Beta Programme
**Owner:** Aditya Rao (Product Manager, Mobile) · **Last reviewed:** November 2026

## Who is in the beta group

- 420 businesses: 310 on Android and 110 on iOS
- Chosen to match our users by language, plan and state. At least 30% use phones with 3 GB RAM or less.
- Beta access is controlled by business ID in Unleash, with the segment `mobile-beta`. Beta users run the normal store version of the app.

## How to run a beta

1. Agree the questions you want answered before turning the flag on.
2. Turn the flag on for `mobile-beta` after the train reaches 100%.
3. Message the WhatsApp beta group in Hindi and English.
4. Collect feedback for at least 10 days.
5. Write the result on the PRD page.

## Exit criteria

- No open S1 or S2 bugs in the feature
- At least 50 businesses used it more than once
- At least 4 out of 5 average rating in the in-app question

## Joining or leaving

Support adds businesses on request. Beta businesses get one free month of their plan per year as a thank-you.

@@@ PRODUCT | 15. Product Development | Mobile OKRs Q4 2026
**Owner:** Neha Kapoor and Aditya Rao · **Last reviewed:** 14 December 2026

The financial year runs April to March. Q4 here means October to December 2026.

## Objective 1: Businesses get paid faster

| Key result | Start (Sep) | Target (Dec) | Now (14 Dec) | Status |
|---|---|---|---|---|
| Share of invoices paid through UPI link | 31% | 35% | 34% | Close |
| Median days to get paid | 10 | 9 | 9 | Met |
| Growth businesses with automatic reminders on | 71% | 80% | 77% | Behind |

## Objective 2: Releases are boring

| Key result | Start (Sep) | Target (Dec) | Now (14 Dec) | Status |
|---|---|---|---|---|
| Hotfixes in the quarter | 1 in Q3 | 0 | 3 | Missed |
| Crash-free users on Android | 99.80% | 99.80% | 99.82% | Met |
| Critical flows covered by Maestro | 6 of 8 | 8 of 8 | 8 of 8 | Met |

## Objective 3: Ready for 2027

| Key result | Target (Dec) | Now (14 Dec) | Status |
|---|---|---|---|
| Voice invoice specification approved | Approved | Approved 4 December | Met |
| E-invoicing specification approved | Approved | In review | Behind |
| Token storage migration built | In 5.15 behind a flag | Merged 11 December | Met |

## What we take into Q1

Objective 2 was missed because of 5.11.1, 5.14.1 and 5.14.2. Q1 has fewer features and gives 20% of each team's time to release safety.

@@@ PRODUCT | 15. Product Development | Q1 2027 Delivery Plan
**Owner:** Neha Kapoor (Engineering Manager, Mobile) · **Last reviewed:** December 2026

This page turns the Q1 part of the [[Mobile Roadmap 2027]] into trains. Dates are plans and can move.

## Trains in Q1 2027

| Train | Rollout start | Main content |
|---|---|---|
| 5.15 | Wed 6 Jan 2027 | Token storage migration (flag), Android widget internal beta |
| 5.16 | Wed 20 Jan 2027 | Android widget to the beta group, "Collect now" tap alert |
| 5.17 | Wed 3 Feb 2027 | Voice invoice to the beta group, Android widget to everyone |
| 5.18 | Wed 17 Feb 2027 | Voice invoice improvements |
| 5.19 | Wed 3 Mar 2027 | Voice invoice to everyone on Growth and above |
| 5.20 | Wed 17 Mar 2027 | Financial year rollover fixes only |

## Capacity by team

| Team | Engineers | Features | Release safety | Bugs and support |
|---|---|---|---|---|
| Mobile Core | 4 | 50% | 30% | 20% |
| Mobile Billing | 4 | 65% | 15% | 20% |
| Mobile Payments | 4 | 65% | 15% | 20% |

## Dependencies on other teams

- **Platform:** speech-to-text proxy in api-gateway, needed by 15 January for voice invoice
- **Billing backend:** e-invoicing sandbox access, needed by 1 March
- **Legal:** consent text for voice recording, needed by 20 January

@@@ PRODUCT | 15. Product Development | PRD: Voice Invoice in Hindi
**Status:** Approved 4 December 2026 · **Owner:** Aditya Rao (PM) · **Engineering:** Rahul Menon, Imran Sheikh · **Design:** Meera Joshi · **Epic:** LMOB-1880

## Problem

Traders like Ramesh type slowly and create 15 to 30 invoices a day. On Hindi phones, the median time to add one line item is 14 seconds, against 8 seconds in English. 11 of 42 people interviewed in 2026 asked to speak items instead of typing them.

## What we will build

The user taps a microphone in the invoice editor and says, for example, "do kilo cheeni pachaas rupaye" (two kilos of sugar, fifty rupees). The app adds a line with item, quantity, unit and rate. The user always checks the line before it is saved.

## Scope

| In scope | Not in scope |
|---|---|
| Hindi, and Hindi mixed with English words | Marathi, Tamil and other languages |
| Adding line items | Choosing a customer or sending by voice |
| Android 10 and above | iOS (parity ticket LMOB-1881) |
| Growth plan and above | Starter plan |

## How it works

1. The app records up to 15 seconds of audio.
2. The audio goes to a speech-to-text service through `api-gateway` and is processed in Mumbai. It is not stored.
3. An on-device parser turns the text into item, quantity, unit and rate. Number words and units come from a shared JSON file.
4. Fields with confidence below 0.7 are highlighted, the same rule as [[Receipt Scanning (OCR)]].

Voice needs an internet connection. Offline, the microphone is hidden and typing works as usual.

## Success metrics

- 25% of Hindi-language Growth businesses use it weekly, 60 days after launch
- Median time per line item under 9 seconds
- At least 85% of spoken lines accepted without edits

## Prototype results

Tested in November 2026 with 12 traders in Nagpur and Indore. 81% of lines were right the first time. In noisy markets this fell to 68%. The most common mistake was confusing "dhai" (2.5) with "do" (2).

## Rollout

Flag `mobile_invoices_voice_entry`. Beta in 5.17 (February 2027), everyone on Growth and above in 5.19 (March 2027).

## Open questions

| Question | Owner | Due |
|---|---|---|
| Consent text before the first recording | Legal and Aditya Rao | 20 January 2027 |
| Cost per request at 25% adoption | Aditya Rao | 15 January 2027 |

@@@ PRODUCT | 15. Product Development | PRD: Android Home Screen Widget
**Status:** In development · **Owner:** Aditya Rao (PM) · **Engineering:** Karthik Reddy · **Design:** Meera Joshi · **Epic:** LMOB-1403

## Problem

The iOS widget, launched in 5.3, is used by 12% of iOS users, who open the app 1.6 times as often as others. 78% of our users are on Android and do not have it.

## What we will build

- One widget size (4 × 2) with today's collections, the overdue total and a "New invoice" button
- A tap on an amount opens Home or the overdue list
- An option to hide amounts until the widget is tapped, off by default

## Technical notes

- Built with Jetpack Glance in a new module, `:feature:widget`
- Reads the local database; it never calls the network
- Updates after each sync, so data can be up to 15 minutes old in the background
- When app lock is on, the widget hides all amounts

## Success metrics

- 10% of Android users add the widget within 60 days
- No measurable effect on ANR rate

## Rollout

Flag `mobile_home_widget`. Internal in 5.15, beta group in 5.16, everyone in 5.17.

## Risks

Vivo and Xiaomi phones stop background updates to save battery, so the widget shows "Updated at" with a time.

@@@ PRODUCT | 15. Product Development | PRD: E-invoicing (IRN Generation)
**Status:** In review, not approved · **Owner:** Aditya Rao (PM) · **Engineering:** Rahul Menon (mobile), Shreya Ghosh (backend) · **Epic:** LMOB-1890

## Problem

Businesses above the government turnover limit must register business-to-business invoices on the Invoice Registration Portal (IRP) and print the Invoice Reference Number (IRN) and a signed QR code. Our customers do this by hand on the portal today. About 3,400 Ledgerly businesses have told us they are above the limit, and 46 left in 2026 because we don't support it.

## What we will build

1. A setting, "My business must issue e-invoices", with portal credentials entered on the web dashboard only
2. After an invoice is sent, the server requests the IRN and adds the IRN and QR code to the PDF
3. Invoice status shows "IRN pending", "IRN received" or "IRN failed" with a reason
4. Cancelling an IRN within the 24-hour window that the portal allows

## Scope

| In scope | Not in scope |
|---|---|
| B2B invoices and credit notes | E-way bills |
| Both apps and the web dashboard | Bulk upload of old invoices |
| Business and Enterprise plans | Starter and Growth plans (under discussion) |

## Offline behaviour

An invoice sent offline has no IRN until it syncs. The provisional PDF says "IRN pending". The app warns that goods should not be sent out before the IRN arrives.

## Success metrics

- 60% of eligible businesses switch it on within 90 days
- 98% of IRN requests succeed the first time
- No customer lost for this reason in the second half of 2027

## Open questions

| Question | Owner |
|---|---|
| Should Growth plan get this? Sales says yes | Aditya Rao and Ananya Bose |
| Connect to the portal directly or through a GST Suvidha Provider? | Shreya Ghosh |
| What happens to invoices that fail validation on the portal? | Rahul Menon |

@@@ PRODUCT | 15. Product Development | PRD: Tally Export on iOS
**Status:** Approved, not started · **Owner:** Aditya Rao (PM) · **Engineering:** Divya Shetty · **Epic:** LMOB-1613

## Problem

Tally export exists on Android and on the web dashboard. iOS users ask support for it about 60 times a month.

## What we will build

The same flow as Android: Reports → Export to Tally, pick a date range, share the file. The server already builds the XML, so the work is mostly screens. Ledger mapping (Settings → Tally mapping) is included.

## Estimate

Three weeks for one iOS engineer plus one week of QA. Planned for Q2 2027.

## Why it was not done earlier

Only 22% of our users are on iOS, and most of those are freelancers whose accountants take PDFs. In 2026 the time went to the iOS sync engine instead (decision D-08 in the [[Product Decision Log]]).

@@@ PRODUCT | 15. Product Development | Discovery: Inventory Lite
**Status:** Discovery, no commitment · **Owner:** Aditya Rao (PM) · **Last reviewed:** December 2026

## What we heard

19 of 42 people interviewed in 2026 track stock in a notebook or not at all. They want one answer: "how many do I have left?". Nobody in our main group asked for purchase orders or batch numbers.

## Early idea

- A count per item that goes down when an invoice is sent and up when a credit note is issued
- Manual corrections with a reason
- A low-stock list on Home

## Hard problems

- **Offline counts:** two phones selling the same item offline will both subtract. Last write wins would lose one sale. We would need to sync changes ("minus 3") instead of totals.
- **Units:** traders buy in boxes and sell in pieces.
- **Tally:** stock vouchers are not part of our export today.

## Next step

Test a clickable prototype with eight traders in February 2027. Go or no-go by the end of March 2027. The roadmap places delivery in Q3 2027.

@@@ PRODUCT | 15. Product Development | RFC: Move Token Storage to DataStore and Tink
**Status:** Accepted 13 November 2026 · **Author:** Lakshmi Narayan · **Reviewers:** Vikram Nair, Security team · **Ticket:** LMOB-1850

## Why

`EncryptedSharedPreferences` is deprecated. It also causes about 40 crashes a week on some Android 8 and 9 phones when the Keystore key is lost. The August 2026 penetration test listed it as a low finding.

## Proposal

Store access and refresh tokens in Jetpack DataStore, encrypted with Google Tink. The Tink key is protected by Android Keystore. The `SecureStore` interface in `:core:common` stays the same, so no feature code changes.

## Migration steps

1. On first launch with the flag on, read tokens from the old store.
2. Write them to the new store and read them back to check.
3. Delete the old values only after one successful token refresh.
4. If any step fails, keep using the old store and record a non-fatal error.

If the Keystore key is lost, the user logs in again with an OTP. Unsynced data is kept.

## Alternatives we rejected

| Option | Why not |
|---|---|
| Keep EncryptedSharedPreferences | No fixes from Google, known crashes |
| Put tokens in the SQLCipher database | Tokens are needed before the database opens |
| Write our own encryption | We should not maintain cryptography code |

## Rollout

Flag `mobile_core_datastore_tokens`: 1% in 5.15, 25% in 5.16, 100% in 5.17. The old code is removed in 5.19. We stop if logouts per day rise by more than 5%.

@@@ PRODUCT | 15. Product Development | RFC: Raise the Minimum iOS Version to 17
**Status:** Accepted 20 November 2026 · **Author:** Sneha Pillai · **Reviewers:** Aditya Rao, Neha Kapoor

## Why

iOS 17 lets us use the Observation framework (`@Observable`), which removes many unnecessary screen updates. It also removes 23 workarounds for iOS 16 bugs.

## Who is affected

| iOS version | Share of iOS users, November 2026 |
|---|---|
| iOS 18 and newer | 81.6% |
| iOS 17 | 16.1% |
| iOS 16 | 2.3% |

All supported iPhones (XS, XR and newer) can install iOS 17, so nobody needs a new phone. We expect iOS 16 to fall below our 1% limit by April 2027.

## Plan

1. February 2027: in-app notice for iOS 16 users
2. April 2027: check that the share has been below 1% for two months; PM and EM approve
3. Q2 2027: release with deployment target 17.0
4. Move ViewModels from `ObservableObject` to `@Observable`, one package per train

Users who stay on iOS 16 keep the last supported version, which works with the API for at least six months.

@@@ PRODUCT | 15. Product Development | Experiment Log 2026
**Owner:** Aditya Rao (Product Manager, Mobile) · **Last reviewed:** December 2026

## All experiments in 2026

| ID | Experiment | Dates | Result | Decision |
|---|---|---|---|---|
| E-01 | Shorter sign-up (3 steps instead of 5) | 2 Feb to 1 Mar | First invoice on day 1: 46% to 53% | Shipped in 5.2 |
| E-02 | Ask for notifications after the first invoice, not at start | 9 Mar to 5 Apr | Permission granted: 48% to 67% | Shipped in 5.3 |
| E-03 | Invoice themes (four PDF colours) | 1 Jun to 12 Jul | 3% used them, no effect on payment | Removed |
| E-04 | Friendly reminder wording | 3 Aug to 30 Aug | Paid within 3 days: 22% to 26% | Now the default |
| E-05 | QR code first on "Collect now" | 5 Oct to 1 Nov | Completed payments: 61% to 72% | Shipped in 5.13 |
| E-06 | Yearly plan offer on Home | 2 Nov to 29 Nov | No clear difference | Stopped |

Details: [[Experiment: QR Code First on Collect Now]] and [[Experiment: Friendly Reminder Wording]].

## Rules for experiments

- Users are split by business ID, so everyone in one business sees the same version.
- Write the main metric and the required sample size before starting.
- Run for at least two full weeks, because invoicing follows a weekly rhythm.
- Never experiment on GST calculations, invoice amounts or security.
- Stop at once if crash-free users or payment success gets worse.

@@@ PRODUCT | 15. Product Development | Experiment: QR Code First on Collect Now
**ID:** E-05 · **Owner:** Karthik Reddy and Aditya Rao · **Dates:** 5 October to 1 November 2026 · **Decision:** Shipped in 5.13

## Question

On Android, "Collect now" opened with a list of UPI apps, and the QR code was one tap away. In shops the customer pays with their own phone, so the list is not useful. Do more payments complete if the QR code comes first?

## Set-up

- 50/50 split of Android businesses, 24,600 in total
- Main metric: share of "Collect now" sessions with a confirmed payment
- Safety metrics: time to payment, crash-free users

## Results

| Metric | List first | QR first |
|---|---|---|
| Sessions with a confirmed payment | 61% | 72% |
| Median time to payment | 48 s | 31 s |
| Crash-free users | 99.81% | 99.80% |

The difference in completed payments is statistically significant (p < 0.01).

## What we did next

QR first became the default on both platforms in 5.13. iOS already used the QR code as its fallback. The app list is still available under "Other ways to pay" on Android.

@@@ PRODUCT | 15. Product Development | Experiment: Friendly Reminder Wording
**ID:** E-04 · **Owner:** Karthik Reddy · **Dates:** 3 August to 30 August 2026 · **Decision:** Now the default template

## Question

Business owners told us they avoid reminders because the message sounds rude. Does friendlier wording keep them on without slowing payment?

## The two messages

- **Old:** "Payment of invoice {number} is due. Please pay immediately."
- **New:** "Hello {name}, a small reminder from {business}: invoice {number} is due on {date}. You can pay here: {link}. Thank you!"

## Results

| Metric | Old | New |
|---|---|---|
| Invoice paid within 3 days of the reminder | 22% | 26% |
| Businesses turning reminders off | 7.9% | 6.0% |
| Customers blocking the WhatsApp number | 0.41% | 0.28% |

## Notes

- The first version of the Tamil text was rejected by Meta as marketing. The reworded text was approved two days later.
- About 180 businesses in the test were affected by the duplicate reminders on 18 August and were left out of the analysis.

@@@ PRODUCT | 15. Product Development | User Research: Summary of 2026 Interviews
**Owner:** Meera Joshi and Aditya Rao · **Last reviewed:** August 2026

We held 42 interviews in four rounds. The [[User Personas]] are based on them.

## Interview rounds

| Round | When | Who | Topic |
|---|---|---|---|
| 1 | February 2026 | 10 new businesses in Bengaluru | First week with the app |
| 2 | April 2026 | 12 traders in Nagpur and Indore | Collecting payments |
| 3 | June 2026 | 11 manufacturers in Surat and Coimbatore | Branches and accountants |
| 4 | August 2026 | 9 chartered accountants in Pune | Reports and exports |

## Main findings

1. **Chasing money feels awkward.** 27 of 42 delay reminders to avoid upsetting a customer. This led to the friendly wording experiment.
2. **WhatsApp is the office.** 38 of 42 share every invoice on WhatsApp. Email is used mostly for large companies.
3. **Shared phones are common.** 14 of 42 share one phone with family or staff, which supported [[Biometric App Lock]].
4. **Accountants want files, not apps.** 8 of 9 asked for Excel or Tally files. They rarely log in.
5. **Typing is the slow part** for Hindi and Marathi users. This led to voice invoice.

## Quotes

- "If I send a hard message, next time he will buy from someone else." (trader, Nagpur)
- "My son types. I only check the total." (trader, Indore)
- "Give me the Excel and I am happy." (chartered accountant, Pune)

@@@ PRODUCT | 15. Product Development | Customer Feedback Themes 2026
**Owner:** Aditya Rao (Product Manager, Mobile) · **Last reviewed:** December 2026

Taken from 9,200 mobile-related Zendesk tickets, store reviews and Sales calls between January and November 2026.

## Top requests

| Request | Mentions | Status |
|---|---|---|
| Edit an invoice after sending | 1,140 | Will not do. Credit notes instead, in the app since 5.14 |
| Turn off reminders for one customer | 870 | Done in 5.12 |
| Stock or inventory | 790 | Discovery |
| Tally export on iOS | 640 | Planned for Q2 2027 |
| Add items by voice | 410 | Planned for Q1 2027 |
| Kannada and Telugu | 380 | Planned for 2027 |
| E-invoicing | 350 | Planned for Q2 2027 |
| Excel customer import on iOS | 160 | Not planned |

## Top complaints

| Complaint | Mentions | What we did |
|---|---|---|
| OTP arrives late | 620 | Backup SMS route added in May 2026 |
| Payment made but invoice shows unpaid | 540 | Polling in 5.2; tickets fell by 63% |
| App is slow on old phones | 480 | Performance work in 5.5 |
| Number pending for a long time | 210 | Fixed in 5.8.1 and 5.9 |

## Store ratings

| Store | January 2026 | December 2026 |
|---|---|---|
| Google Play | 4.2 | 4.5 |
| App Store | 4.5 | 4.7 |

@@@ PRODUCT | 15. Product Development | Product Decision Log
**Owner:** Aditya Rao (Product Manager, Mobile) · **Last reviewed:** December 2026

Product and process decisions. Technical decisions are in [[Architecture Decision Records]].

## Decisions

| ID | Date | Decision | Reason |
|---|---|---|---|
| D-01 | January 2026 | Sent invoices can never be edited, even within a few minutes | GST records must not change, and the customer may already have the PDF |
| D-02 | February 2026 | Reports move back within one tap of Home | Usage fell 29% after the 5.0 redesign |
| D-03 | March 2026 | Payment safety goes ahead of the customer features in 5.2 | Backend outage on 12 March |
| D-04 | April 2026 | Automatic reminders stay on Growth and above | Main reason businesses upgrade from Starter |
| D-05 | May 2026 | No Excel customer import on iOS | Under 2% of iOS users would use it |
| D-06 | June 2026 | Raise the minimum version to 5.0 on 1 July | v2 API switch-off |
| D-07 | July 2026 | Two-week release trains from 5.5 | Releases every five to six weeks were large and risky |
| D-08 | August 2026 | iOS sync engine before Tally export on iOS | Reliability affects everyone; Tally affects few iOS users |
| D-09 | July 2026 | Remove invoice themes | Used by 3% and made PDFs harder to maintain |
| D-10 | September 2026 | Merging customers cannot be undone | Undo needs a history of every invoice move; only two requests |
| D-11 | October 2026 | Skip the 11 November train | Regression fell in Diwali week |
| D-12 | December 2026 | E-invoicing starts with Business and Enterprise plans | Proposed, not final. Sales wants Growth included |

@@@ PRODUCT | Ledgerly Mobile (Product & Developer Handbook) Home | 16. Meeting Notes
Notes and decisions from planning, retros, triage and design reviews.

**Owner:** Neha Kapoor (Engineering Manager, Mobile)

@@@ PRODUCT | 16. Meeting Notes | Retro: Release 5.11
**Date:** Friday 23 October 2026 · **Present:** whole mobile team · **Facilitator:** Neha Kapoor

## What went well

- The crash alert reached on-call within minutes, and the rollout was halted 25 minutes later.
- Finding the cause took under five hours, with Android and QA working in one call.

## What went badly

- The PDF folder change was in the same pull request as the targetSdk update. The description did not mention it, so reviewers missed it.
- Regression used Android 14 phones for sharing. The only Android 15 phone was with a developer.
- The fix was ready on Friday night, but nobody with Play Console release rights was free until Saturday morning.

## Actions

| Action | Owner | Status on 16 December |
|---|---|---|
| Device shelf phones stay in the QA room during regression | Farhan Qureshi | Done |
| PR template asks "Does this move or rename files on the device?" | Vikram Nair | Done |
| Weekend release captain cover | Neha Kapoor | In progress |

@@@ PRODUCT | 16. Meeting Notes | Retro: Release 5.13
**Date:** Friday 27 November 2026 · **Present:** whole mobile team · **Facilitator:** Farhan Qureshi

## What went well

- Skipping the Diwali train was right: nobody worked in the holiday week and nothing broke.
- The QR code experiment went from idea to 100% in seven weeks.

## What went badly

- Four weeks of changes made regression long: 212 test cases instead of about 180.
- The daily summary was tested only on businesses with payments, so the empty case was missed (LMOB-1822).

## Actions

| Action | Owner | Status on 16 December |
|---|---|---|
| After a skipped train, hold low-priority changes for the next one | Neha Kapoor | Done |
| Every notification ticket needs a "nothing to report" test | Ritu Agarwal | Done |

@@@ PRODUCT | 16. Meeting Notes | Q1 2027 Planning Notes
**Date:** Thursday 3 December 2026 · **Present:** Neha Kapoor, Aditya Rao, Vikram Nair, Sneha Pillai, Farhan Qureshi, Meera Joshi, Rahul Menon, Karthik Reddy

## Decisions

1. Voice invoice is the main feature of the quarter. Android first; iOS is reviewed after launch results.
2. The Android widget ships before voice invoice because it is smaller and lower risk.
3. No new features in 5.20 (17 March 2027), because the financial year changes two weeks later.

## Discussion

- **Voice cost:** Aditya estimated ₹0.35 per request. At 25% adoption that is about ₹4 lakh a month. Final numbers are due on 15 January.
- **iOS capacity:** Sneha asked for two trains to finish the Swift 6 migration. Agreed: Reports package in 5.16 and OCR package in 5.18.
- **QA:** two testers for two trains a month is tight. Neha has asked for one more QA engineer from April; not approved yet.

## Parked

- Apple Watch app: not planned for 2027.
- Dark theme for PDFs: no customer has asked.

@@@ PRODUCT | 16. Meeting Notes | Bug Triage Notes: December 2026
**Chair:** Farhan Qureshi (QA Lead) · Triage runs on Monday and Thursday at 12:00 IST

## Thursday 10 December 2026

| Ticket | Bug | Severity | Team | Decision |
|---|---|---|---|---|
| LMOB-1855 | Credit note total wrong when the invoice has round-off | S1 | Mobile Billing | Stop the rollout, hotfix 5.14.1 |
| LMOB-1853 | Daily summary opens Invoices instead of Home on iOS | S3 | Mobile Payments | 5.15 |
| LMOB-1851 | Tamil text cut off on the credit note button | S4 | Mobile Billing | 5.16 |

## Monday 14 December 2026

| Ticket | Bug | Severity | Team | Decision |
|---|---|---|---|---|
| LMOB-1858 | "Collect now" missing after login | S1 | Mobile Payments | Fixed in 5.14.2, closed |
| LMOB-1860 | Background sync rarely runs on Vivo Y17s | S3 | Mobile Core | Investigate in 5.16 |
| LMOB-1862 | Ageing report PDF has an empty last page | S4 | Mobile Billing | Server fix, moved to LED-2291 |
| LMOB-1863 | Customer search ignores Gujarati names | S3 | Mobile Payments | 5.16 |

## Open bugs on 14 December

| Severity | Android | iOS | Both |
|---|---|---|---|
| S1 | 0 | 0 | 0 |
| S2 | 0 | 0 | 0 |
| S3 | 11 | 8 | 14 |
| S4 | 23 | 19 | 31 |

@@@ PRODUCT | 16. Meeting Notes | Design Review: iOS Sync Engine Rewrite
**Date:** Tuesday 4 August 2026 · **Present:** Sneha Pillai, Joel D'Souza, Vikram Nair, Rohan Iyer

## Proposal

Replace the queue-based iOS sync engine with a Swift actor, so that only one sync can run at a time and Swift 6 can check it for data races.

## Questions raised

- **Vikram:** what happens if the app is killed while a row is being sent? Sneha: the server ignores duplicates through the Idempotency-Key, so the row can be sent again.
- **Rohan:** can two devices upload at once? Yes, the server handles the order.
- **Joel:** should we share code with Android? Not now; see ADR-006 for the only Kotlin Multiplatform candidate.

## Decision

Approved for 5.8.

## Note added on 11 September 2026

Vikram's question was the right one. The row was safe to send again, but nothing moved it back to `pending`. That caused [[Postmortem: iOS Invoices Stuck in the Outbox (September 2026)]]. Design reviews now list every state a row can be left in.

@@@ PRODUCT | 3. Architecture | ADR-001: Native Apps Instead of Cross-platform
**Status:** Accepted · **Date:** March 2022 · **Deciders:** Rohan Iyer, Neha Kapoor

## Context

We were starting the mobile apps with three engineers. A cross-platform framework promised one codebase. Our target phone had 2 GB of RAM and cost under ₹8,000.

## Options compared

We built the same invoice list in each option and ran it on a 2 GB phone.

| Option | Cold start | Scrolling | UPI and camera |
|---|---|---|---|
| Native Kotlin | 1.1 s | Smooth | Direct access |
| Flutter | 2.3 s | Mostly smooth | Plugins, two not maintained |
| React Native | 3.0 s | Visible stutter | Plugins, custom code needed for UPI |

## Decision

Build two native apps, Android first.

## Consequences

- Every feature is built twice. We accept this and track gaps in the [[Platform Feature Parity Matrix]].
- The iOS app came four months after Android.
- Shared logic is kept in step through test vectors and JSON files instead of shared code.

@@@ PRODUCT | 3. Architecture | ADR-002: Jetpack Compose for New Android UI
**Status:** Accepted · **Date:** February 2023 · **Deciders:** Vikram Nair

## Context

The first app used XML views. Forms with many states, such as the invoice editor, caused most UI bugs.

## Decision

All new screens use Jetpack Compose. Old screens are rewritten when they need a larger change, not just for the sake of it.

## Consequences

- About 1.5 MB larger download at first
- Slow first scroll on cheap phones until baseline profiles arrived in 5.5
- In December 2026, two XML screens remain: the licences page and the old PDF preview

@@@ PRODUCT | 3. Architecture | ADR-003: Local Database as the Source of Truth
**Status:** Accepted · **Date:** June 2023 · **Deciders:** Vikram Nair, Rohan Iyer, Neha Kapoor

## Context

The 1.x app needed internet for everything. 31% of businesses that left in 2023 named this as a reason. Markets and warehouses often have weak signal.

## Options compared

| Option | Good | Bad |
|---|---|---|
| Cache API responses | Quick to build | Cannot create invoices offline |
| Third-party sync product | Less code | Data stored outside India, cost per user |
| Own outbox and change feed | Full control, works with our API | We maintain the sync engine |

## Decision

Screens read only from the local database. Writes go to the database and an outbox table in one transaction. A sync engine exchanges changes with the server. Details: [[Offline-first Sync Engine]].

## Consequences

- Shipped in 3.0 (February 2024) after seven months of work
- The server must give invoice numbers, so offline invoices show "Number pending"
- Sync bugs are hard to see. We learned this again with iOS 5.8.0.

@@@ PRODUCT | 3. Architecture | ADR-004: Store Money as Integer Paise
**Status:** Accepted · **Date:** June 2023 · **Deciders:** Rahul Menon, Rohan Iyer

## Context

Early versions stored money as `Double`. An invoice with three lines of ₹33.10 at 18% GST differed from the server by one paisa, and the server rejected it. About 0.2% of invoices failed this way.

## Decision

All amounts are 64-bit integers in paise, in the database, the API and the domain code. Quantities are in thousandths and GST rates in basis points.

## Consequences

- Rounding happens in one place, the GST engine
- Amounts are formatted only when shown on screen
- Rejections caused by different totals fell from 0.2% to under 0.001%

@@@ PRODUCT | 3. Architecture | ADR-005: GRDB Instead of Core Data on iOS
**Status:** Accepted · **Date:** January 2024 · **Deciders:** Sneha Pillai, Vikram Nair

## Context

Offline-first needed a local database on iOS with the same tables as Android.

## Options compared

| Option | Same SQL as Android | Encryption | Team experience |
|---|---|---|---|
| Core Data | No | Needs extra work | High |
| SwiftData | No, and needs iOS 17 | No | None |
| GRDB | Yes | SQLCipher supported | Low |

## Decision

Use GRDB on SQLite with SQLCipher. Schema and migrations are written as SQL that both platforms share.

## Consequences

- One schema version number for both apps. See [[Database Migration History]].
- New iOS engineers usually need about a week to get used to GRDB.

@@@ PRODUCT | 3. Architecture | ADR-006: Share the GST Engine with Kotlin Multiplatform
**Status:** Proposed, no decision · **Date:** November 2026 · **Author:** Rahul Menon

## Context

The GST engine is written twice, in Kotlin and Swift. 412 shared test vectors keep the two in step. A rule change takes about four days, of which two are repeated work. (Note added in December 2026: the credit note bug in 5.14.0 came from a wrong example in the specification, so shared code would not have prevented it.)

## Proposal

Move `:domain:gst` to Kotlin Multiplatform and ship it to iOS as an XCFramework.

## Arguments for

- One implementation and half the work for each rule change
- Pure logic with no UI, so it is a low-risk first module

## Arguments against

- About 3 MB larger iOS download (41.2 MB today, limit 45 MB)
- iOS engineers would have to debug Kotlin
- Slower iOS CI builds, estimated at 3 to 4 minutes more

## Next step

A pilot in Q4 2027, then a decision. Until then both engines stay.

@@@ PRODUCT | 3. Architecture | Database Migration History
**Owner:** Sneha Pillai (Mobile Core) · **Last reviewed:** November 2026

The current schema version is 23. Both platforms use the same version number. Table details are in [[Local Database Schema]].

## Migrations since 5.0

| Schema version | App version | Change |
|---|---|---|
| 18 | 5.0 | Adds `sync_state`; cursors for API v3 |
| 19 | 5.1 | Adds the `reminders` table |
| 20 | 5.5 | Adds an index on `invoices(status, due_date)` |
| 21 | 5.7 | Adds `customers.archived_at` |
| 22 | 5.8 | Adds an index on `outbox(state)` |
| 23 | 5.12 | Adds `customers.reminders_enabled`, default true |

## Earlier milestones

| Schema version | App version | Change |
|---|---|---|
| 1 | 3.0 | First offline schema: businesses, customers, invoices, invoice_items, payments, outbox |
| 9 | 3.5 | Adds `qty_milli`, replacing decimal quantities |
| 14 | 4.3 | Adds `invoice_items.hsn_sac` |
| 16 | 4.6 | Adds `businesses.invoice_series` for branches |

## Migration problems we have had

- **Version 20** took up to 9 seconds on a Redmi A3 with 20,000 invoices. The app now shows "Updating your data" when a migration takes over a second.
- **Upgrades that skip versions** are normal. We test the upgrade to the current version from 18, 20 and 22 in every release.

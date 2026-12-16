# Pamo

Village Banking Platform for Companies

**System Design Document**

- **Prepared for:** Innovative Metrics Digital
- **Document version:** 1.0 (Draft for review)
- **Date:** 12 December 2026
- **Companion document:** Pamo Requirements Document v1.1
- **Currency:** Zambian kwacha (ZMW, shown as K)

## Contents

- 1. Purpose and Design Drivers
- 2. Architecture Overview
- 3. Components and Responsibilities
- 4. Roles and Permissions
- 5. Data Design
- 6. Ledger and Money Handling
- 7. Approval Engine (President and Secretary)
- 8. Payment Integration
- 9. Key Flows
- 10. Calculations
- 11. Interfaces (API Outline)
- 12. Background Jobs
- 13. Security Design
- 14. Deployment and Operations
- 15. Testing Strategy
- 16. Design Decisions, Risks and Open Items
- 17. Build Order


---

# 1. Purpose and Design Drivers

This document describes how Pamo will be built to satisfy the Pamo Requirements Document (v1.1). It covers architecture, components, data, money handling, approvals, payments, security, deployment and testing. It is written for the development team and for review by the product owner.

The requirements place a few strong constraints on the design:

- **Money is never kept by the platform.** Each group's contributions sit in a dedicated pool wallet with a licensed payment partner. Pamo records and instructs; it does not hold funds.
- **No single person can move group money.** Every payout needs approval from two different officers, the President and the Secretary. The system must enforce this on the server, not just in the interface.
- **HR is offline.** There is no HR user, login or dashboard. Escalations become cases for the platform admin, who works with HR outside the app and records the outcome.
- **Online payments in kwacha** through a payment aggregator, with reliable handling of notifications, failures and duplicates.
- **Financial correctness and transparency:** a double-entry ledger, immutable history, an audit log and member-visible pool balances.
- **Low cost and simple operations:** Flask and SQL on the existing Replit environment and shared database server, with a new database name and new tables.


---

# 2. Architecture Overview

Pamo is a **modular monolith**: one Flask application organised into independent modules (Flask blueprints and service classes) sharing one SQL database. This fits the team's stack and budget, keeps deployment simple, and avoids the operational weight of microservices. Module boundaries are strict (modules talk through service functions, not by reading each other's tables) so that any module can be split out later if needed.

![Figure1 architecture](images/fig1_architecture.png)

*Figure 1. System architecture. Green = in the app, orange dashed = offline or external to Pamo.*

## Technology choices

| Layer | Choice | Reason |
|---|---|---|
| Backend | Python 3, Flask with blueprints | Existing skills; fast to build; one codebase. |
| Data access | SQLAlchemy ORM + Alembic migrations | Safe queries, versioned schema changes, works with the existing SQL server. |
| Database | Existing SQL server, new database (for example pamo_db). PostgreSQL features such as row locks and NUMERIC assumed. | Reuse of infrastructure; ACID transactions for money. |
| Front end | Server-rendered Jinja2 templates with responsive CSS and light JavaScript | Cheap, mobile-first, accessible on low bandwidth. An API layer keeps a later mobile app possible. |
| Authentication | Phone/email + password, OTP by SMS, server-side sessions | Familiar to users; OTP re-used for approval step-up. |
| Background jobs | Scheduler (APScheduler or scheduled deployments) running the job runner | Overdue detection, reminders, reconciliation, approval expiry. |
| Payments | Payment aggregator behind a PaymentProvider adapter | Aggregator is not yet chosen; the adapter keeps Pamo independent of it. |
| Notifications | In-app first; SMS/email provider via adapter | In-app is a Must; SMS/email is a Should. |
| Testing | pytest, aggregator sandbox, test fixtures for financial rules | Money logic must be proven by tests. |


---

# 3. Components and Responsibilities

| Module | Responsibilities |
|---|---|
| Auth and Users | Registration by invitation, login, OTP, sessions, profile, payout account (changes need OTP and a waiting period), suspension. |
| Groups and Roles | Group creation and settings, President and Secretary assignment (two different people), membership, constitution acceptance, lifecycle (Draft, Active, Closed). |
| Savings and Contributions | Contribution requests, payment initiation, min/max checks, shares, member statements. |
| Loans and Repayments | Loan requests, schedule generation, interest accrual, repayments, overdue status, pool utilisation. |
| Approval Engine | Generic two-person approval of any outgoing payment: request, votes, rules, expiry, execution trigger. |
| Marketplace | Surplus offers and borrowing requests between groups; acceptance; inter-group loans using the same loan and approval machinery. |
| Escalations | Escalation creation by President or Secretary; case records, status, notes and recovered amounts. |
| Back Office | Console for platform admins: companies and agreements, employee verification, escalation cases, fee and limit settings. |
| Ledger Service | Double-entry posting, balances, reversals, reconciliation data. The only code allowed to write ledger entries. |
| Payment Adapter | Collections, disbursements, status queries and webhook verification against the aggregator. |
| Reporting | Member, group and platform dashboards; statements; exports. |
| Notifications | In-app, SMS and email messages from events. |
| Scheduler | Timed jobs (section 12). |
| Audit Log | Append-only record of sensitive actions with before and after values. |


---

# 4. Roles and Permissions

Roles are attached to the user (Platform Admin) or to the user's membership of a group (Member, President, Secretary). A person can be a President in one group and a Member in another. The platform has no HR role.

| Action | Member | Secretary | President | Platform Admin |
|---|---|---|---|---|
| Pay contribution or repayment | Yes | Yes | Yes | No |
| Request a loan | Yes | Yes | Yes | No |
| Approve a payout | No | Yes (co-approver) | Yes (co-approver) | No |
| Approve own payout | No | No | No | No |
| Escalate overdue loan | No | Yes | Yes | No |
| Post marketplace offer or request | No | Yes | No | No |
| View group pool and history | Yes | Yes | Yes | Read only |
| Change group settings | Votes | Proposes | Approves | No |
| Verify employees, register companies | No | No | No | Yes |
| Record escalation outcome | No | No | No | Yes |
| Move group money | Never alone | Never alone | Never alone | Never |


---

# 5. Data Design

The design uses new tables in a new database. Money columns are exact decimals (NUMERIC(14,2)), currency is always ZMW, timestamps are stored in UTC, and primary keys are UUIDs or big integers. Every table has created_at and updated_at.

![Figure2 erd](images/fig2_erd.png)

*Figure 2. Core entities. Lines show the main relationships.*

## Key relationships and rules

- A company has many users and many groups. A user belongs to one company.
- group_members links users to groups with a role: member, president or secretary. A database rule and a service check ensure each active group has exactly one president and one secretary, and they are different users.
- contributions, loans and marketplace offers always belong to a group. Loans may also carry a lender_group_id for inter-group loans.
- An approval_request is created for every outgoing payment. Each approval_request has exactly two approvals required, one from each officer role. A unique constraint on (request_id, approver_id) stops a person voting twice.
- payments record every call to the aggregator (in or out) with a unique idempotency_key, so a repeated request cannot cause a double payment.
- ledger_entries always come in balanced sets (sum of debits equals sum of credits per txn_id). Entries are never updated or deleted.
- escalations reference the overdue loan. Recovered money arrives as a normal payment into the pool and is posted by the ledger service.
- audit_log is append-only. Application database users have insert and select rights only on it.

## Additional tables

| Table | Purpose |
|---|---|
| constitution_acceptances | Which member accepted which version of the group's terms and when. |
| employee_verifications | Back-office checklist and evidence reference per employee. |
| pool_wallets | One per group: provider wallet reference, status. Balance comes from the ledger and is checked against the provider. |
| notifications | In-app messages and delivery status. |
| platform_settings | Fee percentage, limits, approval expiry, waiting periods. |
| fee_records | Platform fee computed per repayment and its settlement status. |
| reconciliation_runs | Daily comparison results between ledger and aggregator. |
| webhook_events | Raw incoming payment notifications, signature result, processing status, for replay and audit. |


---

# 6. Ledger and Money Handling

Every movement of money is recorded as balanced debits and credits. Balances shown to users are calculated from ledger entries, not stored and edited. If something is wrong, a reversing entry is posted; nothing is deleted.

Accounts per group: POOL (cash in the pool wallet), SAVINGS:member (what the group owes each member), LOANS:loan (money lent out), INTEREST (interest earned by the group), FEE_PAYABLE (platform fee owed to Innovative Metrics Digital).

## Example entries (5 members, 10% monthly interest, 5% platform fee)

| Event | Debit | Credit | Amount |
|---|---|---|---|
| Member contributes | POOL | SAVINGS:member | K2,000 |
| Loan of K5,000 disbursed after two approvals | LOANS:loan | POOL | K5,000 |
| Repayment: K5,000 principal + K500 interest | POOL K5,500 | LOANS:loan K5,000 ; INTEREST K500 | K5,500 |
| Platform fee, 5% of the K500 interest | INTEREST | FEE_PAYABLE | K25 |
| Fee settled to Innovative Metrics Digital | FEE_PAYABLE | POOL (paid out by split settlement) | K25 |
| Cycle end: savings returned | SAVINGS:member | POOL (payout after approval) | per member |
| Cycle end: distributable interest paid | INTEREST | POOL (payout after approval) | K475 shared |

## Rules for handling money in code

- Use Python Decimal and NUMERIC columns. Never use floats for money.
- Round half up to the ngwee (K0.01) once per instalment; put any leftover cents on the final instalment so totals always match exactly.
- Post a payout to the ledger only when the aggregator confirms success. Between request and confirmation the amount is held as pending so the pool cannot be overspent.
- Lock the pool's rows (SELECT FOR UPDATE) when checking balance and creating a payout, to prevent two simultaneous payouts overspending the pool.
- Each payment has a unique idempotency key stored before the call is made.


---

# 7. Approval Engine (President and Secretary)

This is the central safety feature. One generic engine protects every outgoing payment: member loans, marketplace loans, end-of-cycle payouts and refunds.

## Rules enforced by the server

- A payout request is created with the amount, recipient (always the recipient's registered payout account), purpose and a hash of those details.
- Exactly two approvals are needed: one from the group's President and one from the group's Secretary, who must be different users.
- The person receiving the money can never approve it. If the President or Secretary is the borrower, an alternate approver is used under the group rule chosen by the product owner (open item).
- Each approval needs step-up authentication (OTP or PIN). Approvals are stored with time, device and IP.
- If any detail of the request changes, the hash changes, earlier approvals become void and fresh approvals are needed.
- Requests expire after a set time (for example 72 hours) if not fully approved.
- Only after both approvals are valid does the server create the payment instruction. Nothing in the user interface can trigger a payout directly.
- Platform admins have no approval rights and no way to create payouts.
- Every approval, rejection, expiry and execution is written to the audit log, and all group members are notified.

## Request states

Pending (no approvals) → Partially approved (one approval) → Approved (both) → Executing (payment sent) → Completed. Other end states: Rejected, Expired, Cancelled, Failed (payment failed, can be retried with approval intact for a short time).

> Optional safeguards (Should): a cooling-off delay between final approval and payout for large amounts, and per-transaction limits relative to pool size.


---

# 8. Payment Integration

Pamo talks to the aggregator only through a PaymentProvider adapter, so the aggregator can be chosen or changed without touching business logic.

## Adapter interface

| Operation | Purpose |
|---|---|
| create_wallet(group) | Open a pool wallet or virtual account for a new group. |
| request_collection(payer, amount, reference) | Prompt a member to pay by mobile money or another channel into the pool wallet. |
| create_payout(wallet, recipient, amount, idempotency_key) | Send an approved payout from the pool wallet to a member account. |
| get_status(reference) | Check a payment whose notification has not arrived. |
| verify_webhook(headers, body) | Check the signature and source before trusting a notification. |
| get_statement(date) | Fetch provider records for daily reconciliation. |

## How payments are processed

- **Collections:** the member starts a payment in the app; Pamo saves a pending payment, asks the aggregator to collect, and waits. A signed webhook confirms success; Pamo verifies it, posts the ledger entries once (idempotent) and updates shares or the loan schedule.
- **Payouts:** after dual approval, Pamo creates a pending payout, calls create_payout with a unique key, and finalises only on confirmation.
- **Failures and delays:** payments stuck in pending are polled with get_status every few minutes. Failed payments are marked failed, never silently retried without the idempotency key.
- **Reconciliation:** a daily job compares the ledger's pool balance and transactions with the aggregator's statement and raises an alert for any difference.
- **Fee settlement:** the platform fee is split from repayments at settlement, or batched and paid monthly. The mechanism depends on the aggregator (open item).

> Aggregator selection criteria: group wallets or virtual accounts, mobile money coverage in Zambia, collection and payout APIs, webhooks with signatures, split settlement, transaction fees, sandbox, regulatory standing and settlement times. Candidates should be compared before development of the payment module starts.


---

# 9. Key Flows

## 9.1 Onboarding (offline, administrative)

- Innovative Metrics Digital presents Pamo to a company; HR reviews and, if satisfied, signs an agreement. This happens outside the app.
- The platform admin registers the company in the back office, uploads or references the signed agreement and records the HR contact and escalation procedure.
- Employees receive invitations. The platform admin verifies each employee through the agreed checklist and activates the account. HR never logs in.

## 9.2 Contribution

Member opens the group, chooses the amount within min and max, confirms with OTP, pays by mobile money, aggregator confirms, ledger posts Dr POOL / Cr SAVINGS:member, shares update, all members see the new total.

## 9.3 Loan with dual approval

![Figure3 sequence loan approval](images/fig3_sequence_loan_approval.png)

*Figure 3. Loan request, dual approval and payout.*

## 9.4 Repayment

The borrower pays an instalment in the app. The confirmed payment is split between principal and interest, posted to the ledger, the fee is calculated on the interest, and the loan balance and pool utilisation update. Early and partial repayment follow the same path.

## Loan lifecycle

![Figure4 loan states](images/fig4_loan_states.png)

*Figure 4. Loan states.*

## 9.5 Default and escalation (HR offline)

![Figure5 escalation flow](images/fig5_escalation_flow.png)

*Figure 5. Escalation path. Only the orange steps happen outside the app.*

The same path is used when an employee leaves with outstanding obligations (an exit case opened by the platform admin) and for a missed inter-group repayment, where the borrowing group's President and Secretary are the accountable officers.

## 9.6 Marketplace lending

- The lending group's Secretary posts an offer (amount, rate, term); or a borrowing group's Secretary posts a request.
- The other group accepts. An inter-group loan is created.
- Lender side: its President and Secretary approve the release (approval engine). Borrower side: its President and Secretary approve accepting the debt.
- Funds move from the lender's pool wallet to the borrower's pool wallet. Repayments move back with interest, both groups' ledgers update.

## 9.7 Cycle close-out

At the end date the system freezes new contributions, computes each member's savings and share of distributable interest, creates payout requests, and each payout goes through dual approval. When all payouts complete, the group status becomes Closed and statements are generated.


---

# 10. Calculations

These formulas apply unless the product owner decides otherwise (see open items).

| Item | Formula |
|---|---|
| Shares | member shares = member's total contributions in the cycle / total contributions of all members |
| Monthly interest on a loan | outstanding principal x monthly rate (for example K5,000 x 10% = K500) |
| Platform fee | fee % x interest actually received in the month (default 5%; never on principal) |
| Distributable interest | interest received - platform fee - Secretary admin fee (if any) |
| Member's interest payout | distributable interest x member shares |
| Member's total payout | original savings + member's interest payout |
| Pool utilisation | total lent / total pool |

Example: five members each save K2,000, so the pool is K10,000. If all K10,000 is lent at 10%, interest is K1,000, the platform fee is K50, and K950 is shared by members in proportion to their shares (K190 each if all saved equally).


---

# 11. Interfaces (API Outline)

The application exposes a JSON API under /api/v1, used by the web pages and available for a future mobile app. All endpoints require authentication except registration, login and the payment webhook, which uses signature verification.

| Method and path | Purpose | Who |
|---|---|---|
| POST /auth/register, /auth/login, /auth/otp | Register by invitation, log in, verify OTP | Anyone |
| GET /me, PUT /me/payout-account | Profile; change payout account (OTP + waiting period) | User |
| POST /groups; GET /groups/{id} | Create and view a group | Member |
| PUT /groups/{id}/roles | Assign President and Secretary | Members vote |
| POST /groups/{id}/contributions | Start a contribution payment | Member |
| GET /groups/{id}/ledger | Pool balance and full history | Group members |
| POST /groups/{id}/loans; GET /loans/{id} | Request and view a loan | Member |
| POST /loans/{id}/repayments | Start a repayment payment | Borrower |
| GET /approvals?status=pending | List requests waiting for me | President, Secretary |
| POST /approvals/{id}/approve \| reject | Vote on a payout (OTP step-up) | President, Secretary |
| POST /loans/{id}/escalate | Escalate an overdue loan | President, Secretary |
| GET/POST /marketplace/offers; POST /marketplace/offers/{id}/accept | Browse, post and accept offers and requests | Secretary |
| POST /webhooks/payments | Receive aggregator notifications | Aggregator (signed) |
| /admin/companies, /admin/employees/{id}/verify | Register companies, verify employees | Platform Admin |
| /admin/escalations/{id} | Update case status and record recovered amount | Platform Admin |


---

# 12. Background Jobs

| Job | Frequency | What it does |
|---|---|---|
| Overdue detection | Daily | Marks instalments overdue, updates loan status, sends reminders. |
| Due-date reminders | Daily | Notifies members before contributions and instalments are due. |
| Pending payment check | Every 5 minutes | Queries the aggregator for payments with no webhook yet. |
| Approval expiry | Hourly | Expires stale approval requests and notifies the group. |
| Reconciliation | Daily | Compares ledger with aggregator statement and alerts on differences. |
| Cycle close-out | Daily | Starts close-out for groups reaching their end date. |
| Escalation ageing | Daily | Flags open cases past the agreed turnaround. |


---

# 13. Security Design

## Controls

- HTTPS everywhere; secure, HTTP-only session cookies; CSRF protection; strict input validation; rate limiting on login, OTP and payment endpoints.
- Passwords hashed with a modern algorithm; OTP step-up for approvals, payout account changes and payments.
- Role checks on every request on the server, scoped by company and group; one company can never read another's data.
- Secrets (aggregator keys, webhook secrets, database credentials) kept in environment secrets, never in code.
- Sensitive fields (national ID, phone, payout account) encrypted at rest; backups encrypted.
- Append-only audit log for approvals, role changes, rate changes, escalations, recoveries and admin actions.

## Threats and mitigations

| Threat | Mitigation |
|---|---|
| President and Secretary collude to steal | Payouts only to the borrower's verified account; every member sees and is notified of each payout; loan limits; optional cooling-off delay; anomaly alerts (large payout, repeated recipient). |
| One officer acts alone or fakes the second approval | Server-enforced two distinct approvers; approvals bound to a payload hash; OTP step-up; no approve-on-behalf. |
| Account takeover | OTP, rate limiting, session management, alerts on payout account changes, waiting period before a new payout account is usable. |
| Fake or ghost employees | Offline verification checklist by the platform admin before activation. |
| Forged or repeated payment notifications | Webhook signature check, source checks, idempotency keys, unique constraints. |
| Double spending through simultaneous requests | Database transactions and row locks on the pool; pending amounts reserved. |
| Insider abuse by platform staff | Admins cannot create or approve payouts; role separation; full audit log; least-privilege database users. |
| Data leakage | Encryption, minimal data, role scoping, no sensitive data in logs. |
| Calculation errors | Decimal arithmetic, ledger balancing check, automated tests, daily reconciliation. |


---

# 14. Deployment and Operations

- **Hosting:** the existing Replit project runs the Flask app behind a production server (for example Gunicorn). A public HTTPS URL is needed for aggregator webhooks.
- **Database:** the same database server as the earlier project, with a new database for Pamo (for example pamo_db) and new tables only. Separate development and production databases are preferred; if the server plan allows only one database, use separate schemas and strict naming.
- **Migrations:** Alembic, applied during deployment; no manual schema edits in production.
- **Configuration:** environment variables for secrets and settings (fee percentage, approval expiry, aggregator keys, sandbox or live mode).
- **Jobs:** the scheduler from section 12 runs as a separate process or scheduled deployment so web requests are unaffected.
- **Backups and recovery:** daily encrypted database backups, a tested restore procedure, and recovery of pending payments by re-querying the aggregator.
- **Monitoring:** structured logs, error tracking, alerts for failed payments, reconciliation differences, webhook failures and job failures.
- **Environments:** development, staging with the aggregator sandbox, then production for the pilot company.


---

# 15. Testing Strategy

- **Unit tests:** interest, shares, fee and rounding rules; approval rules (two distinct approvers, not the recipient, hash changes void approvals, expiry); role permissions.
- **Ledger tests:** every transaction balances; reversals; balances equal the sum of entries.
- **Payment tests:** duplicate webhooks, out-of-order webhooks, failed and pending payments, retries, using the aggregator sandbox and a fake provider.
- **Concurrency tests:** simultaneous payout attempts on the same pool.
- **End-to-end tests:** full cycle for a group (contribute, borrow, repay, escalate, close out) and a marketplace loan.
- **Security tests:** access across companies and groups, OTP bypass attempts, webhook forgery, OWASP checks.
- **Pilot:** run a real cycle with one company and small amounts before wider rollout.


---

# 16. Design Decisions, Risks and Open Items

## Decisions

| Decision | Reason |
|---|---|
| Modular monolith in Flask | Fits skills and budget; simple deployment; modular boundaries allow later extraction. |
| Non-custodial pool wallets | Platform never holds money; reduces risk and regulatory burden; builds trust. |
| Double-entry ledger as the source of truth | Correct, auditable, reconcilable balances. |
| Generic approval engine with two distinct officers | One mechanism protects every payout and is easy to audit. |
| HR handled offline through back-office cases | Matches the business process; keeps HR out of the app. |
| Payment adapter interface | Aggregator not yet chosen; avoids lock-in. |
| Payouts only to registered accounts | Stops officers redirecting money to a third party. |

## Open items to resolve

- Payment aggregator selection and whether it supports wallets per group, split settlement of the fee and webhooks.
- Who approves when the President or Secretary is the borrower, and what happens when an officer is unavailable for a long period.
- Final interest-sharing rule (proportional to amount saved is assumed) and whether time of saving matters.
- Platform fee level (5% to 10%), who bears it, and the Secretary's admin fee.
- Legal review of fund holding, lending, interest limits and the HR agreement wording.
- Approval expiry period, loan limits and payout cooling-off rules.
- Whether the shared database server allows a separate database per environment.

## Main risks

- Aggregator limitations or outages affecting payments.
- Collusion between the two officers (reduced, not eliminated, by two-person control).
- Manual employee verification becoming a bottleneck.
- Dependence on HR response times for recoveries.
- Regulatory changes affecting wallets, lending or interest.


---

# 17. Build Order

Because the whole feature set is in the MVP, the work is sequenced so that the riskiest parts, money and approvals, are proven early.

- **Step 1:** project setup, database, authentication, roles, audit log; choose the payment aggregator in parallel.
- **Step 2:** back office (companies, agreements, employee verification), invitations and registration.
- **Step 3:** groups, President and Secretary roles, constitution, group settings.
- **Step 4:** ledger service and payment adapter; pool wallets; contributions end to end in the sandbox.
- **Step 5:** loans, schedules and repayments; approval engine with dual approval and payouts.
- **Step 6:** overdue detection, escalations and back-office case handling.
- **Step 7:** marketplace and inter-group loans.
- **Step 8:** cycle close-out, platform fee settlement, dashboards and reporting.
- **Step 9:** reconciliation, security hardening, load and end-to-end tests, pilot with one company.

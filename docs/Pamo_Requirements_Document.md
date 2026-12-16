# Pamo

Village Banking Platform for Companies

**Product Requirements Document**

- **Prepared for:** Innovative Metrics Digital
- **Document version:** 1.1 (Draft for review)
- **Date:** 12 December 2026
- **Currency:** Zambian kwacha (ZMW, shown as K)
- **Source:** Product owner's voice-note transcript describing the Pamo concept

## Changes in version 1.1

- HR is no longer an app user. There is no HR login or dashboard; the HR relationship is an offline, administrative process of contracts and signatures.
- No automatic salary deductions. Members pay online in the app; the HR route is used only when a President or Secretary escalates a default.
- Online payments added, with a non-custodial group pool wallet (digital safe) per group.
- Every payout needs approval from two different officers: the group President and the Secretary.
- All of the above are Must-have features of the first MVP.
- Company name corrected to Innovative Metrics Digital.

## Contents

- 1. Introduction and Purpose
- 2. Problem and Opportunity
- 3. Business Model
- 4. Scope
- 5. Users and Roles
- 6. Functional Requirements
- 7. Non-Functional Requirements
- 8. MoSCoW Prioritisation (Must / Should / Could)
- 9. Assumptions, Risks and Open Questions


---

# 1. Introduction and Purpose

Pamo is a digital village banking platform sold to companies so that their employees can save and borrow together in groups. Group money is kept in a dedicated pool wallet that no single person can empty, and each partner company's HR department backs the process offline through a signed agreement, acting as a safety net against defaults. This document captures the scope, functional and non-functional requirements and the prioritisation (MoSCoW) of Pamo, based on the product owner's explanation. It is the starting point for design, data modelling and development.

> **Name note:** the product is called **Pamo**. Some mentions in the source voice-note transcript were mis-transcribed (for example as Pam or Palm).


---

# 2. Problem and Opportunity

## 2.1 How village banking works today

A village banking group is a set of people who know and trust each other. They sign a constitution, agree on a cycle length (for example six months), and each saves a minimum amount every month (for example K2,000, with a maximum such as K10,000). The pooled savings are lent to members at an agreed monthly interest rate (for example 10%, 20% or 25%). At the end of the cycle everyone receives their original savings back plus a share of the interest earned, based on how much they saved (their shares). Groups today are usually run on WhatsApp and Excel sheets by an administrator who earns a small fee.

## 2.2 Pain points

- **Defaults:** borrowers sometimes fail to repay or disappear with the money. Recovery means court action and forced sale of property, even among colleagues and friends.
- **Idle money and forced borrowing:** for the group to earn what it should, all pooled money must be lent every month. In months when nobody wants to borrow, members may be pushed to borrow and pay interest they do not need. Others only want to save.
- **Manual administration:** record keeping on WhatsApp and spreadsheets is error-prone and time consuming.

## 2.3 The Pamo solution

- **Reduce defaults to near zero** by running village banking inside companies. If a borrower defaults, the group's President or Secretary escalates and Innovative Metrics Digital follows up offline with the company's HR under a signed agreement, including recovery from final dues or pension when someone leaves.
- **Protect the pooled money:** contributions go into a dedicated group pool wallet. Money only leaves it when both the group President and Secretary approve, so nobody can run away with the group's savings.
- **Reduce idle money** by creating a community of village banking groups in the company (for example IT, Finance, Media) where a group with surplus funds can lend to another group that needs funds, at interest.
- **Replace spreadsheets** with one platform for contributions, shares, loans, interest, reminders and share-out.
- **Keep value with employees:** members earn interest on their own savings, so what they repay when borrowing is effectively lower than a bank loan.

> Pamo does not guarantee that nobody is ever forced to borrow, but it gives groups a practical alternative: lending surplus out to other groups.


---

# 3. Business Model

Innovative Metrics Digital supplies the platform and the HR-backed assurance. Revenue is a small percentage of the **interest** earned by each group each month, never of the principal. The proposed rate is **5%**, with a possible range of 5 to 10% to be confirmed. Because Pamo earns more when money is lent and repaid, its incentives are aligned with the members' and the company's.

## Worked example (from the transcript)

| Item | Month 1 | Month 2 |
|---|---|---|
| Group: 5 members, minimum saving K2,000 each | Pool K10,000 | Pool K20,000 (K10,000 new savings plus month 1) |
| Interest at 10% per month if the whole pool is lent | K1,000 | K2,000 |
| Pamo fee at 5% of the interest | K50 | K100 |

Revenue scales with the number of groups: ten such groups would pay 5% of the total interest of all ten. The administrator of each group still earns an income for the administrative work. The platform's value to the company is the reduction of risk and pain, which is what the company is paying for.


---

# 4. Scope

## 4.1 Operating model

These decisions shape every requirement in this document.

| Area | Decision |
|---|---|
| HR involvement | HR is not a user of the app: no login, dashboard or notifications. Innovative Metrics Digital sells the product to the company, HR reviews it, and both sign an agreement. Everything with HR is offline and administrative (contracts, signatures, correspondence). |
| Salary deductions | None are automatic. Members repay through the app. Only after a President or Secretary escalates an overdue loan does the platform admin approach HR, under the signed agreement. |
| Payments | Contributions, repayments and payouts happen online in the app through a payment aggregator (to be selected). Amounts are in kwacha. |
| Custody of money | The platform never keeps the money. Each group has a digital pool wallet with a licensed payment partner; contributions go in, loans and payouts come out. |
| Control of payouts | Every payout needs approval from two different people: the group President and the group Secretary. This prevents one person holding or running away with the money. |
| MVP | All of the above are in the first release. |

## 4.2 In scope

- Company onboarding handled by the platform admin as an offline administrative process, with a back-office console.
- Employee verification, user accounts and four roles: Platform Admin, President, Secretary, Member.
- Creation and management of village banking groups, constitutions and cycles.
- Group pool wallets, online contributions and repayments, and online payouts, with President and Secretary dual approval.
- Monthly savings, shares, loans, interest calculation and repayments, all in kwacha.
- Default escalation by the President or Secretary, and case management by the platform admin.
- Community marketplace for group-to-group lending of surplus funds.
- End-of-cycle close-out and share-out of savings and interest.
- Platform fee calculation (percentage of interest) and revenue reporting.
- Notifications, dashboards, reports, ledger reconciliation and audit logs.
- Web application on the existing Flask/SQL stack, reusing the current Replit environment and database server with new tables and a new database name.

## 4.3 Out of scope

- Any HR portal, dashboard or HR login.
- Automatic payroll or salary deductions.
- The platform holding customer money, or acting as a lender with its own capital.
- Defining and finalising the legal framework for escalation and recovery through HR (handled separately by the product owner; the system only needs to support it).
- Guaranteeing that no member is ever pushed to borrow.
- Lending to individuals or businesses outside a partner company.
- Multi-currency support; kwacha only.
- Credit bureau integration and formal credit scoring.
- Native iOS/Android apps (responsive web first).

## 4.4 Constraints

- All payments and balances are in Zambian kwacha.
- Reuse the same Replit project and database server; create new tables and rename the database to avoid extra cost.
- A company must sign an agreement with Innovative Metrics Digital and its HR department before its employees can use Pamo.
- A payment aggregator capable of group wallets, collections and disbursements must be selected and integrated.


---

# 5. Users and Roles

| Role | Description | Key abilities |
|---|---|---|
| Platform Admin | Innovative Metrics Digital back-office staff. | Onboard companies and record agreements, verify employees, handle escalation cases offline with HR, configure fee and limits, view platform revenue and risk. Cannot initiate or approve payments. |
| Group President | Elected member who oversees the group. | Co-approves every payout, escalates defaults, takes part in group decisions. Also saves and borrows like any member. |
| Group Secretary | Elected member who runs the group's administration. | Co-approves every payout, records group settings and meetings, posts and accepts marketplace offers, escalates defaults, earns an admin fee. Must be a different person from the President. |
| Member (Saver/Borrower) | Verified employee in a group. | Contribute, request loans, repay, view the pool and statements, receive share-out. May only save and never borrow, if preferred. |

> The company's HR department is deliberately not a role. It never uses the app.


---

# 6. Functional Requirements

Each requirement carries a MoSCoW priority: **Must** (needed for the first release), **Should** (important, included if possible), **Could** (nice to have). Requirement IDs are prefixed FR.

## 6.1 Company Onboarding (Offline Administration)

| ID | Requirement | Priority |
|---|---|---|
| FR-1.1 | Platform admin (back office) can register a company and record the status of its agreement with Innovative Metrics Digital and its HR department (in discussion, signed, suspended), with the signed document stored. | **Must** |
| FR-1.2 | Platform admin records the HR contact and the escalation procedure agreed with the company (contact person, channel, expected turnaround). | **Must** |
| FR-1.3 | HR staff have no login, dashboard or other role in the app. All HR interaction (review of Innovative Metrics Digital, authorisation, signatures, recovery requests) happens offline and is recorded by the platform admin. | **Must** |
| FR-1.4 | Only employees of a company with an active agreement can register on the platform. | **Must** |
| FR-1.5 | Platform admin verifies each employee (for example employee ID, work contact and proof of employment) through an administrative process before the account is activated. | **Must** |
| FR-1.6 | Bulk employee import by the platform admin from CSV/Excel. | **Should** |
| FR-1.7 | Departments per company (for example IT, Finance, Media) so groups can be organised by department. | **Should** |

## 6.2 Users, Registration and Access Control

| ID | Requirement | Priority |
|---|---|---|
| FR-2.1 | Invitation-based registration for verified employees, with phone/email login and OTP verification. | **Must** |
| FR-2.2 | Role-based access control: Platform Admin, Group President, Group Secretary, Member. | **Must** |
| FR-2.3 | Member profile with identity details (national ID/NRC, employee ID, phone number) and a registered payout account (mobile money or bank). | **Must** |
| FR-2.4 | Account suspension when an employee leaves; the platform admin flags any outstanding obligations for offline recovery (FR-7.7). | **Must** |
| FR-2.5 | Step-up authentication (OTP or PIN re-entry) for approvals, payments and changes to the payout account. | **Must** |

## 6.3 Village Banking Group Management

| ID | Requirement | Priority |
|---|---|---|
| FR-3.1 | Members can create a group within their company (name, department, description). | **Must** |
| FR-3.2 | Group settings: cycle length (months), minimum and maximum monthly saving in kwacha, interest rate per month, contribution day, maximum members. | **Must** |
| FR-3.3 | Every group must have one President and one Secretary, who are two different verified members. A group cannot be activated without both. Changing either role needs agreement of the members and is logged. | **Must** |
| FR-3.4 | Digital group constitution: every member accepts the group's terms electronically before joining. | **Must** |
| FR-3.5 | Invite/join members; only verified employees of the same company may join. | **Must** |
| FR-3.6 | Group lifecycle states: Draft, Active, Closed. | **Must** |
| FR-3.7 | Secretary remuneration: a configurable admin fee/commission for the administrative work. | **Should** |
| FR-3.8 | A member may belong to more than one group, subject to affordability limits. | **Could** |

## 6.4 Savings and Shares

| ID | Requirement | Priority |
|---|---|---|
| FR-4.1 | Members pay monthly contributions online in the app, in kwacha, within the group minimum and maximum; the money goes straight into the group pool wallet. | **Must** |
| FR-4.2 | Automatically compute each member's shares from total amount saved. | **Must** |
| FR-4.3 | Member savings statement showing contributions, shares and projected interest share. | **Must** |
| FR-4.4 | All group members can see who has contributed and the total saved each month. | **Must** |
| FR-4.5 | Contribution due-date reminders and late-contribution tracking. | **Should** |

## 6.5 Group Pool Wallet and Fund Control

| ID | Requirement | Priority |
|---|---|---|
| FR-5.1 | Each group has its own digital pool wallet (the group's digital safe) held with a licensed payment partner. Innovative Metrics Digital never holds or keeps the group's money. | **Must** |
| FR-5.2 | All contributions and repayments go into the pool wallet. No member, including the President or Secretary, can withdraw from it directly. | **Must** |
| FR-5.3 | Every outgoing payment (loan disbursement, marketplace loan, end-of-cycle payout, refund) requires approval by both the President and the Secretary, who must be two different people, before it is sent. | **Must** |
| FR-5.4 | An approval request shows the amount, recipient and purpose. Any change to the request cancels earlier approvals and requires fresh approval. | **Must** |
| FR-5.5 | A member can never approve a payment to themselves. When the President or Secretary is the borrower, an alternate approver chosen under the group rules approves instead (see open questions). | **Must** |
| FR-5.6 | Disbursements go only to the borrower's verified, registered payout account. | **Must** |
| FR-5.7 | Every member can see the live pool balance and the full history of money in and out. | **Must** |
| FR-5.8 | All members are notified when a payout is requested, approved, rejected or sent. | **Must** |
| FR-5.9 | Daily reconciliation of the platform ledger against the payment partner's records, with alerts on mismatches. | **Must** |
| FR-5.10 | Optional cooling-off delay and per-transaction limits for large payouts. | **Should** |
| FR-5.11 | Pending approvals expire automatically after a set period. | **Should** |

## 6.6 Lending Inside a Group

| ID | Requirement | Priority |
|---|---|---|
| FR-6.1 | Member can request a loan (amount and repayment period) up to the available pool balance. | **Must** |
| FR-6.2 | Loan disbursement requires President and Secretary approval as per module 5. | **Must** |
| FR-6.3 | Interest calculated monthly on the outstanding principal at the group's rate (for example 10% per month). | **Must** |
| FR-6.4 | Repayment schedule generated per loan; members repay online in the app; partial and early repayment supported. No automatic salary deductions. | **Must** |
| FR-6.5 | Pool utilisation tracking: how much of the monthly pool is lent out versus idle. | **Must** |
| FR-6.6 | Borrowing limits (for example, relative to savings and net salary). | **Should** |
| FR-6.7 | Group voting on loan requests as an additional step. | **Could** |

## 6.7 Default Escalation (HR Handled Offline)

| ID | Requirement | Priority |
|---|---|---|
| FR-7.1 | System automatically detects overdue instalments and sends reminders to the borrower. | **Must** |
| FR-7.2 | Repayments are never collected automatically from salary. Borrowers pay through the app; the HR route applies only after escalation. | **Must** |
| FR-7.3 | The President or Secretary can escalate an overdue loan, with the amount due and a reason. | **Must** |
| FR-7.4 | An escalation opens a case in the platform back office (borrower, employer, amount, loan history). The platform admin handles it offline with the company's HR under the signed agreement. | **Must** |
| FR-7.5 | Platform admin records the case status (open, with HR, partially recovered, recovered, written off) and any amount recovered. | **Must** |
| FR-7.6 | Recovered money is paid into the group pool wallet and credited to the loan in the ledger. | **Must** |
| FR-7.7 | When an employee leaves the company with outstanding obligations, the platform admin opens an exit case handled the same way. | **Must** |
| FR-7.8 | Borrower accepts, before the loan is disbursed, the terms that allow the group to escalate and Innovative Metrics Digital to pursue recovery through the employer. | **Must** |
| FR-7.9 | Full audit trail of every escalation and recovery action. | **Must** |
| FR-7.10 | Ageing report and turnaround tracking for open escalation cases. | **Should** |

## 6.8 Community Marketplace (Group-to-Group Lending)

| ID | Requirement | Priority |
|---|---|---|
| FR-8.1 | Community view of all village banking groups within a company. | **Must** |
| FR-8.2 | Secretary can advertise idle surplus funds (amount, interest rate, term). | **Must** |
| FR-8.3 | Secretary can post a borrowing request for a group that needs funds. | **Must** |
| FR-8.4 | Matching and acceptance flow producing a digital loan agreement between two groups. | **Must** |
| FR-8.5 | The lending group's President and Secretary approve release of funds; the borrowing group's President and Secretary approve acceptance of the debt. | **Must** |
| FR-8.6 | Inter-group repayments with interest; a missed payment is escalated like a member default, with the borrowing group's President and Secretary named as accountable. | **Must** |
| FR-8.7 | Automatic alert to the marketplace when a group's monthly pool has no internal borrowers. | **Should** |
| FR-8.8 | Lending across different companies (cross-company marketplace). | **Should** |
| FR-8.9 | Group reliability rating based on repayment history. | **Could** |

## 6.9 Cycle Close-out and Share-out

| ID | Requirement | Priority |
|---|---|---|
| FR-9.1 | At cycle end, return each member's original savings in full. | **Must** |
| FR-9.2 | Distribute interest earned to members in proportion to their shares. | **Must** |
| FR-9.3 | Generate a close-out statement per member and per group. | **Must** |
| FR-9.4 | Payouts to members' accounts require President and Secretary approval as per module 5. | **Must** |
| FR-9.5 | Start a new cycle with the same members and settings (rollover). | **Should** |

## 6.10 Platform Fees

| ID | Requirement | Priority |
|---|---|---|
| FR-10.1 | Platform fee is a configurable percentage of interest earned per group per month (default 5%, expected range 5-10%). | **Must** |
| FR-10.2 | Fee is charged on interest only, never on principal or savings. | **Must** |
| FR-10.3 | Fee is taken from the interest portion of repayments and settled to Innovative Metrics Digital through the payment partner (mechanism to be confirmed). | **Must** |
| FR-10.4 | Platform revenue dashboard (fees by company, group and month). | **Must** |
| FR-10.5 | Different fee percentages per company or group. | **Should** |

## 6.11 Payments and Ledger (kwacha)

| ID | Requirement | Priority |
|---|---|---|
| FR-11.1 | All amounts stored, calculated and displayed in Zambian kwacha (ZMW, shown as K). | **Must** |
| FR-11.2 | Online collection of contributions and repayments through a payment aggregator (mobile money and other supported channels). | **Must** |
| FR-11.3 | Online disbursement to members' payout accounts after dual approval. | **Must** |
| FR-11.4 | Double-entry ledger recording every contribution, loan, repayment, fee, recovery and payout. | **Must** |
| FR-11.5 | Reliable handling of payment notifications (webhooks): no duplicates, pending and failed payments tracked, safe retries. | **Must** |
| FR-11.6 | Digital receipts for every transaction. | **Must** |
| FR-11.7 | Manual payment recording by the platform admin for exceptional cases, with evidence and audit trail. | **Should** |
| FR-11.8 | In-app wallet balance per member. | **Could** |

## 6.12 Notifications

| ID | Requirement | Priority |
|---|---|---|
| FR-12.1 | In-app notifications for contributions, approvals, repayments, escalations and marketplace activity. | **Must** |
| FR-12.2 | SMS and email reminders for due dates and approvals. | **Should** |
| FR-12.3 | Mobile push notifications and WhatsApp messaging. | **Could** |

## 6.13 Dashboards and Reporting

| ID | Requirement | Priority |
|---|---|---|
| FR-13.1 | Member dashboard: savings, shares, active loans, interest earned and paid. | **Must** |
| FR-13.2 | Group dashboard: pool balance, amount lent, repayments due, pending approvals, defaults. | **Must** |
| FR-13.3 | Platform admin dashboard: companies, groups, volumes, fee revenue, default and escalation rates. | **Must** |
| FR-13.4 | Export of statements and reports to PDF and Excel. | **Should** |
| FR-13.5 | Analytics and member credit scoring. | **Could** |

## 6.14 Back Office and Audit

| ID | Requirement | Priority |
|---|---|---|
| FR-14.1 | Back-office console for the platform admin: companies and agreements, employee verification, escalation cases. | **Must** |
| FR-14.2 | Immutable audit log of sensitive actions (approvals, rate changes, role changes, escalations, recoveries). | **Must** |
| FR-14.3 | Platform admins cannot initiate or approve any movement of group funds. | **Must** |
| FR-14.4 | Platform-level settings for interest and fee limits. | **Should** |
| FR-14.5 | Dispute logging and resolution tracking. | **Could** |


---

# 7. Non-Functional Requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-1 | **Fund safety** | The platform never holds group money; funds sit in pool wallets with a licensed payment partner. No single person can move group funds: two different officers must approve every payout. |
| NFR-2 | **Security** | Encrypted data in transit (HTTPS/TLS) and at rest; hashed passwords; OTP step-up for sensitive actions; rate limiting; protection against common web attacks (OWASP Top 10); signed and verified payment webhooks. |
| NFR-3 | **Data privacy** | Personal data collected only as needed and visible only to authorised roles, in line with Zambian data protection law. Members see only their own data and their own group's data. |
| NFR-4 | **Data integrity** | Money stored as exact decimals, never floating point; transactions atomic; ledger entries never edited or deleted (corrections are reversing entries); idempotent payment processing. |
| NFR-5 | **Transparency** | Every member can see their group's pool balance, approvals and payment history in near real time. |
| NFR-6 | **Separation of duties** | Platform admins manage companies, verification and escalations but cannot initiate or approve payments. Approvers cannot approve their own payments. |
| NFR-7 | **Multi-tenancy** | Strict data separation between companies; one company's members never see another company's records. |
| NFR-8 | **Auditability** | Every financial and administrative action logged with user, timestamp and before/after values, retained for a defined period. |
| NFR-9 | **Integration resilience** | Payment partner outages must not lose or duplicate transactions; pending payments are re-checked automatically and daily reconciliation catches differences. |
| NFR-10 | **Performance** | Typical page loads under 3 seconds on a mobile connection; interest and share calculations for a group complete within seconds. |
| NFR-11 | **Availability and reliability** | Target 99% uptime, higher around contribution and repayment deadlines; automated daily backups with tested restore. |
| NFR-12 | **Scalability** | Design to grow from a pilot with one company to many companies and thousands of users without re-architecture. |
| NFR-13 | **Usability** | Mobile-first, responsive web interface; simple enough for non-technical staff; low-bandwidth friendly; English first, with room for local languages. |
| NFR-14 | **Compatibility** | Works on current Chrome, Safari, Edge and Firefox, and on mid-range Android phones. |
| NFR-15 | **Compliance and legal** | Adaptable to Zambian rules on payments, fund custody, lending, interest and data protection, which the product owner will resolve separately. Rules such as interest caps and consent wording must be configurable rather than hard-coded. |
| NFR-16 | **Maintainability** | Modular Flask codebase; documented code and database schema; automated tests for all financial calculations and approval rules. |
| NFR-17 | **Cost efficiency** | Runs on the existing Replit environment and shared database server, using new tables and a renamed database to keep hosting costs low. |
| NFR-18 | **Localisation** | Kwacha currency formatting, Zambian phone number formats, and local date/time (CAT). |


---

# 8. MoSCoW Prioritisation

The table lists the requirement IDs by priority for each module. The first release (MVP) contains every **Must**. As requested by the product owner, this includes the offline HR escalation process, the group pool wallet, President and Secretary dual approval and online payments. **Should** items follow once the core is stable; **Could** items are future enhancements.

| Module | Must have | Should have | Could have |
|---|---|---|---|
| **1. Company Onboarding (Offline Administration)** | 1.1, 1.2, 1.3, 1.4, 1.5 | 1.6, 1.7 | - |
| **2. Users, Registration and Access Control** | 2.1, 2.2, 2.3, 2.4, 2.5 | - | - |
| **3. Village Banking Group Management** | 3.1, 3.2, 3.3, 3.4, 3.5, 3.6 | 3.7 | 3.8 |
| **4. Savings and Shares** | 4.1, 4.2, 4.3, 4.4 | 4.5 | - |
| **5. Group Pool Wallet and Fund Control** | 5.1, 5.2, 5.3, 5.4, 5.5, 5.6, 5.7, 5.8, 5.9 | 5.10, 5.11 | - |
| **6. Lending Inside a Group** | 6.1, 6.2, 6.3, 6.4, 6.5 | 6.6 | 6.7 |
| **7. Default Escalation (HR Handled Offline)** | 7.1, 7.2, 7.3, 7.4, 7.5, 7.6, 7.7, 7.8, 7.9 | 7.10 | - |
| **8. Community Marketplace (Group-to-Group Lending)** | 8.1, 8.2, 8.3, 8.4, 8.5, 8.6 | 8.7, 8.8 | 8.9 |
| **9. Cycle Close-out and Share-out** | 9.1, 9.2, 9.3, 9.4 | 9.5 | - |
| **10. Platform Fees** | 10.1, 10.2, 10.3, 10.4 | 10.5 | - |
| **11. Payments and Ledger (kwacha)** | 11.1, 11.2, 11.3, 11.4, 11.5, 11.6 | 11.7 | 11.8 |
| **12. Notifications** | 12.1 | 12.2 | 12.3 |
| **13. Dashboards and Reporting** | 13.1, 13.2, 13.3 | 13.4 | 13.5 |
| **14. Back Office and Audit** | 14.1, 14.2, 14.3 | 14.4 | 14.5 |

Totals: **70 Must**, **16 Should**, **7 Could** functional requirements. All non-functional requirements apply to the first release unless the team agrees otherwise.

## Suggested release view

- **Release 1 (MVP):** every Must. Company and verification back office, groups with President and Secretary, pool wallets and online payments, dual approval, shares, in-group loans, escalation of defaults, community marketplace, share-out, platform fee, dashboards, ledger, reconciliation and audit.
- **Release 2:** Should items such as cross-company lending, SMS/email reminders, exports, rollover, borrowing limits, payout delays and limits, manual payment recording, bulk employee import.
- **Release 3:** Could items such as member wallets, push/WhatsApp notifications, analytics, reliability ratings, group voting.

> Note: the marketplace (FR-8.1 to 8.6) is a Must because it addresses the idle-money and forced-borrowing problem, one of the two pain points Pamo exists to solve. If the team needs a smaller first release, it is the first candidate to move to Release 2.


---

# 9. Assumptions, Risks and Open Questions

## 9.1 Assumptions

- Interest on savings is shared in proportion to each member's shares (amount saved). The transcript wording on this point was unclear, so this standard model is assumed and should be confirmed.
- Each group sets its own monthly interest rate, and loans accrue interest monthly on the outstanding principal.
- The selected payment aggregator can provide a separate wallet or virtual account per group, collections, disbursements, payment notifications and split settlement of the platform fee. If it cannot, an alternative holding structure is needed.
- The agreement signed with each company's HR allows Innovative Metrics Digital to request recovery of defaulted amounts after escalation. The legal framework is resolved separately by the product owner.
- Employee verification is done by the platform admin offline, without HR using the app.
- The President and Secretary are always two different members.

## 9.2 Risks

- **Collusion:** a President and Secretary could approve a fraudulent payout together. Mitigations: payouts only to the borrower's verified account, all members see and are notified of every payout, loan limits, optional cooling-off delay, anomaly alerts.
- **Payment partner:** choice, fees, capabilities and uptime of the aggregator affect the whole design. Mitigation: early selection, an adapter layer, reconciliation.
- **Regulatory:** holding pooled funds, lending, interest rates (some groups mention 10-30% per month) and platform status may be regulated. Mitigation: legal review before launch; configurable rules; non-custodial design.
- **Offline recovery:** escalations depend on HR responding and on the enforceability of the agreement. Mitigation: agreed turnaround times in the contract, case tracking and ageing reports.
- **Manual verification workload:** verifying employees offline may not scale. Mitigation: bulk import and a simple verification checklist in the back office.
- **Financial accuracy:** errors in interest or share calculations destroy trust. Mitigation: ledger-based design and automated tests.

## 9.3 Open questions for the product owner

- Which payment aggregator will be used, and does it offer a wallet per group?
- How is the platform fee collected: split from each repayment, or invoiced and paid from the pool?
- When the President or Secretary is the borrower, who approves instead (for example a deputy or any other member elected by the group)?
- What if the President or Secretary is unavailable for a long time? Is there a deputy or a time limit?
- Final platform fee: 5% or up to 10% of interest, and fixed or negotiable per company?
- Maximum loan size relative to savings and salary?
- Can groups lend across companies at launch?
- How is the Secretary remunerated, and by what percentage?
- Which company will be the pilot (the transcript mentions FQM as an example target)?

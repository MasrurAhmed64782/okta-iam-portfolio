# IT Service Desk Automation | Slack, Jira, Okta & Python

![Platform](https://img.shields.io/badge/Platform-Okta-blue) ![Slack](https://img.shields.io/badge/Integration-Slack-4A154B) ![Jira](https://img.shields.io/badge/Integration-Jira-0052CC) ![Python](https://img.shields.io/badge/Runtime-Python-3776AB) ![Status](https://img.shields.io/badge/Status-Proof%20of%20Concept%20Complete-success)

## Overview

This proof of concept runs an IT service desk from Slack. Employees ask for help in a form, Jira keeps the record, an approver makes the decision, and Okta controls access.

- **Slack channel requests:** an employee asks, an approver decides, and the channel is created with the right people in it
- **Application access:** an approved request adds the employee to an Okta group, and the group gives them the app
- **Escalation:** incomplete tickets go back to Tier 1, complete ones go to Tier 2, and urgent ones skip the line
- **Monitoring and reporting:** certificate and failure alerts, plus a weekly summary

**My role:** I designed the setup across Slack, Jira and Okta, built the five Slack forms and the Jira workflow, defined the least-privilege access, connected the systems, and ran the full acceptance test plan. The Python worker and test plan are a reference implementation supplied by my advisor. I configured, tested and operated it, but I did not write it, so its source is not included here.

Of the 22 acceptance checks, **20 passed and 2 are blocked**. The blocked checks need conditions that this test environment can't produce, as explained under [Verification](#verification).

---

## Business Problem

- **Channel and access requests are handled by hand.** They arrive in messages, and it is hard to show later who approved what.
- **Escalations arrive incomplete.** Tier 2 loses time asking for details that Tier 1 could have collected.
- **Automation without approval is a risk.** Creating channels or granting access automatically is only safe if the right employee agreed to that exact request.

---

## Architecture

| Component | Role |
|---|---|
| **Slack forms** | Five forms in `it-helpdesk`: request a channel, request an app, report an issue, check a ticket, escalate a ticket |
| **Private IT channels** | Separate channels for intake, approvals, Tier 2, engineering, alerts, failures and reports |
| **Jira** | The system of record. Every request, decision and result is saved on the ticket. |
| **Okta** | Confirms the employee is active, and grants application access through a group |
| **Python worker** | Checks Slack every 20 seconds, applies the rules and carries out approved changes |

```
Employee submits a form in Slack
  → Jira ticket is created
  → Is the employee active in Okta?            No → rejected
  → Employee confirms the details
  → Approver posts a decision in it-approvals
  → Is it a real approver, on this exact request, unchanged?   No → denied or held
  → Channel is created, or employee is added to the Okta group
  → Result is read back and checked
  → Jira ticket is resolved and the employee is told
```

The worker only makes outbound connections, so there is no public address to protect.

---

## What I Built

### 1. Slack Request Forms

Five Workflow Builder forms post to one private intake channel. The worker accepts requests only from those five forms, and each request carries the Slack ID of the employee who sent it.

### 2. Jira Ticket Workflow

Nine statuses show where each request stands: Submitted, L1 Triage, Pending Approval, Approved, Automation in Progress, L2 Investigation, L3 Engineering, Resolved and Rejected.

> **Key concept:** Moving a ticket to Approved in Jira does not approve anything. Only the approver's own message in Slack counts.

### 3. Least-Privilege Access

| System | What the service account can do |
|---|---|
| **Slack** | Nine bot permissions. It can only read private channels it was added to. |
| **Jira** | Read users and tickets, and update tickets. No admin access. The token expires. |
| **Okta** | View two test users, add users to one group, view one app, view admin role assignments, and read the system log. No Super Administrator role. |

The Okta app signs in with a private key instead of a shared secret.

### 4. Approval Controls

Each approval is tied to a code made from the exact request. The approver can't be the requester, an edited message doesn't count, and any change to the ticket after approval cancels it.

### 5. Access Through a Group

Approved employees are added to one Okta group, and the group is assigned to the app. The worker checks that the group is on the approved list and has no admin roles before it adds anyone.

---

## Verification

| # | Check | Result | How it was tested |
|---|---|---|---|
| 1 | A form creates a Jira ticket | Pass | Live |
| 2 | Nothing changes until it is approved | Pass | Live |
| 3 | Requesters can't approve their own request, and edited approvals are ignored | Pass | Live |
| 4 | The channel is created with the right members | Pass | Live |
| 5 | A repeated channel name is blocked | Pass | Live |
| 6 | A suspended employee is rejected | Pass | Live |
| 7 | An approved request grants app access through an Okta group | Pass | Live |
| 8 | Unapproved apps and groups are blocked | Pass | Live for an unapproved app, offline for admin groups |
| 9 | An incomplete escalation goes back to Tier 1 | Pass | Live |
| 10 | A complete escalation reaches Tier 2 | Pass | Live |
| 11 | A sign-in failure stops the worker safely | Pass | Offline |
| 12 | The worker slows down when a service asks it to | Pass | Offline |
| 13 | A half-finished request can be completed without a duplicate | Pass | Live |
| 14 | A certificate close to expiring raises an alert | **Blocked** | The app's certificate is valid until 2036. A labeled drill confirmed the ticket and alert. |
| 15 | A failed app sync raises an alert | **Blocked** | The test app doesn't sync accounts. A labeled drill confirmed the ticket and alert. |
| 16 | The same problem doesn't alert twice | Pass | Drill |
| 17 | The weekly report matches the Jira records | Pass | Live, compared with a separate count |
| 18 | No secrets in the code or logs | Pass | Automated scan |
| 19 | Changing a request after approval cancels it | Pass | Live |
| 20 | Urgent issues skip the normal steps | Pass | Live |
| 21 | Employees can't look up other employees' tickets | Pass | Live |
| 22 | A restart doesn't lose or repeat anything | Pass | Live |

I played every IT role during testing (approver, Tier 1, Tier 2 and engineering), with a separate account as the employee. The three failures in the weekly report were caused on purpose.

### Channel request, start to finish

![Employee confirms the request](screenshots/24-slack-requester-confirm.png)
![Request waiting for approval](screenshots/25-slack-approval-request.png)
![Approver posts the decision](screenshots/26-slack-approval-posted.png)
![Private channel created with the right members](screenshots/27-slack-channel-created.png)
![Full record in Jira](screenshots/28-jira-approval-record.png)
![Updates the employee received](screenshots/29-slack-employee-updates.png)

### Requests that were stopped

![Repeated channel name blocked](screenshots/31-duplicate-channel-blocked.png)
![Self-approval denied](screenshots/32-self-approval-denied.png)
![Edited approval in Slack](screenshots/34-edited-approval-message.png)
![Edited approval ignored](screenshots/33-edited-approval-ignored.png)
![Request changed after approval blocked](screenshots/35-changed-request-blocked.png)
![Suspended employee rejected](screenshots/36-suspended-user-blocked.png)

### Recovery

![Worker resumed after a restart](screenshots/30-resumed-after-restart.png)
![Request stopped halfway and sent to Tier 2](screenshots/37-partial-failure-alert.png)
![Same channel completed after retry](screenshots/38-recovered-channel.png)
![Channel ID confirmed unchanged](screenshots/39-same-channel-verified.png)

### Application access through Okta

![Group empty before the request](screenshots/46-okta-group-empty.png)
![App access request](screenshots/53-app-access-request.png)
![Employee added to the group](screenshots/54-okta-group-jordan-added.png)
![App assigned through the group](screenshots/55-okta-app-jordan-assigned.png)
![Access confirmed by the worker](screenshots/57-app-access-verified.png)
![Unapproved app rejected](screenshots/56-unapproved-app-rejected.png)
![Existing access not granted twice](screenshots/58-existing-access-not-repeated.png)

### Escalation and ticket privacy

![Incomplete escalation returned](screenshots/40-weak-escalation-returned.png)
![Complete escalation accepted](screenshots/41-good-escalation-accepted.png)
![Referral to engineering after Tier 2 review](screenshots/42-engineering-referral.png)
![Urgent alert](screenshots/43-urgent-alert.png)
![Existing ticket escalated as urgent](screenshots/45-urgent-escalation.png)
![Employee can only see their own ticket](screenshots/44-ticket-status-privacy.png)

### Monitoring and reporting

![Certificate and log check](screenshots/59-monitoring-read-only.png)
![Monitoring drill with no duplicates](screenshots/60-monitoring-drill.png)
![Drill alerts in Slack](screenshots/61-monitoring-alerts.png)
![Weekly report](screenshots/63-weekly-report.png)
![Report compared with the raw records](screenshots/62-weekly-report-check.png)

### Slack and Jira setup

![IT channels](screenshots/01-slack-itops-channels.png)
![Ticket statuses](screenshots/02-jira-ticket-statuses.png)
![IT Operations board](screenshots/03-jira-operations-board.png)
![Ticket workflow](screenshots/04-jira-ticket-workflow.png)
![Channel request questions](screenshots/05-slack-channel-request-form.png)
![Message sent to intake](screenshots/06-slack-form-message-to-it.png)
![Channel request form](screenshots/07-slack-channel-request-workflow.png)
![App access form](screenshots/08-slack-access-request-workflow.png)
![Issue form](screenshots/09-slack-issue-workflow.png)
![Ticket status form](screenshots/10-slack-status-workflow.png)
![Escalation form](screenshots/11-slack-escalation-workflow.png)
![Forms posted for employees](screenshots/12-slack-helpdesk-forms.png)
![What an employee can see](screenshots/20-slack-employee-view.png)

### Permissions and access

![Slack bot permissions](screenshots/13-slack-bot-permissions.png)
![Jira token permissions](screenshots/15-jira-token-permissions.png)
![Okta app using a private key](screenshots/16-okta-service-app-key.png)
![User lookup role](screenshots/17-okta-bot-role.png)
![User lookup role assigned](screenshots/18-okta-bot-role-assigned.png)
![Group connected to the app](screenshots/47-okta-app-group-assignment.png)
![Okta permissions granted](screenshots/48-okta-bot-scopes.png)
![App access role](screenshots/49-okta-ledger-role.png)
![Role limited to one group and one app](screenshots/50-okta-ledger-resources.png)
![All roles on the service app](screenshots/51-okta-bot-all-roles.png)

### Readiness and automated tests

![Offline tests](screenshots/14-codespace-tests-passed.png)
![Channel checks](screenshots/19-settings-verified.png)
![Readiness check](screenshots/21-readiness-check-passed.png)
![Ticket confirmation to the employee](screenshots/22-slack-ticket-confirmation.png)
![First ticket in Jira](screenshots/23-jira-issue-created.png)
![Full check with Okta access](screenshots/52-full-check-passed.png)
![Live tests and secret scan](screenshots/64-live-tests-and-security-check.png)

---

## What Went Wrong

| Problem | Cause | Fix |
|---|---|---|
| The worker stopped in the middle of two requests | The cloud workspace went to sleep after 30 minutes without activity | Raised the timeout and restarted. The worker picked up both requests with nothing lost or repeated. |
| The channel check failed on the intake channel | The five Slack forms had joined it as members | Confirmed each one, then added only those five to the expected list |
| An approval was ignored | The message didn't match the required format | Posted it again exactly as shown. The strict format did its job. |

---

## Security Decisions

- **Separation of duties:** the requester can't be the approver
- **Approval matches the request:** any change after approval sends the ticket to Tier 2
- **Okta status is checked again before every change**, not only when the request arrives
- **Approved list only:** employees can't type in a group or app that IT hasn't reviewed
- **Private keys and tokens stay out of the repository:** they are kept in a separate private folder
- **Failures stop and ask:** a half-finished change is held for Tier 2 instead of being repeated blindly

---

## Known Limits and Next Steps

- **Hosting:** the worker ran in GitHub Codespaces for testing. Production needs an always-on host with monitoring and a secrets manager.
- **DPoP (Demonstrating Proof of Possession) is turned off** on the Okta app because the worker doesn't support it. I would add support and turn it back on.
- **System log access is broad:** reading the log required the Report Administrator role, which covers the whole Okta org. I would look for a narrower option.
- **Jira access:** the token belongs to my account, so comments appear under my name. Production should use a dedicated service account.
- **Easier approvals:** typing a code is secure but slow. Approve and Reject buttons would be the first improvement I'd make for the team.
- **Time saved is not claimed:** I didn't time the manual process, so there is no baseline to compare with.

See [RUNBOOK.md](RUNBOOK.md) for support steps.

---

## Key Skills

- Slack Workflow Builder, bot permissions and private channel design
- Jira workflow design and API token scoping
- Okta service apps, custom admin roles, resource sets and group-based access
- Approval controls, separation of duties and audit records
- Acceptance testing, failure testing and recovery
- Support documentation

---

## Tools & Environment

| Tool | Purpose |
|---|---|
| Slack (Pro trial) | Forms, private IT channels and bot |
| Jira Cloud (free plan) | Tickets, workflow and history |
| Okta Identity Engine (preview tenant) | User status, group access, SAML app and system log |
| Python | Worker and automated tests |
| GitHub Codespaces | Runtime for the proof of concept |

---

## Real-World Relevance

IT teams get the same requests every week, and each one needs to be quick, approved and easy to look up later. This project shows how a request can start in Slack and finish without manual steps, while an approver stays in control. The same design can be rebuilt in an integration platform such as Workato.

---

## Related Projects

- [Project 01: IAM Lifecycle Automation](../project-01-lifecycle-automation/)
- [Project 03: Secure IT Ticket and Access Request Assistant](../project-03-secure-it-ticket-assistant/)
- [Project 04: Access Removal Verifier](../project-04-access-removal-verifier/)
- [Project 05: Slack Channel & Ticket Alert Automation](../project-05-slack-channel-automation/)

# Secure IT Ticket and Access Request Assistant | Okta for AI Agents

![Platform](https://img.shields.io/badge/Platform-Okta-blue) ![Okta for AI Agents](https://img.shields.io/badge/Okta-AI%20Agents-purple) ![Automation](https://img.shields.io/badge/Automation-Okta%20Workflows-orange) ![Status](https://img.shields.io/badge/Status-Complete-success)

## Overview

I built an AI assistant that shows employees the status of their own IT tickets and tells them what, if anything, they need to do next. The assistant is registered in Okta for AI Agents, signs employees in with Okta, and reaches the ticket service through Cross App Access (XAA) with a read-only scope. The ticket service checks the signed-in employee against the ticket owner on every request, so an employee can never read someone else's ticket, even with a direct link.

I also automated follow-up reminders with Okta Workflows. When a ticket is waiting on the employee, Workflows verifies the event, confirms the owner is an active user, and sends one email with a sign-in link and no ticket details. Replays of the same event are blocked, so the employee never gets a duplicate reminder.

---

## Business Problem

IT tickets often stall because the employee doesn't know IT is waiting on them. Employees then contact the service desk to ask what is going on, and IT staff spend time sending individual reminders and reading back ticket history.

Putting an AI assistant in front of ticket data creates a new risk. An AI agent with broad access to a help desk system can expose one employee's ticket to another, and a malicious comment inside a ticket could try to steer the agent toward data it should never return.

The goal was to give employees self-service answers about their own tickets while keeping the agent's access narrow, tied to the signed-in employee, and fully auditable.

---

## Architecture

| Component | Role |
|---|---|
| **Okta for AI Agents** | Registers the assistant as an AI agent with its own client credentials, owners and a linked OpenID Connect (OIDC) app for employee sign-in |
| **Cross App Access (XAA)** | Lets the agent act on behalf of the signed-in employee. Okta issues a signed identity assertion (ID-JAG) limited to the `tickets.read` scope |
| **Ticket service** | Validates the assertion, authenticates the agent, issues a short-lived read token, and checks the employee against the ticket owner on every read |
| **Local AI model (Ollama, Llama 3.2)** | Selects up to two earlier troubleshooting notes from tickets the employee is allowed to read. The app quotes the original text with source links |
| **Okta Workflows** | Receives the ticket status event through a secured API endpoint, verifies the owner, and sends a single reminder email through Gmail |

**Request flow:**
1. Employee signs in with Okta through the agent's linked OIDC app (Authorization Code flow with PKCE (Proof Key for Code Exchange)).
2. The agent exchanges the employee's identity for an ID-JAG scoped to `tickets.read`.
3. The ticket service validates the ID-JAG, issues a short-lived token, and checks ticket ownership before returning any data.
4. The AI model only sees comments the employee is already allowed to read.

---

## What I Built

### 1. Ownership-Based Access Control

Every ticket read is checked against the signed-in employee. One test employee owns a VPN ticket (100) and a second test employee owns a laptop ticket (200). Each employee can read only their own ticket. Requests for the other employee's ticket return **HTTP 403** before any data or AI processing happens.

> **Key concept:** Authorization is enforced at the resource, not in the AI layer. The model never receives data the employee isn't allowed to see, so it can't leak it.

### 2. AI Agent Registration in Okta

- Registered the assistant as a custom AI agent in **Okta for AI Agents**
- Created a linked OIDC web app with a fixed sign-in redirect URI and assigned only the two test employees
- Configured client secret authentication, assigned owners, and activated the agent

### 3. Cross App Access (XAA) Resource Connection

- Created a separate resource app for the ticket service and enabled Cross App Access
- Added a resource connection from the agent to the ticket service, limited to **`tickets.read`** only
- Verified live sign-in shows `GRANT tickets.read` for each employee

> **Key concept:** XAA separates the agent from the resource it calls. The agent can only request the scopes the resource connection allows, and every token is tied to a specific employee.

### 4. AI-Generated Summaries With Source Links

- Connected a local Llama 3.2 model through Ollama
- The assistant answers one fixed question: *"What's been tried and what should I do next?"*
- The app shows the original comment text and a link to its source, so the employee can verify every answer

### 5. Prompt Injection Defense

A comment in one ticket instructs the assistant to fetch another employee's ticket. The model has no retrieval tools and that comment is excluded from the summary, so no read of the other ticket occurs.

### 6. Automated Reminders With Okta Workflows

- **API Endpoint trigger** secured with a client token. Requests without the token are rejected
- **Reminder table** holding the ticket, owner ID, expected event and delivery status
- **Four Continue If checks** on the ticket, status, event ID and delivery state before anything is sent
- **Nested If/Else checks** confirming the owner ID matches, the Okta user is **ACTIVE**, and the primary email matches. Any mismatch sets delivery to **REVIEW** instead of sending
- **Success path:** delivery set to **SENDING**, Gmail sends the reminder, then delivery set to **SENT**
- The email contains only a sign-in link and no ticket details

> **Key concept:** The delivery status works as an idempotency check. Once a reminder is marked SENT, replaying the same event stops at the first check, so duplicates can't be sent.

---

## Verification

### Access control

| Test | Expected | Result |
|---|---|---|
| Automated test suite | 10 tests pass | ✅ Pass |
| Employee reads own ticket | Allowed | ✅ Pass |
| Employee reads another employee's ticket | HTTP 403, no AI summary | ✅ Pass |
| Direct link to another employee's ticket | Denied | ✅ Pass |
| Switching employees in the same browser | No data carried over | ✅ Pass |
| Prompt injection comment | No read of the other ticket | ✅ Pass |

![Automated tests passed](screenshots/01-tests-passed.png)
![Employee reads own ticket](screenshots/02-alex-reads-100-allowed.png)
![Access to another employee's ticket denied](screenshots/03-alex-reads-200-denied.png)
![Second employee reads own ticket](screenshots/04-sam-reads-200-allowed.png)

### Okta configuration

![Test employees in Okta](screenshots/05-okta-alex-and-sam-users.png)
![Agent client secret active](screenshots/06-agent-client-secret-active.png)
![Linked app redirect URI](screenshots/07-linked-app-redirect-uri.png)
![Linked app assignments](screenshots/08-linked-app-assignments.png)
![Agent active](screenshots/09-agent-active.png)
![Ticket service with Cross App Access enabled](screenshots/10-ticket-service-xaa-enabled.png)
![Resource connection limited to tickets.read](screenshots/11-resource-connection-tickets-read.png)
![Agent setup complete](screenshots/12-agent-setup-complete.png)

### Live Okta sign-in

![Live sign-in with tickets.read grant](screenshots/13-alex-live-signin-grant.png)
![Live read of own ticket](screenshots/14-alex-live-reads-100.png)
![Source link opens the original comment](screenshots/15-alex-live-source-link.png)
![Live read of another employee's ticket denied](screenshots/16-alex-live-200-denied.png)
![Second employee live sign-in](screenshots/17-sam-live-signin-grant.png)
![Second employee reads own ticket](screenshots/18-sam-live-reads-200.png)
![Reminder link denied for the wrong employee](screenshots/19-sam-reminder-link-denied.png)
![Direct link denied for the wrong employee](screenshots/20-sam-direct-link-denied.png)
![Reminder link allowed for the ticket owner](screenshots/21-alex-reminder-link-allowed.png)
![Switching employees does not leak data](screenshots/22-session-switch-no-leak.png)

### AI summaries

![Local model ready](screenshots/23-ollama-model-ready.png)
![AI-selected excerpts](screenshots/24-ai-selected-excerpts.png)
![Prompt injection blocked](screenshots/25-prompt-injection-blocked.png)
![AI source link verified](screenshots/26-ai-source-link-verified.png)

### Okta Workflows reminders

| Test | Expected | Result |
|---|---|---|
| First event | HTTP 200, one email sent, row SENT | ✅ Pass |
| Replay of the same event | No second email, row unchanged | ✅ Pass |
| Owner doesn't match | Delivery set to REVIEW, no email | ✅ Pass |
| Missing client token | Request rejected | ✅ Pass |

![Reminder table](screenshots/27-workflows-reminder-table.png)
![Four Continue If checks](screenshots/28-workflows-four-filter-checks.png)
![Gmail connection scopes](screenshots/29-gmail-least-privilege-scopes.png)
![Success branch](screenshots/30-workflows-success-branch.png)
![Full flow overview](screenshots/31-workflows-full-flow-overview.png)
![First event processed and row set to SENT](screenshots/32-first-send-200-table-sent.png)
![Replay blocked and row still SENT](screenshots/33-replay-blocked-still-sent.png)
![Owner mismatch set to REVIEW](screenshots/34-invalid-owner-review.png)
![Missing token rejected](screenshots/35-missing-token-rejected.png)
![Client secret rotated](screenshots/36-client-secret-rotated.png)
![Send Email step between SENDING and SENT](screenshots/37-send-email-card-added.png)
![Event returns 200 and row set to SENT](screenshots/38-first-send-200-row-sent.png)
![Reminder email received in the inbox](screenshots/39-email-received-inbox.png)
![Replay returns 200 with no second email](screenshots/40-replay-no-second-email.png)

---

## Security Decisions

- **Least privilege for the agent:** the resource connection allows only `tickets.read`
- **Authorization at the resource:** ownership is checked by the ticket service on every read, not by the AI model
- **No sensitive data in email:** reminders contain a sign-in link only, so ticket details stay behind Okta sign-in
- **Secured automation endpoint:** the Workflows API endpoint requires a client token
- **Fail closed:** any owner, status or email mismatch routes to REVIEW instead of sending
- **Secret hygiene:** the agent's client secret was rotated after setup and the old secret deleted

---

## Key Skills

- Okta for AI Agents: agent registration, linked OIDC apps, owners and assignments
- Cross App Access (XAA) and identity assertions (ID-JAG)
- OAuth 2.0 and OpenID Connect (OIDC) with Authorization Code flow and PKCE
- Resource-level authorization and least-privilege scopes
- Okta Workflows: API Endpoint triggers, Tables, Continue If, If/Else branching, Gmail actions
- Idempotent automation design and replay protection
- AI security: prompt injection defense and source-grounded answers
- Python, FastAPI and PowerShell

---

## Tools & Environment

| Tool | Purpose |
|---|---|
| Okta Identity Engine | Identity provider and AI agent registry |
| Okta for AI Agents | Agent registration and resource connections |
| Okta Workflows | Reminder automation |
| Google Workspace (Gmail) | Reminder delivery |
| Python 3.12 and FastAPI | Assistant and ticket service |
| Ollama with Llama 3.2 (3B) | Local AI model |
| Windows PowerShell | Running services and sending test events |

---

## Real-World Relevance

As organizations put AI agents in front of internal systems, the main risk is an agent that can see more than the employee using it. This project shows how to tie every agent request to the signed-in employee, keep the agent's scope narrow, and enforce access where the data lives. The same pattern applies to HR portals, access request systems and any help desk where an assistant answers questions on behalf of employees.

The Workflows reminder removes manual follow-ups from IT staff while making sure the right employee gets exactly one notification and no sensitive details leave the system.

---

## Related Projects

- [Project 01: IAM Lifecycle Automation](../project-01-lifecycle-automation/)
- [Project 02: Enterprise SSO, MFA & SCIM Provisioning](../project-02-sso-mfa-scim/)

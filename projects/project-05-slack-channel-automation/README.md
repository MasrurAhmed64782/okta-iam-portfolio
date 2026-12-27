# Slack Channel & Ticket Alert Automation | Okta Workflows, Jira, Python & Slack

![Platform](https://img.shields.io/badge/Platform-Okta-blue) ![Automation](https://img.shields.io/badge/Automation-Okta%20Workflows-orange) ![Slack](https://img.shields.io/badge/Integration-Slack-4A154B) ![Jira](https://img.shields.io/badge/Integration-Jira-0052CC) ![Python](https://img.shields.io/badge/Code-Python-3776AB) ![Status](https://img.shields.io/badge/Status-Proof%20of%20Concept%20Complete-success)

## Overview

This proof of concept puts the right people in the right Slack channel, then sends that channel only the tickets that need attention now.

- **Channel access:** two Okta Workflows add and remove employees from Slack channels based on Okta group membership. A missing channel is created automatically.
- **Urgent ticket alerts:** when a High or Highest priority ticket is created in Jira, a Python service posts it to the `it-support` channel. Lower priority tickets stay in Jira.
- **Request form:** employees report an urgent issue from a form in Slack, built with Slack Workflow Builder. The form creates the Jira ticket, and the alert follows.

I tested each part from end to end, including what happens when something goes wrong.

---

## Business Problem

**Channel access is manual.** An admin creates the channel, finds the right employees and adds them one at a time. New hires wait, channel names drift, and employees keep access after they change teams.

**Urgent tickets are easy to miss.** A ticket sits in the queue until a technician opens Jira. Sending every ticket to Slack doesn't fix that, because a busy channel gets ignored.

This project assumes that Okta groups already show who belongs to which team, and that Jira priority shows which tickets can't wait.

---

## Architecture

| Component | Role |
|---|---|
| **Okta groups** | Groups that start with `slack-` decide who belongs in each channel |
| **Okta Workflows** | One flow adds employees to channels and one removes them |
| **Slack Workflow Builder** | The form employees use to report an urgent issue |
| **Jira** | Holds every ticket and sends new ones to the Python service through a webhook |
| **Python service** | Confirms the ticket came from Jira, checks the priority and posts the alert |
| **Slack** | Where employees ask for help and IT sees urgent tickets |

```
Channel access
  User added to an Okta group that starts with slack-
    → Find the same user in Slack by primary email
    → Does the channel exist?
         No  → create the channel → add the user
         Yes → add the user

  User removed from the group
    → Remove the user from the channel

Urgent tickets
  Employee fills in the Slack form, or a ticket is created in Jira
    → Jira sends the new ticket to the Python service
    → Is the signature valid?            No → reject (401)
    → Is the priority High or Highest?   No → no alert
    → Post the alert to it-support
```

---

## What I Built

### 1. Group Naming That Controls Scope

Only groups that start with `slack-` are processed. The rest of the group name is the channel name, so `slack-it-support` maps to `it-support`.

> **Key concept:** The prefix is a safety control. Every group change in Okta can trigger the flow, but only the groups meant for Slack get past the first check.

### 2. Add User to Slack Channel from Okta Group

| Card | Purpose |
|---|---|
| **Okta · User Added to Group** | Starts the flow |
| **Text · Find** | Finds the position of `slack-` in the group name |
| **Branching · Continue If** | Continues only when the name starts with `slack-` |
| **Text · Replace** | Removes the prefix to get the channel name |
| **Okta · Read User** | Gets the user's primary email |
| **Slack · Read User** | Finds the Slack user by email |
| **Slack · Search Channels** | Looks for the channel by name |
| **Branching · If/Else** | Checks whether the Channel ID came back empty |
| **Slack · Create Channel** | Runs only when the channel is missing |
| **Slack · Invite User to Channel** | Adds the user, in either branch |

### 3. Remove User from Slack Channel on Okta Group Removal

The remove flow reuses the same checks and lookups with a different trigger. It never creates a channel. If the channel isn't found, it stops with the message `Slack channel not found. Nothing to remove.`

### 4. Jira to Slack Alerts

The code is in [`jira-alerts/`](jira-alerts/).

| File | Purpose |
|---|---|
| `app.py` | Receives the ticket from Jira and checks the signature |
| `ticket_rules.py` | Decides which tickets need an alert and writes the message |
| `slack_sender.py` | Posts the message to Slack |

Each alert shows the priority, the ticket number, a short summary and a link to the ticket.

> **Key concept:** An alert should mean that action is needed. The priority check keeps routine requests out of the channel.

### 5. Urgent Issue Form in Slack

The form asks for a summary and a description, creates a High priority ticket in Jira, and privately confirms it to the employee who sent it. The form is only for urgent issues, so every ticket it creates triggers an alert.

---

## Verification

| # | Check | Result |
|---|---|---|
| 1 | Slack workspace and channels exist | Pass |
| 2 | Okta Workflows is connected to Slack | Pass |
| 3 | Adding a user to an Okta group adds them to the matching channel | Pass |
| 4 | The flow creates the channel when it doesn't exist | Pass |
| 5 | Execution history shows a clean run | Pass |
| 6 | Removing a user from the Okta group removes them from the channel | Pass |
| 7 | A High priority ticket sends a Slack alert | Pass |
| 8 | A Low priority ticket doesn't send an alert | Pass |
| 9 | A request without a valid Jira signature is rejected | Pass |
| 10 | The Slack form creates a Jira ticket and alerts `it-support` | Pass |

### Failure tests

| Situation | Result | What it means |
|---|---|---|
| User has no Slack account | Flow stops with `users_not_found` | Nothing changes in Slack, and the execution history shows why |
| Okta profile has another person's email | Flow matched the wrong Slack account and stopped with `cant_invite_self` | The flow is only as accurate as the email in Okta |
| Fake ticket sent to the Python service | Rejected with a 401 | Only Jira can trigger an alert |

The wrong email was not planned. A test user's profile had my own email as the primary email, so the flow found my Slack account instead. Slack blocked it because an account can't invite itself. With a different email, the wrong person could have been added.

### Employee reports an urgent issue

![Urgent issue form shared in Slack](screenshots/27-slack-form-shared-in-channel.png)
![Employee fills in the form](screenshots/28-slack-form-filled.png)
![Ticket created in Jira](screenshots/30-jira-ticket-from-form.png)
![Alert in it-support](screenshots/29-form-ticket-alert.png)

### Jira alerts

![it-support channel created by the Okta flow](screenshots/17-slack-it-support-channel.png)
![Alert app added to the channel](screenshots/18-slack-alert-app-added.png)
![First test message from Python](screenshots/19-slack-python-test-message.png)
![Priority rule tested on its own](screenshots/20-python-ticket-rules-test.png)
![Jira webhook settings](screenshots/21-jira-webhook-config.png)
![High priority alert](screenshots/22-slack-high-priority-alert.png)
![Log shows one alert sent and one skipped](screenshots/23-script-log-alert-vs-no-alert.png)
![Fake ticket rejected](screenshots/24-fake-ticket-rejected.png)

### Slack form setup

![Jira step in Workflow Builder](screenshots/25-workflow-builder-jira-step.png)
![Published workflow](screenshots/26-workflow-builder-published.png)

### Okta setup

![Slack workspace and channels](screenshots/01-slack-workspace-channels.png)
![Slack connection in Okta Workflows](screenshots/02-okta-slack-connection.png)
![Test user in Okta](screenshots/04-okta-jordan-user.png)
![Okta groups with the slack- prefix](screenshots/05-okta-slack-groups.png)

### Add flow

![Trigger card](screenshots/06-workflow-trigger.png)
![Group name check](screenshots/07-workflow-group-filter.png)
![Complete add flow](screenshots/08-workflow-create-or-add.png)
![eng-team before](screenshots/03-slack-eng-team-before.png)
![eng-team after](screenshots/09-slack-eng-team-after.png)
![marketing-team created by the flow](screenshots/10-slack-marketing-team-created.png)
![Successful run in the execution history](screenshots/11-execution-history-success.png)

### Remove flow

![Complete remove flow](screenshots/14-workflow-removal-flow.png)
![User removed from eng-team](screenshots/15-slack-eng-team-removed.png)
![Successful removal run](screenshots/16-execution-history-removal-success.png)

### Okta failure tests

![Wrong email matched the wrong account](screenshots/12-execution-history-wrong-email-match.png)
![User not found in Slack](screenshots/13-execution-history-user-not-in-slack.png)

---

## Security Decisions

- **Limited scope:** the `slack-` prefix keeps the flows away from every other Okta group
- **Removal is included:** access is taken away through the same group that granted it
- **Signed requests only:** Jira signs each ticket with a shared secret, and the service rejects anything that doesn't match
- **Secrets stay out of the code:** the Slack webhook address and the Jira secret are stored as encrypted Codespaces secrets
- **Least privilege for alerts:** the Slack alert app can only post to one channel. It can't read messages.
- **Safe ticket text:** special characters in the summary are escaped, so a ticket can't tag the whole channel
- **Public address closed after testing:** the service was reachable from the internet only while it was being tested

---

## Known Limits and Next Steps

- **Hosting:** the Python service ran in GitHub Codespaces for testing. Production needs an always-on host with monitoring.
- **Missed alerts:** if Slack is down, the failure appears in the log but the alert isn't sent again. A retry is the first thing I would add.
- **New tickets only:** a ticket that is raised to High later doesn't send an alert.
- **Reporter name:** tickets from the form show my account as the reporter. Production should record the employee who sent the form.
- **Broad Jira access:** Slack's Jira connection asks for permission to manage Jira settings, which is more than a form needs. A Jira admin should review it before production use.
- **Service account:** the Okta and Jira connections use my own account. Production should use dedicated service accounts.
- **Email quality:** a check that the Okta name matches the Slack name would catch a wrong email before anyone is added.

See [RUNBOOK.md](RUNBOOK.md) for support steps.

---

## Key Skills

- Okta Workflows: event triggers, text functions, branching and execution history
- Jira webhooks and signature checks
- Python: receiving webhooks, filtering tickets and posting to Slack
- Slack Workflow Builder, app permissions and incoming webhooks
- Group-based access for joiners, movers and leavers
- Failure testing, root-cause analysis and support documentation

---

## Tools & Environment

| Tool | Purpose |
|---|---|
| Okta Identity Engine (preview tenant) | Users, groups and membership events |
| Okta Workflows | Add and remove flows |
| Jira Cloud (free plan) | IT Support tickets and webhook |
| Slack (Pro trial) | Test workspace, channels and Workflow Builder |
| Python and Flask | Alert service |
| GitHub Codespaces | Development, testing and secret storage |

---

## Real-World Relevance

Support teams lose time in two places: small access tasks done by hand, and urgent tickets that nobody sees right away. This project handles both with tools many IT teams already use. Okta decides who is in the channel, Jira keeps the record, and Slack shows the team what needs attention now. The same pattern can be rebuilt in an integration platform such as Workato.

---

## Related Projects

- [Project 01: IAM Lifecycle Automation](../project-01-lifecycle-automation/)
- [Project 02: Enterprise SSO, MFA & SCIM Provisioning](../project-02-sso-mfa-scim/)
- [Project 03: Secure IT Ticket and Access Request Assistant](../project-03-secure-it-ticket-assistant/)
- [Project 04: Access Removal Verifier](../project-04-access-removal-verifier/)

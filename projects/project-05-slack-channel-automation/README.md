# Slack Channel Automation | Okta Workflows & Slack

![Platform](https://img.shields.io/badge/Platform-Okta-blue) ![Automation](https://img.shields.io/badge/Automation-Okta%20Workflows-orange) ![Slack](https://img.shields.io/badge/Integration-Slack-4A154B) ![Status](https://img.shields.io/badge/Status-Proof%20of%20Concept%20Complete-success)

## Overview

I built two Okta Workflows that keep Slack channel membership in line with Okta group membership.

- **Add flow:** when a user is added to an Okta group that starts with `slack-`, the flow adds them to the matching Slack channel. If the channel doesn't exist, the flow creates it first.
- **Remove flow:** when a user is removed from that Okta group, the flow removes them from the matching channel.

I tested both flows end to end, then tested what happens when something goes wrong.

---

## Business Problem

When Slack channels are managed by hand, an admin has to create the channel, find the right employees and add them one at a time. That causes three problems:

- **New hires wait** for access to the channels they need
- **Channel names and membership drift**, because each admin may do it differently
- **Employees keep access** after they change teams, because removal is easy to forget

This is a proof of concept built on one assumption: Okta groups already show who belongs to which team, so they can drive Slack channel membership too.

---

## Architecture

| Component | Role |
|---|---|
| **Okta groups** | `slack-eng-team`, `slack-sales-team` and `slack-marketing-team` decide who belongs in each channel |
| **Okta Workflows** | Two event-driven flows, one for adding and one for removing |
| **Slack workspace** | A free test workspace with public channels |
| **Primary email** | Matches the same person in Okta and Slack |

```
Add flow
  User added to Okta group
    → Does the group name start with slack- ?   No → stop
    → Remove the prefix to get the channel name
    → Get the user's primary email from Okta
    → Find the same user in Slack
    → Does the channel exist?
         No  → create the channel → add the user
         Yes → add the user

Remove flow
  User removed from Okta group
    → Same group check and user lookup
    → Does the channel exist?   No → stop
    → Remove the user from the channel
```

---

## What I Built

### 1. Group Naming That Controls Scope

Only groups that start with `slack-` are processed. The rest of the group name is the channel name, so `slack-eng-team` maps to `eng-team`.

> **Key concept:** The prefix is a safety control. Every group change in Okta can trigger the flow, but only the groups meant for Slack get past the first check.

### 2. Add User to Slack Channel from Okta Group

| Card | Purpose |
|---|---|
| **Okta · User Added to Group** | Starts the flow |
| **Text · Find** | Finds the position of `slack-` in the group name |
| **Branching · Continue If** | Continues only when the position is 0, which means the name starts with `slack-` |
| **Text · Replace** | Removes the prefix to get the channel name |
| **Okta · Read User** | Gets the user's primary email |
| **Slack · Read User** | Finds the Slack user by email |
| **Slack · Search Channels** | Looks for the channel by name |
| **Branching · If/Else** | Checks whether the Channel ID came back empty |
| **Slack · Create Channel** | Runs only when the channel is missing |
| **Slack · Invite User to Channel** | Adds the user, in either branch |

> **Key concept:** Slack returns a blank Channel ID when no channel matches. I tested that before building the If/Else, so the flow relies on behavior I confirmed.

### 3. Remove User from Slack Channel on Okta Group Removal

The remove flow reuses the same checks and lookups with a different trigger. It never creates a channel. If the channel isn't found, it stops with the message `Slack channel not found. Nothing to remove.`

### 4. Failure Testing

I looked at two failures, one planned and one I found along the way:

| Situation | Result | What it means |
|---|---|---|
| User has no Slack account | Flow stops at the Slack lookup with `users_not_found` | Nothing changes in Slack, and the execution history shows why |
| Okta profile has another person's email | Flow matched the wrong Slack account and stopped with `cant_invite_self` | The flow is only as accurate as the email in Okta |

The second one was not planned. A test user's profile had my own email as the primary email, so the flow found my Slack account instead. Slack blocked it because an account can't invite itself. With a different email, the wrong person could have been added.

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

| Successful run | Duration |
|---|---|
| Add to an existing channel | 2 seconds |
| Create the channel, then add | 4 seconds |
| Remove from a channel | 3 seconds |

### Setup

![Slack workspace and channels](screenshots/01-slack-workspace-channels.png)
![Slack connection in Okta Workflows](screenshots/02-okta-slack-connection.png)
![Test user in Okta](screenshots/04-okta-jordan-user.png)
![Okta groups with the slack- prefix](screenshots/05-okta-slack-groups.png)

### Add flow

![Trigger card](screenshots/06-workflow-trigger.png)
![Group name check](screenshots/07-workflow-group-filter.png)
![Complete add flow](screenshots/08-workflow-create-or-add.png)

### Existing channel

![eng-team before](screenshots/03-slack-eng-team-before.png)
![eng-team after](screenshots/09-slack-eng-team-after.png)

### Missing channel

![marketing-team created by the flow](screenshots/10-slack-marketing-team-created.png)
![Successful run in the execution history](screenshots/11-execution-history-success.png)

### Failure tests

![Wrong email matched the wrong account](screenshots/12-execution-history-wrong-email-match.png)
![User not found in Slack](screenshots/13-execution-history-user-not-in-slack.png)

### Remove flow

![Complete remove flow](screenshots/14-workflow-removal-flow.png)
![User removed from eng-team](screenshots/15-slack-eng-team-removed.png)
![Successful removal run](screenshots/16-execution-history-removal-success.png)

---

## Security Decisions

- **Limited scope:** the `slack-` prefix keeps the flows away from every other Okta group
- **Match on primary email:** the flow reads the email from the Okta profile, because a username isn't always the same as the email
- **Removal is included:** access is taken away through the same group that granted it
- **Removal never creates anything:** a missing channel ends the flow
- **Public channels only:** private channels were left out to keep the scope small
- **Traceable changes:** each run is recorded in the execution history, and new channels carry a description saying they were created by automation

---

## Known Limits and Next Steps

- **Service account:** the Slack connection uses my own account, so Slack shows the changes under my name. Production should use a dedicated service account.
- **Failure alerts:** a failed run appears in the execution history, but nobody is notified. An alert to the support team is the first thing I would add.
- **Slack account required:** the flow doesn't create Slack accounts.
- **Email quality:** a check that the Okta name matches the Slack name would catch a wrong email before anyone is added.
- **Saved run data:** saving data helps with testing and auditing, but it stores user details. Retention should be agreed on before production.

See [RUNBOOK.md](RUNBOOK.md) for support steps.

---

## Key Skills

- Okta Workflows: event triggers, text functions, branching, connector cards and execution history
- Slack connector: user lookup, channel search, channel creation, invites and removals
- Group-based access for joiners, movers and leavers
- Failure testing and root-cause analysis
- Support documentation

---

## Tools & Environment

| Tool | Purpose |
|---|---|
| Okta Identity Engine (preview tenant) | Users, groups and membership events |
| Okta Workflows | Add and remove flows |
| Slack (free plan) | Test workspace and channels |

---

## Real-World Relevance

Onboarding, team changes and offboarding all include small access tasks that are easy to miss. This project shows how one group change in Okta can handle the Slack side in both directions, leave a record of what happened, and give support a clear place to look when it fails. The same pattern can extend to other tools that support group-based access.

---

## Related Projects

- [Project 01: IAM Lifecycle Automation](../project-01-lifecycle-automation/)
- [Project 02: Enterprise SSO, MFA & SCIM Provisioning](../project-02-sso-mfa-scim/)
- [Project 03: Secure IT Ticket and Access Request Assistant](../project-03-secure-it-ticket-assistant/)
- [Project 04: Access Removal Verifier](../project-04-access-removal-verifier/)

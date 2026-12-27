# Runbook: Slack Channel & Ticket Alert Automation

For Tier 1 and Tier 2 support.

## What it does

| Flow | Trigger | Result |
|---|---|---|
| Add User to Slack Channel from Okta Group | User is added to an Okta group that starts with `slack-` | User is added to the matching channel. The channel is created if it's missing. |
| Remove User from Slack Channel on Okta Group Removal | User is removed from that group | User is removed from the matching channel |
| Jira Ticket Alerts | A High or Highest priority ticket is created in Jira | An alert is posted to `it-support` |
| Report an urgent IT issue | An employee submits the form in Slack | A High priority Jira ticket is created, which then sends the alert |

**Naming rule:** the channel name is the group name without `slack-`. Example: `slack-eng-team` controls `eng-team`.

## How to check a channel request

1. In Okta, confirm the user is in the right `slack-` group.
2. In Slack, confirm whether the user is in the matching channel.
3. In Okta Workflows, open the **Slack Channel Automation** folder, then the flow, then **Execution History**.
4. Find the run by time. Green means success. Red shows the card that failed and the error.

If there is no run at all, check that the flow is **ON** and that the group change really happened.

## How to check a missing alert

1. Open the ticket in Jira. Confirm the priority is **High** or **Highest**. Lower priorities don't send an alert.
2. Confirm the ticket was **created** with that priority. Raising it later doesn't send an alert.
3. If both are correct, treat the ticket as urgent and start work on it now. Then send the alert problem to Tier 2.
4. Tier 2: check that the alert service is running, then find the ticket number in its log.

| Log message | Meaning |
|---|---|
| `alert sent, Slack returned 200` | Slack accepted the alert |
| `alert sent` with any other number | Slack did not accept it. Check the Slack webhook. |
| `no alert needed` | The priority is below High |
| `Rejected: signature did not match` | The request didn't come from Jira, or the shared secret is different on each side |
| Nothing for that ticket | Jira didn't reach the service. Check the webhook in Jira and that the service is running. |

## Common failures: channel access

| What you see | Likely cause | Fix | Who | Tested? |
|---|---|---|---|---|
| `users_not_found` | The user has no Slack account, or the emails don't match | Create the account or correct the email, then remove and re-add the user in the Okta group | Tier 1 | Yes |
| `cant_invite_self` | The email in Okta belongs to the account the flow runs as | Correct the primary email in Okta, then remove and re-add the user | Tier 1 | Yes |
| Wrong person added | The user's Okta profile has someone else's email | Remove the wrong person from the channel, correct the email, then re-add the user | Tier 2 | Related case tested |
| Run stops at the first **Continue If** | The group doesn't start with `slack-` | Expected. Use the right group. | Tier 1 | No |
| Error on **Invite User to Channel** | The user may already be in the channel | Check the channel. If they're in it, no action is needed. | Tier 1 | No |
| Error on **Create Channel** | The name may belong to a private or archived channel | Check with a Slack admin. Don't create a second channel. | Tier 2 | No |
| Several runs fail on Slack cards | Slack is down, or the connection needs to be authorized again | Check Slack's status page, then test the connection in Workflows | Tier 2 | No |

## When to escalate

- The wrong person was added to a channel
- Several runs fail in a row
- The flow or the Slack connection needs to change
- An urgent ticket didn't send an alert
- The log shows repeated rejected requests

For channel access, include the user, the group, the time of the run, the failed card and the error message. For alerts, include the ticket number, its priority and the time it was created.

## Making a change

1. Record the reason and get approval.
2. Duplicate the flow and test the copy with a test user. Keep the live flow unchanged until the test passes.
3. Update the flow description with what changed and when.
4. Export a copy of the flow so there is a version to go back to.

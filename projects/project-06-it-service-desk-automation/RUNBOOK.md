# Runbook: IT Service Desk Automation

For Tier 1 and Tier 2 support.

## Where to look

| Channel | What it's for |
|---|---|
| `it-helpdesk` | Employees start every request here |
| `it-tier1-msp` | New requests and returned escalations |
| `it-approvals` | Approvers make decisions here |
| `it-tier2-support` | Escalations, failed requests and retries |
| `it-tier3-engineering` | Tickets that Tier 2 has reviewed and referred |
| `it-incident-alerts` | Urgent reports and monitoring alerts |
| `it-automation-failures` | Requests the automation couldn't finish |
| `it-weekly-reports` | Weekly summary |

## Commands

Post each command as a new message, with nothing else in it. Copy the code from the bot's message.

| Command | Who | Where |
|---|---|---|
| `CONFIRM <ticket> <code>` | Requester | Direct message with the bot |
| `APPROVE` or `REJECT <ticket> <code>` | Approver | `it-approvals` |
| `SEND <ticket> <code>` | Tier 1 | Direct message with the bot |
| `RETRY <ticket> <code>` | Tier 2 | `it-tier2-support` |
| `L3 <ticket> <LOG reference> <reason>` | Tier 2 | `it-tier2-support` |

## Common messages

| Message | What it means | What to do | Who |
|---|---|---|---|
| `Return to L1. Correct and resubmit ...` | The escalation is missing details | Collect the listed details and escalate again | Tier 1 |
| `inactive_okta_account` | The employee isn't active in Okta | Check the account in Okta. Don't activate it without approval. | Tier 1 |
| `application_not_allowlisted` | The app isn't on the approved list | Send it through the normal access process | Tier 1 |
| `decision denied` | The approver isn't allowed to approve this, or the code is wrong | Ask an approver who didn't make the request | Approver |
| `bad_decision_syntax` | The command has something extra or missing | Copy it again exactly as shown | Approver |
| `duplicate_name_do_not_adopt` | The channel name is already used | Ask the employee for a different name | Tier 2 |
| `request_modified` or `request_edited` | The ticket changed after it was submitted | Find out who changed it and why. Reject it and ask for a new request. | Tier 2 |
| `controlled_stop_after_create` | A planned test stop | Post the `RETRY` command | Tier 2 |
| `unknown_creation_outcome_reconcile` | Slack didn't confirm whether the channel was created | Look for the channel first. Don't create a second one. | Tier 2 |

`unknown_creation_outcome_reconcile` was not triggered during testing.

## If nothing is happening

1. Check that the worker is running. New requests wait safely in Slack while it is stopped.
2. Restart the worker. It continues from where it stopped.
3. Never delete the worker's saved state to fix a problem. That record is what prevents duplicates.
4. For an urgent issue, contact Tier 2 directly. Don't wait for the automation.

## When to escalate to Tier 2

- The worker won't start, or it stops again after a restart
- An employee received access they didn't request
- Several requests fail for the same reason

Include the ticket number, the exact message and the time.

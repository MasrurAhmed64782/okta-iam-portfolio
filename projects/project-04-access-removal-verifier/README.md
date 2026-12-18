# Access Removal Verifier | Okta & Microsoft Entra ID

![Platform](https://img.shields.io/badge/Platform-Okta-blue) ![Microsoft Entra ID](https://img.shields.io/badge/Microsoft-Entra%20ID-0078D4) ![Automation](https://img.shields.io/badge/Automation-Okta%20Workflows-orange) ![Graph](https://img.shields.io/badge/API-Microsoft%20Graph-5E5E5E) ![Status](https://img.shields.io/badge/Status-Complete-success)

## Overview

I built a workflow that checks Okta and Microsoft Entra ID records for group access an employee kept after a removal request, and traces that access to the group that grants it.

The Okta side is a read-only Okta Workflows helper flow. Given an employee and the target groups and app, it returns three True/False answers: is the employee in the manual access group, in the rule-managed access group, and assigned the application. The Entra side uses a Python checker that reads the employee's direct and transitive group membership through Microsoft Graph. Together they answer the question a ticket usually skips: did the access actually go away, or did only one path to it go away?

I then reproduced a removal that was closed too early, traced both leftover paths to their source, fixed each one at the root cause, and confirmed the result with fresh evidence from both directories.

---

## Business Problem

Access removal tickets are usually closed when the admin removes the access they can see. In real directories, an employee often has more than one path to the same access:

- In **Okta**, an application can be assigned to several groups, and some of those groups are filled automatically by **group rules** based on profile attributes like department.
- In **Microsoft Entra ID**, security groups can be **nested**, so an employee can stay a member of a group through another group even after their direct membership is removed.

When only the visible path is removed, the ticket shows as done while the employee keeps access. Change logs don't catch this either, because they only record the change that was made, not the paths that were left behind. The goal was to verify removal against every path, not just the one that was changed.

---

## Architecture

| Component | Role |
|---|---|
| **Okta group (manual)** | `CC-MA26-Primary`, a directly managed group assigned to the application |
| **Okta group rule** | `CC-MA26-Rule` adds any user with Department `CC-MA26-ROT` to `CC-MA26-Rotation` |
| **Okta application** | `CC-MA26-Ledger`, an OpenID Connect (OIDC) single-page app assigned to both groups only |
| **Okta Workflows helper flow** | `CC-MA26-Verify` reads the employee's groups and assigned apps and returns three True/False results |
| **Entra security groups** | `CC-MA26-Export` (parent) and `CC-MA26-Cover`, which is nested inside Export |
| **Python checker + Azure CLI** | Reads the employee, both groups, direct members and transitive members through Microsoft Graph, then writes a timestamped JSON evidence report |

**Access paths at baseline:**

```
Okta
  Casey → CC-MA26-Primary  (manual)           → CC-MA26-Ledger
  Casey → CC-MA26-Rotation (rule: Department) → CC-MA26-Ledger

Entra ID
  Casey → CC-MA26-Export                      (direct)
  Casey → CC-MA26-Cover → CC-MA26-Export      (nested)
```

All objects share a unique `CC-MA26` prefix so they can be found, verified and removed without touching any other users, groups or apps.

---

## What I Built

### 1. Two Routes to One Okta Application

- Created a test employee, **Casey**, with Department set to `CC-MA26-ROT`
- Added Casey to `CC-MA26-Primary` manually
- Built `CC-MA26-Rule` so Okta places Casey in `CC-MA26-Rotation` based on the department attribute, and confirmed the membership shows **Managed by CC-MA26-Rule**
- Created `CC-MA26-Ledger` as an OIDC single-page app using Authorization Code with PKCE (Proof Key for Code Exchange), and assigned it to **both groups only**, with no individual or Everyone assignment

> **Key concept:** A rule-managed membership is driven by the profile attribute, not the group. Removing the employee from the group by hand creates an exception, while changing the attribute removes the cause.

### 2. Okta Workflows Assignment Check

A helper flow with four Text inputs: `userId`, `primaryId`, `rotationId` and `appId`.

| Card | Purpose |
|---|---|
| **Okta · Get Users Groups** | Reads the employee's groups (first 200 records) |
| **List · Pluck** | Pulls the group `ID` values into a list of Text |
| **List · Includes** (x2) | Checks whether the Primary and Rotation group IDs are in that list |
| **Okta · List Applications Assigned to User** | Reads the employee's assigned apps (first 200 records) |
| **List · Pluck → List · Includes** | Checks whether the Ledger app ID is in the app ID list |
| **Flow Control · Return** | Returns `primary`, `rotation` and `app` as True/False |

The Okta connection uses only the `okta.users.read` and `okta.apps.read` scopes, so the check can't change anything.

> **Key concept:** A "false" is only trusted when the run succeeds and the lists come back complete. A failed run or a capped list is treated as missing evidence, never as proof of removal.

### 3. Direct and Nested Membership in Entra ID

- Created the matching cloud user `CC-MA26-Casey` with no roles or licenses
- Created two assigned security groups, `CC-MA26-Export` and `CC-MA26-Cover`
- Added Casey directly to Export, added Casey to Cover, and nested Cover inside Export

### 4. Graph-Based Verification With Timestamped Evidence

The Python checker signs in through Azure CLI to the test tenant, confirms the tenant and object display names match before reading anything, and then reports four values from Microsoft Graph:

- `direct`: Casey is a direct member of Export
- `inCover`: Casey is a member of Cover
- `coverInExport`: Cover is still nested in Export
- `transitive`: Casey is a member of Export through any path

Each run saves a JSON report with UTC timestamps, the Okta results from the flow, the Graph results, a finding, and a fingerprint of the configured object IDs so every report can be tied to the same set of objects.

### 5. Investigation of a Removal Closed Too Early

I simulated the common mistake: removed Casey from `CC-MA26-Primary` in Okta and removed only Casey's **direct** row from `CC-MA26-Export` in Entra, then treated the ticket as closed.

Before running any check, I wrote down my own finding. Then I confirmed it:

| Source | Result |
|---|---|
| Okta flow | primary **false**, rotation **true**, app **true** |
| Entra (Graph) | direct **false**, inCover **true**, coverInExport **true**, transitive **true** |
| Finding | **Assignments present** |

**Leftover paths traced to their source:**

- **Okta:** Casey → `CC-MA26-Rotation` (kept there by `CC-MA26-Rule` because Department was still `CC-MA26-ROT`) → `CC-MA26-Ledger`
- **Entra:** Casey → `CC-MA26-Cover` → `CC-MA26-Export`

The Okta System Log and Entra audit log both showed the removals as **successful**. Neither showed the paths that were still open, which is why log review alone can't close an access removal.

### 6. Root-Cause Fix That Preserves Shared Access

- **Okta:** changed Casey's Department to `CC-MA26-END`. The rule stopped matching and removed Casey from Rotation on its own
- **Entra:** removed Casey from `CC-MA26-Cover` only
- **Preserved:** both Ledger group assignments, the group rule, both Okta groups, and the Cover → Export nesting, so no other employee lost access

### 7. Independent Follow-Up Case

After the ticket was closed, I re-added Casey to `CC-MA26-Cover` to simulate a staffing update. I recorded my decision first (Entra affected through the nested group, Okta unaffected because the department no longer matches the rule), then confirmed it with both checks, removed Casey from Cover, and verified the clean state again.

---

## Verification

### Results across every stage

| Stage | Primary | Rotation | Ledger app | Direct Export | In Cover | Cover in Export | Transitive Export | Finding |
|---|---|---|---|---|---|---|---|---|
| Baseline | true | true | true | true | true | true | true | Assignments present |
| After first removal | false | **true** | **true** | false | **true** | true | **true** | Assignments present |
| After root-cause fix | false | false | false | false | false | true | false | No reviewed assignment observed |
| Follow-up: re-added to Cover | false | false | false | false | **true** | true | **true** | Assignments present |
| Follow-up: fixed | false | false | false | false | false | true | false | No reviewed assignment observed |

### Okta configuration

![Casey profile header](screenshots/01a-okta-casey-profile-header.png)
![Casey department attribute](screenshots/01b-okta-casey-department.png)
![Okta access groups](screenshots/02-okta-access-groups.png)
![Group rule configuration and preview match](screenshots/03a-okta-group-rule-config.png)
![Group rule active](screenshots/03b-okta-group-rule-active.png)
![Rotation membership managed by the rule](screenshots/04-okta-rotation-members-via-rule.png)
![Ledger OIDC app settings](screenshots/05a-okta-ledger-app-oidc-settings.png)
![Ledger redirect URI](screenshots/05b-okta-ledger-app-redirect-uri.png)
![Ledger assigned to both groups](screenshots/06a-okta-ledger-group-assignments.png)
![Casey assigned through groups only](screenshots/06b-okta-ledger-casey-assigned-via-groups.png)

### Okta Workflows check

![Verify flow design](screenshots/07-workflows-verify-flow-design.png)
![Baseline run returns true for all three](screenshots/08-workflows-baseline-run-all-true.png)

### Entra ID configuration and baseline

![Entra test user](screenshots/09-entra-casey-user-overview.png)
![Export and Cover security groups](screenshots/10-entra-security-groups.png)
![Export members: Casey and nested Cover](screenshots/11-entra-export-members-baseline.png)
![Cover members](screenshots/12-entra-cover-members-baseline.png)
![Checker baseline report](screenshots/13-verifier-baseline-output.png)

### Removal closed too early

![Casey removed from Primary but still in Rotation](screenshots/14-okta-casey-groups-after-partial-removal.png)
![Export direct members after removal](screenshots/15-entra-export-members-after-partial-removal.png)
![Export all members still lists Casey](screenshots/15b-entra-export-all-members-casey-indirect.png)
![Flow shows Rotation and Ledger still true](screenshots/16-workflows-review-run.png)
![Checker shows the nested path](screenshots/17-verifier-review-output.png)

### Change logs

![Okta System Log removal event](screenshots/18-okta-system-log-change-window.png)
![Entra audit log removal event](screenshots/19a-entra-audit-log-change-window.png)
![Entra audit log targets](screenshots/19b-entra-audit-log-targets.png)

### Root-cause fix and recheck

![Rule removed Casey from Rotation](screenshots/20-okta-department-end-rotation-cleared.png)
![Department changed to END](screenshots/20b-okta-casey-department-end.png)
![Casey removed from Cover](screenshots/21-entra-cover-members-after-correction.png)
![Ledger group assignments preserved](screenshots/22a-okta-ledger-assignments-preserved.png)
![Cover still nested in Export](screenshots/22b-entra-cover-still-nested-in-export.png)
![Flow returns false for all three](screenshots/23-workflows-recheck-run-all-false.png)
![Checker reports no remaining assignment](screenshots/24-verifier-recheck-output.png)

### Follow-up case

![Casey re-added to Cover](screenshots/25-entra-cover-challenge-membership.png)
![Flow confirms Okta unaffected](screenshots/26a-workflows-challenge-run.png)
![Checker finds the nested path again](screenshots/26b-verifier-challenge-output.png)
![Checker confirms the follow-up fix](screenshots/27-verifier-challenge-resolved-output.png)

---

## Security Decisions

- **Read-only verification:** the Workflows connection uses only read scopes, and the checker only performs Graph GET requests
- **Fix the source, not the symptom:** changed the department attribute that drives the Okta rule instead of creating a manual exception in a rule-managed group
- **Preserve shared access:** removed only the employee's memberships and left app group assignments and group nesting in place for everyone else
- **Never infer removal from missing data:** a failed run, a null value or a capped list leaves the check open
- **Evidence over assumptions:** recorded my own finding before running the tools, then compared both directories using the same fingerprint at every stage
- **Logs corroborate, they don't confirm:** used change logs to prove who changed what and when, and the flow and Graph reads to prove what access remained
- **Isolated scope:** every object uses a unique prefix, and no secrets or tokens are stored in the configuration

---

## Key Skills

- Okta group rules, attribute-driven membership and rule exceptions
- Okta application assignments through groups, OIDC single-page apps with PKCE
- Okta Workflows: helper flows, Okta connector cards, List functions, Return values, execution history
- Microsoft Entra ID: cloud users, assigned security groups, nested groups, direct and transitive membership
- Microsoft Graph and Azure CLI for read-only directory verification
- Okta System Log and Entra audit log investigation
- Access removal verification, root-cause analysis and change handoff

---

## Tools & Environment

| Tool | Purpose |
|---|---|
| Okta Identity Engine (preview tenant) | Users, groups, group rules and the Ledger application |
| Okta Workflows | Read-only assignment check |
| Microsoft Entra ID | Users, security groups and nested membership |
| Microsoft Graph | Direct and transitive membership reads |
| Azure CLI 2.94 | Tenant sign-in and Graph requests |
| Python 3 | Evidence checker and JSON reports |
| Windows PowerShell | Running the checker |

---

## Real-World Relevance

Offboarding, role changes and contractor rotations all depend on removal tickets that are actually complete. In most organizations, access is granted through a mix of manual groups, attribute-driven rules and nested groups, often across more than one directory. A removal that only clears the visible path leaves access in place while the ticket and the change log both say it's done.

This project shows how to verify removal against every route to the access, trace what's left to the exact rule or group that grants it, fix the cause without breaking access for other employees, and close the ticket with timestamped evidence that an auditor can follow.

---

## Related Projects

- [Project 01: IAM Lifecycle Automation](../project-01-lifecycle-automation/)
- [Project 02: Enterprise SSO, MFA & SCIM Provisioning](../project-02-sso-mfa-scim/)
- [Project 03: Secure IT Ticket and Access Request Assistant](../project-03-secure-it-ticket-assistant/)

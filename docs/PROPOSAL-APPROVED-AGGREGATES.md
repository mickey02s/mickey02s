# Proposal: owner-approved anonymous engineering aggregates

**Status: proposal only. Not implemented, not activated.** Requires explicit owner approval (and, for
organization repositories, organization-owner approval) before any part is built.

## Problem

Most engineering work happens in private Innovio repositories. GitHub exposes it publicly only as anonymous
daily contribution counts, so the profile cannot show, for example, how many pull requests were merged or
reviewed. The public numbers (2 PRs opened, 1 merged) are accurate but describe public repositories only.
Inferring private totals from achievement tiers is not acceptable: GitHub does not publish tier thresholds.

## Goal

Publish a small set of **explicitly approved, anonymous, aggregate** figures (for example "pull requests merged,
last 12 months") without storing any broad-access token in the public repository and without revealing
repository names, titles, customers or timing detail.

## Options considered

| Option | Token location | Risk | Verdict |
|---|---|---|---|
| A. PAT with `repo` scope as an Actions secret | Public repo's secrets | Broad read access to all private code; a compromised workflow or dependency exfiltrates it | **Rejected** |
| B. Fine-grained PAT (read-only Pull requests + Metadata) on selected repos, as an Actions secret | Public repo's secrets | Narrower, but still a long-lived credential reachable by workflow code; needs org approval | Possible, not preferred |
| C. **Local owner-run aggregation, signed output committed** | Owner's machine only (existing `gh` session or a short-lived fine-grained token) | Token never leaves the owner's machine; only approved numbers are published | **Recommended** |

## Recommended design (option C)

1. `scripts/aggregate_private.py` (new) runs **only on the owner's machine**, on demand (e.g. monthly).
2. It reads an allow-list, `config/approved-aggregates.json`, committed and reviewed, for example:
   ```json
   {"metrics": ["pull_requests_merged_12m", "pull_requests_reviewed_12m"], "granularity": "total",
    "minimum_value": 10, "round_to": 10}
   ```
3. It queries GitHub with the owner's local credentials, computes **only** the listed totals, rounds them
   (e.g. to the nearest 10) and drops values below a minimum, to prevent inference of small or precise activity.
4. It writes `data/approved-aggregates.json` containing numbers, the period and a generated-at date. No
   repository names, organization names, titles, dates of individual events or identifiers.
5. The owner reviews the diff and commits it with a normal signed commit. The daily workflow renders the
   committed numbers, labelled "Owner-reported aggregate, private repositories, rounded", and never fetches them itself.
6. Validation rejects any key not on the allow-list, any non-integer value and any file older than a configured
   age (the panel then shows "not updated" rather than stale numbers).

## Threat model

| Threat | Mitigation |
|---|---|
| Token theft from the public repo or CI | No token is stored in the repo or in Actions secrets; CI keeps `GITHUB_TOKEN` read-only except `contents: write` for its own commits |
| Leaking private repository names, customers or titles | Output schema contains only allow-listed integer totals; validator rejects extra keys; denylist scan runs before commit |
| Inference of precise activity (timing, small counts) | Totals only, fixed period, rounding, minimum threshold, no per-day series |
| Malicious edit of the aggregates file in a PR | Only the owner can merge; validator enforces schema and allow-list; PR workflows have read-only permissions and no secrets |
| Misrepresentation | Figures are labelled as owner-reported private aggregates with period and rounding, separate from public API figures |
| Organization policy | Running the script against Innovio repositories requires organization approval; it reads only metadata already visible to the owner |

## Permissions

- Local: the owner's existing authenticated session, or preferably a fine-grained token with **read-only
  Pull requests and Metadata** on the specific repositories, expiring within 7 days.
- CI: unchanged (`contents: read` default, `contents: write` for the refresh job only).

## What approval is needed

1. Owner: which metrics (from a fixed list), the period, rounding and minimum value.
2. Innovio organization: permission to publish anonymous aggregate counts derived from its private repositories.

Until both approvals exist, the profile shows public-only figures with explicit labels, as it does today.

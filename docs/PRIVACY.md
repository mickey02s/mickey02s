# Privacy

The profile is a public artifact. The default configuration publishes only data that is already
visible to an anonymous visitor of github.com/mickey02s.

## What is published

- Anonymous daily contribution counts (already public on the profile calendar).
- Totals and dates of activity in **public** repositories.
- Names of **public** repositories only (none are currently displayed).
- Official achievements as shown on the public profile.
- Owner-supplied text in `config/profile.json` (identity, technologies, contact links).

## What is never collected or published

- Private repository names, commit messages, code, issue or PR titles.
- Private organization metadata, membership lists or internal documentation.
- Raw API responses (only the normalised `data/metrics.json` is committed).

## Enforcement

1. Queries request `privacy: PUBLIC` and search strings always include `is:public`.
2. Every typed contribution node is checked: `repository.isPrivate` must be `false`, regardless of what the token could see.
3. API strings are validated against strict patterns (labels, repository names, colours) before rendering, and all text is XML-escaped.
4. `validate_assets.py` scans every published text file for secrets and, locally, for terms listed in the git-ignored `.privacy-denylist`.
5. Tests assert that fixtures containing private repositories never leak into output.

## Configuration (`config/privacy.json`)

| Flag | Default | Meaning |
|---|---|---|
| `publish_restricted_contribution_counts` | `true` | Use the public calendar including anonymous private counts. If `false`, the calendar is rebuilt from public contributions only. Matches the owner's current public profile setting. |
| `publish_private_pull_request_totals` | `false` | Not implemented. Would require an owner-approved token with read access to private organization repositories. |
| `exclude_language_repositories` | `["mickey02s"]` | Repositories ignored for language share. |
| `fetch_public_achievements` | `true` | Read the public achievements page (no token sent). |

## Authentication

The refresh workflow uses the repository's `GITHUB_TOKEN` (permission `contents: write` on this repository only).
With that token GitHub returns public data, and private contributions only as anonymous calendar counts,
so the workflow cannot see private information even by mistake. No personal access token is configured.

If the owner ever wants private aggregate PR counts on the profile, the minimum would be a fine-grained PAT
with **read-only Pull requests and Metadata** on the specific repositories, stored as a repository secret, and an
explicit change of `publish_private_pull_request_totals`. This requires owner (and organization) approval and is
not part of the current implementation.

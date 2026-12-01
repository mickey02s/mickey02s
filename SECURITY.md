# Security policy

This repository generates a public GitHub profile. It holds no secrets; automation uses the
short-lived repository `GITHUB_TOKEN` with `contents: write` limited to this repository.

## Reporting

Please report vulnerabilities privately through GitHub's
[private vulnerability reporting](https://github.com/mickey02s/mickey02s/security/advisories/new)
rather than opening a public issue. Expect an acknowledgement within 7 days.

## Controls

- Third-party actions pinned to full commit SHAs; updated through Dependabot.
- Least-privilege workflow permissions (read-only by default, write only for the refresh job).
- No `pull_request_target`; pull requests run read-only validation without secrets.
- No workflow inputs reach a shell; the scheduled job takes no user-controlled data.
- Generated SVGs are validated against an element allow-list: no scripts, event handlers,
  external references, `foreignObject`, entities or DOCTYPEs.
- All API-derived strings are validated and XML-escaped; output paths are restricted to `assets/`.
- Secret patterns are scanned in every published text file before publication.

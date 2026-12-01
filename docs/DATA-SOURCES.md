# Data sources and methodology

All dates are UTC calendar days as returned by GitHub. `as_of` is the refresh date.

## Sources

| Metric | Source | Scope |
|---|---|---|
| Daily contribution counts | GraphQL `contributionsCollection(from,to).contributionCalendar`, one call per contribution year | Everything GitHub counts on the public profile, **including anonymous counts from private repositories** (owner setting "Include private contributions") |
| Typed public activity (commits, PRs, reviews, issues) and dates | GraphQL `commitContributionsByRepository`, `pullRequestContributions`, `pullRequestReviewContributions`, `issueContributions` (paginated) | Nodes from private repositories are discarded |
| Lifetime PRs opened / merged, issues opened, PRs reviewed | REST `GET /search/issues` total counts with `is:public` | Public repositories |
| Public repositories, stars, languages | GraphQL `user.repositories(privacy: PUBLIC, ownerAffiliations: OWNER)` | Owned public repos; languages exclude forks and this profile repository |
| Open-source repositories | GraphQL `repositoriesContributedTo(privacy: PUBLIC, includeUserRepositories: false)` | External public repositories |
| Followers | GraphQL `user.followers.totalCount` | Public |
| Official achievements | Public HTML of `https://github.com/<login>?tab=achievements` (names, tier multiplier) and each `?achievement=<slug>` page (GitHub's own description from `twitter:description`, tier name from the `og:image` file name). No token is sent | GitHub has no achievements API; if the markup changes, the panel shows "Unavailable" instead of guessing |

## Definitions

- **Lifetime**: sum of the daily calendar from 1 January of the first contribution year to `as_of`.
- **Calendar year / YTD**: 1 January to 31 December, or to `as_of` for the current year.
- **YTD comparison**: 1 January → `as_of` versus 1 January → same day of the previous year (29 February maps to 28 February).
- **Rolling N days**: the N days ending on `as_of`, inclusive. Growth compares with the N days immediately before.
- **Growth**: shown as % only if the previous window has at least 30 contributions; above +400 % it is shown as a ratio.
- **Current streak**: consecutive days with ≥1 contribution ending today, or yesterday if today has no activity yet.
- **Longest streak**: the longest such run up to `as_of`.
- **Active weeks**: full 7-day blocks (counted back from `as_of`) with any activity, out of 52.
- **Heatmap levels**: quartiles of non-zero days in the window (GitHub-style five levels).
- **Contribution type breakdown**: public typed counts for the last 365 days; the remainder of the calendar total is shown as "Private / type not disclosed".
- **Milestones**: fixed thresholds from `config/profile.json` evaluated against the numbers above. They are portfolio markers, not GitHub achievements.

## Achievements and tiers

The panel shows the tier GitHub displays (for example *Pull Shark, gold, x4*) and GitHub's description
("Opened pull requests that have been merged."). GitHub's documentation does not publish tier thresholds;
community lists cite 2 / 16 / 128 / 1024 merged pull requests, but this is not official. Achievements may also
count private contributions when the owner allows it. The profile therefore never derives a pull-request count
from a tier.

## Known limitations

- GitHub does not expose the type (commit, PR, review) of private contributions to anyone but the owner, so engineering analytics cover public repositories only.
- Private pull request totals are deliberately not collected (see [PRIVACY.md](PRIVACY.md)).
- `commitContributionsByRepository` returns at most 100 repositories × 100 days per year; sufficient for this account, documented as a cap.
- Search counts are capped by GitHub at 1,000 results per query; totals are read from `total_count`, which is exact.
- Achievements depend on public page markup; failure is reported as unavailable.
- Refresh commits are authored by `github-actions[bot]` and therefore do not count as the owner's contributions.

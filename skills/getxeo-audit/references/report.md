# Report files and scoring

`GX report W` builds both files from `W/results.json`. The audit does this automatically, and `W/report.json` holds the file paths and a one-line summary.

## PDF report

1. Cover: the site, the date, the number of pages and the number of checks
2. Summary: overall score, totals, scores by area and the top 10 issues
3. Site-wide checks and the sitemaps found (if site-wide checks were run)
4. Pages audited: every URL with its score and rating
5. One section per page: Lighthouse lab results, issues with fixes, passed checks, and checks that did not apply
6. Closing page

## Markdown fix plan

It starts with instructions for the coding agent: fix shared templates first, keep URLs stable, and verify each change. A prioritised task list follows, then each task with its pass rule, fix, affected URLs with evidence (up to 25), and a way to verify it. It ends with a score table for every page.

- **P0:** failed critical checks
- **P1:** other failures
- **P2:** warnings

## Scoring

- Pass = 1, warning = 0.5, fail = 0. Critical checks count three times as much.
- Overall score = 30% site-wide checks + 70% average page score.
- "n/a" and "info" results are not scored.
- Ratings: Good is 85-100, Average is 60-84, Poor is below 60.

## Speed results

Always call them "lab results". They come from Lighthouse on simulated mobile, on the computer running the audit, and can differ from Google's field data and between runs. Failed speed checks are tested a second time and the better run is used.

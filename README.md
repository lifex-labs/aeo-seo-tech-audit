# AEO & SEO Tech Audit by GetXEO

A Claude plugin that runs a technical AEO (answer engine optimization) and SEO audit on any public website. It runs up to 55 checks, measures speed with Lighthouse, re-checks every problem it finds, and gives you a PDF report and a Markdown fix plan you can hand to an AI coding agent.

## Use it

Ask Claude, for example:

- "Run an AEO and SEO audit on example.com"
- "Audit only the homepage of example.com, critical checks only"
- "Can AI crawlers read example.com?"

Claude checks that the site can be audited, then lets you choose the pages and checks before it starts.

## What it checks

| Area | Checks |
|---|---|
| Crawl & Index | 12 |
| AI & Answer Engines | 10 |
| On-page SEO | 12 |
| Structured Data | 6 |
| Speed (Lighthouse lab) | 8 |
| Links & Security | 7 |

## Requirements

- **Network access to the site you audit.** Claude's cloud workspace may block it by default. On a paid individual plan, change this under Settings > Capabilities > Allowed websites. On Team and Enterprise, an owner changes it under Organization settings > Capabilities. Claude tells you if this is needed.
- **On your own computer (Claude Code):** Linux or macOS, Python 3, and Node.js 18.20 or newer. Windows has not been tested.

## What it runs, downloads and sends

- **Runs:** the Python, Node.js and shell scripts in `skills/tech-audit/engine`, plus headless Chrome. It copies the scripts to `~/getxeo-audit/engine` and saves audits in `~/getxeo-audit/runs`. It never uses sudo.
- **Downloads on first use:** Lighthouse and its dependencies from npm, at the versions pinned in `package-lock.json`. If they are missing, it also downloads four Python libraries from PyPI and Chrome for Testing from Google.
- **Connects to:** the website being audited, including any third-party resources its pages load in Chrome. It identifies itself as `GetXEOTechAuditBot` in its own page requests. It respects robots.txt and does not bypass logins, firewalls or bot protection.
- **Sends to GetXEO:** nothing. There is no tracking, account or API key. The audit results stay where the audit ran and in your Claude conversation.

To remove everything it saved, delete the `~/getxeo-audit` folder.

## Install in Claude Code

```
/plugin install getxeo-tech-audit --marketplace lifex-labs/aeo-seo-tech-audit
```

## Good to know

Speed results are Lighthouse lab results on simulated mobile. They can vary between runs and differ from Google's field data. The report is guidance and does not promise any ranking or AI citation.

## Third-party licences

The report fonts (Inter, Lora and Poppins) are included under the SIL Open Font License. Their licence files are in `skills/tech-audit/engine/fonts`.

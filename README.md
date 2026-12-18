# AEO & SEO Tech Audit from GetXEO

**GetXEO - Frontier AI platform for AEO, GEO & SEO.**

A Claude plugin that runs a technical AEO (answer engine optimization) and SEO audit on any public website. It runs up to 55 checks, measures speed with Lighthouse, re-checks every problem it finds, and gives you a PDF report and a Markdown fix plan you can hand to an AI coding agent.

## Install in Claude

1. Open **Plugins** and choose **Add > Add marketplace**.
2. Enter `lifex-labs/getxeo-audit-claude`.
3. Add **AEO & SEO Tech Audit from GetXEO**, then start a new chat.

In Claude Code, run these two commands instead:

```
/plugin marketplace add lifex-labs/getxeo-audit-claude
/plugin install getxeo-audit@getxeo
```

## Use it

Type `/getxeo-audit` in a chat and choose the audit from the menu. You can add the website after it, such as `/getxeo-audit example.com`.

You can also just ask, for example:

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
- **On your own computer (Claude Code):** Linux or macOS, Python 3, Node.js 18.20 or newer, and Google Chrome. Windows has not been tested.

## What it runs, downloads and sends

- **Runs:** the Python, Node.js and shell scripts in `skills/getxeo-audit/engine`, plus headless Chrome. It copies the scripts to `~/getxeo-audit/engine` and saves audits in `~/getxeo-audit/runs`. It never uses sudo.
- **Downloads on first use:** Lighthouse, the report fonts and their dependencies from npm, at the versions pinned in `package-lock.json`. If they are missing, it also downloads four Python libraries from PyPI.
- **Connects to:** the website being audited, including any third-party resources its pages load in Chrome. It identifies itself as `GetXEOTechAuditBot` in its own page requests. It visits as an anonymous visitor and never uses logins saved on your computer. It respects robots.txt and does not bypass logins, firewalls or bot protection.
- **Sends to GetXEO:** nothing. There is no tracking and nothing to sign up for. The audit results stay where the audit ran and in your Claude conversation.

To remove everything it saved, delete the `~/getxeo-audit` folder.

## Good to know

Speed results are Lighthouse lab results on simulated mobile. They can vary between runs and differ from Google's field data. The report is guidance and does not promise any ranking or AI citation.

## Troubleshooting

- **"This workspace can't open the site":** allow the site under Settings > Capabilities > Allowed websites, then ask again.
- **"I can't audit this site":** the site blocks automated visits or crawlers, or it only shows its content after JavaScript runs. Claude tells you which. The plugin does not work around blocks.
- **Setup failed:** ask Claude to run the setup again. On your own computer, check that Python 3, Node.js 18.20 or newer, and Chrome are installed.
- **The audit stopped partway:** ask Claude to resume it. Finished pages are kept.

## Support and security

This is a free tool without guaranteed support. Report bugs and security concerns through [GitHub Issues](https://github.com/lifex-labs/getxeo-audit-claude/issues). Please do not post private data or the details of a security problem in a public issue. Say that you have found one, and we will arrange a private way to share it.

## Privacy

The plugin sends no data to GetXEO. What you type and the audit results are handled by Claude under your agreement with Anthropic. The [GetXEO privacy policy](https://getxeo.ai/privacy-policy/) covers GetXEO's own website and services.

## Licence

Free for anyone to use, including commercially, and you can share the reports freely. The plugin itself may not be modified or redistributed. LIFEX Technologies India Private Limited owns it and reserves all other rights. See [LICENSE](LICENSE).

The report fonts (Inter, Lora and Poppins) are downloaded during setup under the SIL Open Font License.

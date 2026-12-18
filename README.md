# AEO & SEO Tech Audit by GetXEO

**GetXEO - Frontier AI platform for AEO, GEO & SEO.**

A plugin for the ChatGPT desktop app and Codex that runs a technical AEO (answer engine optimization) and SEO audit on any public website. It runs up to 55 checks, measures speed with Lighthouse, re-checks every problem it finds, and gives you a PDF report and a Markdown fix plan you can hand to an AI coding agent.

> This is the ChatGPT version, on the `chatgpt` branch. The Claude version is on the [`main` branch](https://github.com/lifex-labs/aeo-seo-tech-audit/tree/main).

## Install in the ChatGPT desktop app

1. Open **Plugins** and choose **Add marketplace** (in some versions it is under **Create** or **+**).
2. Fill in the form:
   - **Source:** `lifex-labs/aeo-seo-tech-audit`
   - **Git ref:** `chatgpt`
   - **Sparse paths:** leave empty
3. Open the **GetXEO** marketplace, install **AEO & SEO Tech Audit by GetXEO**, and start a new Codex chat.

With the Codex command line:

```
codex plugin marketplace add lifex-labs/aeo-seo-tech-audit --ref chatgpt
codex plugin add getxeo-tech-audit@getxeo
```

## Use it

Ask, for example:

- "Run an AEO and SEO audit on example.com"
- "Audit only the homepage of example.com, critical checks only"
- "Can AI crawlers read example.com?"

ChatGPT checks that the site can be audited, then lets you choose the pages and checks before it starts.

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

- **Your own computer:** Linux or macOS, Git, Python 3, Node.js 18.20 or newer, and Google Chrome. Windows has not been tested.
- **Your approval:** ChatGPT runs commands without internet access by default. It asks you to approve the setup and the audit, which need the internet and the `~/getxeo-audit-chatgpt` folder.

## What it runs, downloads and sends

- **Runs:** the Python, Node.js and shell scripts in `skills/tech-audit/engine`, plus headless Chrome. It copies the scripts to `~/getxeo-audit-chatgpt/engine` and saves audits in `~/getxeo-audit-chatgpt/runs`. It never uses sudo.
- **Downloads on first use:** Lighthouse, the report fonts and their dependencies from npm, at the versions pinned in `package-lock.json`. If they are missing, it also downloads four Python libraries from PyPI.
- **Connects to:** the website being audited, including any third-party resources its pages load in Chrome. It identifies itself as `GetXEOTechAuditBot` in its own page requests. It visits as an anonymous visitor and never uses logins saved on your computer. It respects robots.txt and does not bypass logins, firewalls or bot protection.
- **Sends to GetXEO:** nothing. There is no tracking and nothing to sign up for. The audit results stay where the audit ran and in your ChatGPT conversation.

To remove everything it saved, delete the `~/getxeo-audit-chatgpt` folder.

## Good to know

Speed results are Lighthouse lab results on simulated mobile. They can vary between runs and differ from Google's field data. The report is guidance and does not promise any ranking or AI citation.

## Troubleshooting

- **"This command has no internet access":** approve the request when ChatGPT asks to run the command outside its sandbox, then ask again.
- **"I can't audit this site":** the site blocks automated visits or crawlers, or it only shows its content after JavaScript runs. ChatGPT tells you which. The plugin does not work around blocks.
- **Setup failed:** ask ChatGPT to run the setup again. On your own computer, check that Python 3, Node.js 18.20 or newer, and Chrome are installed.
- **The audit stopped partway:** ask ChatGPT to resume it. Finished pages are kept.

## Support and security

This is a free tool without guaranteed support. Report bugs and security concerns through [GitHub Issues](https://github.com/lifex-labs/aeo-seo-tech-audit/issues). Please do not post private data or the details of a security problem in a public issue. Say that you have found one, and we will arrange a private way to share it.

## Privacy

The plugin sends no data to GetXEO. What you type and the audit results are handled by ChatGPT under your agreement with OpenAI. The [GetXEO privacy policy](https://getxeo.ai/privacy-policy/) covers GetXEO's own website and services.

## Licence

Free for anyone to use, including commercially, and you can share the reports freely. The plugin itself may not be modified or redistributed. LIFEX Technologies India Private Limited owns it and reserves all other rights. See [LICENSE](LICENSE).

The report fonts (Inter, Lora and Poppins) are downloaded during setup under the SIL Open Font License.

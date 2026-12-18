# GTU Sem 6 Syllabus Watcher

A reusable Python + GitHub Actions monitor that checks GTU Ranker once every 24 hours for the **GTU BE Computer Engineering (branch code 07), Semester 6, academic year 2027–28** syllabus. It publishes a small status dashboard that can be embedded in Notion.

## What it does

1. Fetches the configured syllabus page.
2. Looks for an exact academic-year match (for example, `2027-28`).
3. Extracts subject rows and PDF links from the matching section.
4. Writes a machine-readable status file to `docs/status.json`.
5. GitHub Pages serves `docs/index.html`; embed that page in Notion.
6. GitHub Actions runs daily and can also be started manually.

Possible states:
- **WAITING** — the target year is not published on the source page yet.
- **UPDATED** — the exact target year and a plausible subject table were found.
- **UNKNOWN** — the source could not be fetched or parsed confidently. This is deliberately not treated as an update.

## Project structure

```text
NOTION-HELP/
├── .github/workflows/gtu-sem6-syllabus-watcher.yml
└── projects/
    └── gtu-sem6-syllabus-watcher/
        ├── README.md
        ├── config.json
        ├── monitor.py
        ├── requirements.txt
        ├── tests/test_monitor.py
        └── docs/
            ├── index.html
            └── status.json
```

## First-time setup in this repository

1. Open **Settings → Pages** in the GitHub repository.
2. Under **Build and deployment**, set **Source** to **GitHub Actions**.
3. Open **Settings → Actions → General**.
4. Under **Workflow permissions**, allow read and write permissions if the repository policy permits it. The workflow needs to commit an updated status JSON.
5. Open **Actions → GTU Sem 6 Syllabus Watcher** and run it manually once using **Run workflow**.
6. Open the workflow run and confirm that the monitor step completed and the Pages deployment step succeeded.
7. After deployment, the dashboard is normally available at:
   `https://khushi-mahida.github.io/NOTION-HELP/`
   GitHub shows the authoritative published URL in **Settings → Pages**. If the repository Pages URL differs, use the URL GitHub shows.

## Embed the dashboard in Notion

1. Copy the published GitHub Pages URL.
2. In Notion, type `/embed`.
3. Paste the URL and confirm.
4. Resize the embed block to make the status and subject list readable.

Notion embeds a webpage; it does not run this Python script. The GitHub Actions workflow performs the checks and updates the hosted dashboard. The page refreshes its status data periodically. This is a dashboard, not a guaranteed push notification.

## Configuration: what another student must change

Edit `config.json`:

| Key | Meaning | Example |
|---|---|---|
| `source_url` | Official/source page to monitor | `https://gturanker.org/syllabus/BE/07/6/` |
| `branch_code` | GTU branch code in the source URL | `07` |
| `branch_name` | Human-readable branch name | `Computer Engineering` |
| `semester` | Semester number | `6` |
| `target_academic_year` | Exact academic year to detect | `2027-28` |
| `check_interval_hours` | Intended interval, for documentation/status | `24` |
| `minimum_subject_rows` | Minimum rows needed to trust a match | `2` |

Also change the repository-specific Pages URL in `docs/index.html` only if you hard-code a URL in your Notion embed. The dashboard itself does not need a repository URL.

### Change the schedule

The workflow schedule is in `.github/workflows/gtu-sem6-syllabus-watcher.yml`. The current cron is `30 3 * * *`, which is 09:00 India Standard Time (UTC+5:30). GitHub scheduled workflows can start later than the exact minute during periods of platform load. To check twice a day, for example, use `30 3,15 * * *`.

When adapting this project, keep the project folder path in the workflow's `working-directory` and Pages artifact path consistent.

## Run locally

Python 3.10 or newer is recommended.

```bash
cd projects/gtu-sem6-syllabus-watcher
python -m pip install -r requirements.txt
python monitor.py
python -m unittest discover -s tests -v
```

The monitor updates `docs/status.json`. A local network/DNS failure produces `UNKNOWN`, not a false update.

## How detection works

The script searches the page text for the exact configured academic year and attempts to associate it with a nearby subject table. It only reports **UPDATED** when it can find the exact year and at least the configured minimum number of subject rows. PDF links are collected from that table. If the page layout changes, the result may be **UNKNOWN** and the parser should be reviewed.

This is a lightweight page monitor, not an official GTU service. Always open the source page and verify the published syllabus PDF before relying on it.

## Troubleshooting

- **Workflow does not run on a schedule:** check that Actions are enabled and the workflow file is on the default branch.
- **Permission denied while committing status:** check repository Actions workflow permissions and branch protection rules.
- **Pages deployment fails:** confirm Pages source is set to GitHub Actions and inspect the deployment job.
- **Status is UNKNOWN:** inspect the source page, network response, and parser assumptions. Do not manually change UNKNOWN to UPDATED without verifying the syllabus.
- **Notion embed is blank:** open the Pages URL directly first, then re-embed the working URL.

## License

No license is specified. Add a license only if you intend to define reuse permissions for this project.

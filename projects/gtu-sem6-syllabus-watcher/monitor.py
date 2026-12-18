"""Check a configured GTU syllabus page and write docs/status.json."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
STATUS_PATH = ROOT / "docs" / "status.json"


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def clean_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def academic_year_pattern(year: str) -> re.Pattern[str]:
    # Require boundaries so 2027-28 does not accidentally match 2027-280.
    escaped = re.escape(year)
    return re.compile(rf"(?<![0-9]){escaped}(?![0-9])")


def extract_subjects(table, page_url: str) -> list[dict]:
    subjects = []
    for row in table.find_all("tr"):
        cells = row.find_all(["td", "th"])
        if not cells:
            continue
        text = [clean_text(cell.get_text(" ", strip=True)) for cell in cells]
        text = [item for item in text if item]
        if not text:
            continue
        # Ignore obvious column-heading rows.
        if all(item.lower() in {"sr no", "sr. no.", "subject", "subject code", "name"} for item in text):
            continue
        links = []
        for anchor in row.find_all("a", href=True):
            label = clean_text(anchor.get_text(" ", strip=True)) or "PDF"
            links.append({"label": label, "url": urljoin(page_url, anchor["href"])})
        subjects.append({"columns": text, "pdf_links": links})
    return subjects


def find_matching_section(soup: BeautifulSoup, year: str, minimum_rows: int, page_url: str):
    pattern = academic_year_pattern(year)
    # Search headings and nearby content containers first, avoiding a match
    # elsewhere on the page being mistaken for the target section.
    candidates = []
    for heading in soup.find_all(re.compile(r"^h[1-6]$")):
        if pattern.search(clean_text(heading.get_text(" ", strip=True))):
            parent = heading.parent
            candidates.extend([parent, parent.parent if parent else None])
    candidates.extend(soup.find_all(["section", "article", "div"]))

    seen = set()
    for candidate in candidates:
        if candidate is None or id(candidate) in seen:
            continue
        seen.add(id(candidate))
        candidate_text = clean_text(candidate.get_text(" ", strip=True))
        if not pattern.search(candidate_text):
            continue
        for table in candidate.find_all("table"):
            subjects = extract_subjects(table, page_url)
            if len(subjects) >= minimum_rows:
                return subjects
    return []


def build_status(config: dict, status: str, message: str, subjects=None, checked_at=None) -> dict:
    return {
        "status": status,
        "message": message,
        "source_url": config["source_url"],
        "branch_code": str(config["branch_code"]),
        "branch_name": config["branch_name"],
        "semester": config["semester"],
        "target_academic_year": config["target_academic_year"],
        "check_interval_hours": config["check_interval_hours"],
        "checked_at_utc": checked_at or datetime.now(timezone.utc).isoformat(),
        "subjects": subjects or [],
    }


def check_page(config: dict, html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    year = str(config["target_academic_year"])
    minimum_rows = int(config.get("minimum_subject_rows", 2))
    subjects = find_matching_section(soup, year, minimum_rows, config["source_url"])
    if subjects:
        return build_status(
            config, "UPDATED",
            f"The {year} syllabus section and subject table were detected. Verify the linked source documents.",
            subjects,
        )
    page_text = clean_text(soup.get_text(" ", strip=True))
    if academic_year_pattern(year).search(page_text):
        return build_status(
            config, "UNKNOWN",
            f"The year {year} appears on the page, but a reliable subject table could not be identified.",
        )
    return build_status(
        config, "WAITING",
        f"The {year} syllabus section has not been detected on the configured source page.",
    )


def write_status(status: dict) -> None:
    STATUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATUS_PATH.write_text(json.dumps(status, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    config = load_config()
    try:
        response = requests.get(
            config["source_url"],
            timeout=30,
            headers={"User-Agent": "GTU-Syllabus-Watcher/1.0 (GitHub Actions)"},
        )
        response.raise_for_status()
        status = check_page(config, response.text)
    except Exception as exc:  # network errors must never be interpreted as publication
        status = build_status(
            config, "UNKNOWN",
            f"Could not fetch or parse the source page: {type(exc).__name__}: {exc}",
        )
    write_status(status)
    print(f'{status["status"]}: {status["message"]}')
    # Return success for UNKNOWN too, so the workflow can publish the diagnostic status.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

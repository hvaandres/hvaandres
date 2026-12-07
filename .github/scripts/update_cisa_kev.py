#!/usr/bin/env python3
"""Refresh the profile README's CISA Known Exploited Vulnerabilities widget."""

from datetime import date, datetime, timezone
import html
import json
from pathlib import Path
import re
from urllib.request import Request, urlopen


FEED_URL = (
    "https://www.cisa.gov/sites/default/files/feeds/"
    "known_exploited_vulnerabilities.json"
)
START_MARKER = "<!--START_SECTION:cisa-kev-->"
END_MARKER = "<!--END_SECTION:cisa-kev-->"
REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
README_PATH = REPOSITORY_ROOT / "README.md"


def escape_cell(value: object) -> str:
    text = html.escape(str(value), quote=True).replace("|", "&#124;")
    return " ".join(text.split())


def render_widget(catalog: dict) -> str:
    vulnerabilities = catalog["vulnerabilities"]
    if not vulnerabilities:
        raise ValueError("CISA KEV catalog contains no vulnerabilities")

    latest = sorted(
        vulnerabilities,
        key=lambda item: date.fromisoformat(item["dateAdded"]),
        reverse=True,
    )[:3]
    released_at = datetime.fromisoformat(
        catalog["dateReleased"].replace("Z", "+00:00")
    ).astimezone(timezone.utc)

    rows = [
        "| Vulnerability | Added (CISA date) | Vendor / product | Ransomware use | Remediation due |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in latest:
        cve_id = item["cveID"]
        if not re.fullmatch(r"CVE-\d{4}-\d{4,}", cve_id):
            raise ValueError(f"Unexpected CISA CVE identifier: {cve_id!r}")

        title = escape_cell(item["vulnerabilityName"])
        description = escape_cell(item["shortDescription"])
        vulnerability = (
            f"[**{title}**](https://nvd.nist.gov/vuln/detail/{cve_id})"
            f"<br/><sub>{description}</sub>"
        )
        vendor_product = escape_cell(
            f"{item['vendorProject']} / {item['product']}"
        )
        ransomware_use = escape_cell(item["knownRansomwareCampaignUse"])
        due_date = escape_cell(item["dueDate"])
        rows.append(
            f"| {vulnerability} | {escape_cell(item['dateAdded'])} "
            f"| {vendor_product} | {ransomware_use} | {due_date} |"
        )

    rows.append(
        f"\n_CISA KEV catalog refreshed "
        f"{released_at.strftime('%Y-%m-%d %H:%M UTC')} · "
        f"{len(vulnerabilities):,} exploited vulnerabilities tracked · "
        f"[Catalog source]({FEED_URL})_"
    )
    return "\n".join(rows)


def fetch_catalog() -> dict:
    request = Request(FEED_URL, headers={"User-Agent": "hvaandres-profile/1.0"})
    with urlopen(request, timeout=30) as response:
        catalog = json.load(response)

    if not isinstance(catalog, dict):
        raise ValueError("Unexpected response from CISA KEV catalog")
    if "dateReleased" not in catalog or not isinstance(
        catalog.get("vulnerabilities"), list
    ):
        raise ValueError("CISA KEV catalog is missing expected fields")
    return catalog


def update_readme(widget: str) -> bool:
    readme = README_PATH.read_text(encoding="utf-8")
    start = readme.find(START_MARKER)
    end = readme.find(END_MARKER)
    if start < 0 or end < 0 or end < start:
        raise ValueError("README is missing valid CISA KEV widget markers")
    if readme.find(START_MARKER, start + len(START_MARKER)) >= 0:
        raise ValueError("README contains duplicate CISA KEV start markers")
    if readme.find(END_MARKER, end + len(END_MARKER)) >= 0:
        raise ValueError("README contains duplicate CISA KEV end markers")

    replacement = f"{START_MARKER}\n{widget}\n{END_MARKER}"
    updated = (
        readme[:start]
        + replacement
        + readme[end + len(END_MARKER) :]
    )
    if updated == readme:
        return False
    README_PATH.write_text(updated, encoding="utf-8")
    return True


def main() -> None:
    changed = update_readme(render_widget(fetch_catalog()))
    print("Updated the CISA KEV widget." if changed else "CISA KEV widget is current.")


if __name__ == "__main__":
    main()

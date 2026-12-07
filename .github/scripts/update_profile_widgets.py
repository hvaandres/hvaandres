#!/usr/bin/env python3
"""Refresh GitHub profile statistics, public activity, and daily inspiration."""

from datetime import datetime, timedelta, timezone
import html
import json
import os
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import Request, urlopen


USERNAME = "hvaandres"
API_URL = "https://api.github.com"
ROOT = Path(__file__).resolve().parents[2]
README_PATH = ROOT / "README.md"
ASSETS_DIR = ROOT / "assets"
ACTIVITY_START = "<!--START_SECTION:activity-->"
ACTIVITY_END = "<!--END_SECTION:activity-->"
INSPIRATION_START = "<!--START_SECTION:inspiration-->"
INSPIRATION_END = "<!--END_SECTION:inspiration-->"
QUOTES = (
    "The best security lesson is one a student can test, break, and rebuild.",
    "Curiosity finds the edge case; practice turns it into protection.",
    "Make the secure path the path students know how to build.",
    "Automation gives careful thinking room to scale.",
    "AI is most useful when people can explain, test, and challenge its decisions.",
    "Every hands-on lab is a rehearsal for defending something real.",
    "Build with curiosity. Test with rigor. Leave the system safer.",
)
LANGUAGE_COLORS = (
    "#58a6ff",
    "#a78bfa",
    "#56d4dd",
    "#f2cc60",
    "#ff7b72",
    "#7ee787",
)
ACTIVITY_CATEGORIES = (
    ("Code & automation", "#58a6ff"),
    ("Pull requests", "#a78bfa"),
    ("Issues & reviews", "#f2cc60"),
    ("Community", "#56d4dd"),
)


def fetch_json(path: str) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "hvaandres-profile-widgets",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(f"{API_URL}/{path}", headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_repositories() -> list[dict]:
    repositories = []
    page = 1
    while True:
        batch = fetch_json(
            f"users/{USERNAME}/repos?per_page=100&type=owner&sort=updated"
            f"&direction=desc&page={page}"
        )
        if not isinstance(batch, list):
            raise ValueError("Unexpected response from GitHub repositories API")
        repositories.extend(batch)
        if len(batch) < 100:
            return repositories
        page += 1


def fetch_events() -> list[dict]:
    events = []
    for page in range(1, 4):
        batch = fetch_json(
            f"users/{USERNAME}/events/public?per_page=100&page={page}"
        )
        if not isinstance(batch, list):
            raise ValueError("Unexpected response from GitHub events API")
        events.extend(batch)
        if len(batch) < 100:
            break
    return events


def svg_text(value: object) -> str:
    return html.escape(str(value), quote=True)


def format_count(value: int) -> str:
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}m"
    if value >= 1_000:
        return f"{value / 1_000:.1f}k"
    return f"{value:,}"


def render_stats(profile: dict, repositories: list[dict]) -> str:
    owned = [repo for repo in repositories if not repo.get("fork")]
    stats = (
        ("PUBLIC REPOS", int(profile["public_repos"])),
        ("STARS", sum(int(repo.get("stargazers_count", 0)) for repo in owned)),
        ("FORKS", sum(int(repo.get("forks_count", 0)) for repo in owned)),
        ("FOLLOWERS", int(profile["followers"])),
    )
    cards = []
    for index, (label, value) in enumerate(stats):
        x = 22 + (index % 2) * 211
        y = 78 + (index // 2) * 65
        cards.append(
            f'<rect x="{x}" y="{y}" width="198" height="54" rx="10" '
            'fill="#111b27" stroke="#303b4b"/>'
            f'<text x="{x + 14}" y="{y + 22}" fill="#9ba9bd" '
            f'font-size="10" font-family="Arial,sans-serif" '
            f'letter-spacing="1">{svg_text(label)}</text>'
            f'<text x="{x + 14}" y="{y + 44}" fill="#f0f6fc" '
            f'font-size="18" font-family="Arial,sans-serif" '
            f'font-weight="700">{svg_text(format_count(value))}</text>'
        )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="460" height="220" '
        'viewBox="0 0 460 220" role="img" aria-labelledby="title">'
        '<title id="title">GitHub profile statistics for hvaandres</title>'
        '<rect width="460" height="220" rx="16" fill="#0d1117" '
        'stroke="#30363d"/>'
        '<text x="22" y="35" fill="#58a6ff" font-size="15" '
        'font-family="Arial,sans-serif" font-weight="700" '
        'letter-spacing="1.5">GITHUB SNAPSHOT</text>'
        '<text x="22" y="56" fill="#8b949e" font-size="11" '
        'font-family="Arial,sans-serif">hvaandres · public profile</text>'
        + "".join(cards)
        + "</svg>\n"
    )


def render_languages(repositories: list[dict]) -> str:
    languages: dict[str, int] = {}
    for repo in repositories:
        language = repo.get("language")
        if language and not repo.get("fork"):
            languages[language] = languages.get(language, 0) + 1
    ranked = sorted(languages.items(), key=lambda item: (-item[1], item[0]))[:6]
    rows = []
    maximum = max((count for _, count in ranked), default=1)
    for index, (language, count) in enumerate(ranked):
        y = 91 + index * 20
        color = LANGUAGE_COLORS[index % len(LANGUAGE_COLORS)]
        bar_width = round(176 * count / maximum)
        rows.append(
            f'<text x="22" y="{y}" fill="#e6edf3" font-size="11" '
            f'font-family="Arial,sans-serif">{svg_text(language)}</text>'
            f'<rect x="160" y="{y - 9}" width="176" height="7" rx="3.5" '
            'fill="#21262d"/>'
            f'<rect x="160" y="{y - 9}" width="{bar_width}" height="7" '
            f'rx="3.5" fill="{color}"/>'
            f'<text x="438" y="{y}" text-anchor="end" fill="#8b949e" '
            f'font-size="10" font-family="Arial,sans-serif">{count}</text>'
        )
    if not rows:
        rows.append(
            '<text x="22" y="104" fill="#8b949e" font-size="12" '
            'font-family="Arial,sans-serif">No language metadata available</text>'
        )
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="460" height="220" '
        'viewBox="0 0 460 220" role="img" aria-labelledby="title">'
        '<title id="title">Primary languages by repository</title>'
        '<rect width="460" height="220" rx="16" fill="#0d1117" '
        'stroke="#30363d"/>'
        '<text x="22" y="35" fill="#b7aaff" font-size="15" '
        'font-family="Arial,sans-serif" font-weight="700" '
        'letter-spacing="1.5">LANGUAGE MIX</text>'
        '<text x="22" y="56" fill="#8b949e" font-size="11" '
        'font-family="Arial,sans-serif">Primary language · original public repos</text>'
        + "".join(rows)
        + "</svg>\n"
    )


def safe_markdown(value: str) -> str:
    value = html.escape(value, quote=False)
    return re.sub(r"([\\`*_{}\[\]()#+.!|])", r"\\\1", value)


def repository_link(repository: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError(f"Unexpected GitHub repository name: {repository!r}")
    url = f"https://github.com/{quote(repository, safe='/')}"
    return f"[{safe_markdown(repository)}]({url})"


def describe_event(event: dict) -> str | None:
    event_type = event.get("type")
    payload = event.get("payload") or {}
    repository = event.get("repo", {}).get("name")
    if not repository:
        return None
    repo = repository_link(repository)

    if event_type == "PushEvent":
        count = (
            payload.get("size")
            or payload.get("distinct_size")
            or len(payload.get("commits", []))
        )
        branch = str(payload.get("ref", "")).rsplit("/", 1)[-1].replace("`", "")
        branch_text = f" on `{branch}`" if branch else ""
        if count:
            return f"Pushed {count} commit(s){branch_text} in {repo}"
        return f"Updated{branch_text} in {repo}"
    if event_type == "PullRequestEvent":
        pull_request = payload.get("pull_request", {})
        url = pull_request.get("html_url")
        title = pull_request.get("title", "a pull request")
        action = payload.get("action", "updated")
        if url:
            return (
                f"{safe_markdown(action.title())} pull request "
                f"[{safe_markdown(title)}]({url}) in {repo}"
            )
    if event_type == "IssuesEvent":
        issue = payload.get("issue", {})
        url = issue.get("html_url")
        title = issue.get("title", "an issue")
        action = payload.get("action", "updated")
        if url:
            return (
                f"{safe_markdown(action.title())} issue "
                f"[{safe_markdown(title)}]({url}) in {repo}"
            )
    if event_type == "IssueCommentEvent":
        issue = payload.get("issue", {})
        url = issue.get("html_url")
        if url:
            return f"Commented on an issue in {repo} ([view]({url}))"
    if event_type == "WatchEvent":
        return f"Starred {repo}"
    if event_type == "ForkEvent":
        fork = payload.get("forkee", {})
        url = fork.get("html_url")
        return f"Forked {repo}" + (f" to [a new repository]({url})" if url else "")
    if event_type == "CreateEvent":
        ref_type = payload.get("ref_type", "repository")
        ref = payload.get("ref")
        detail = f" `{safe_markdown(str(ref))}`" if ref else ""
        return f"Created {safe_markdown(str(ref_type))}{detail} in {repo}"
    if event_type == "ReleaseEvent":
        release = payload.get("release", {})
        url = release.get("html_url")
        name = release.get("name") or payload.get("tag_name", "a release")
        if url:
            return f"Published [{safe_markdown(str(name))}]({url}) for {repo}"
        return f"Published a release for {repo}"
    if event_type == "DeleteEvent":
        ref_type = safe_markdown(str(payload.get("ref_type", "ref")))
        ref = payload.get("ref")
        detail = f" `{safe_markdown(str(ref))}`" if ref else ""
        return f"Deleted {ref_type}{detail} in {repo}"
    return None


def render_activity(events: list[dict]) -> str:
    entries = []
    for event in sorted(
        events, key=lambda item: item.get("created_at", ""), reverse=True
    ):
        description = describe_event(event)
        if not description:
            continue
        created_at = datetime.fromisoformat(
            event["created_at"].replace("Z", "+00:00")
        ).astimezone(timezone.utc)
        timestamp = created_at.strftime("%b %d, %Y · %H:%M UTC")
        entries.append(f"- **{timestamp}** — {description}")
        if len(entries) == 5:
            break
    if not entries:
        entries.append(
            "- No recent public events are available. "
            "[See my GitHub profile](https://github.com/hvaandres)."
        )
    return (
        "<h2>📈 Recent GitHub Activity</h2>\n"
        "<p><i>Latest public events · timestamps in UTC</i></p>\n\n"
        '<p align="center"><img src="./assets/activity-dashboard.svg" '
        'alt="Daily GitHub activity dashboard showing a 30-day event breakdown '
        'and latest update time." width="100%" /></p>\n\n'
        + "\n".join(entries)
    )


def event_datetime(event: dict) -> datetime:
    return datetime.fromisoformat(
        event["created_at"].replace("Z", "+00:00")
    ).astimezone(timezone.utc)


def event_category(event: dict) -> int | None:
    event_type = event.get("type")
    if event_type == "PushEvent":
        return 0
    if event_type == "PullRequestEvent":
        return 1
    if event_type in ("IssuesEvent", "IssueCommentEvent"):
        return 2
    if event_type in ("WatchEvent", "ForkEvent", "CreateEvent", "ReleaseEvent"):
        return 3
    return None


def render_activity_dashboard(events: list[dict], checked_at: datetime) -> str:
    cutoff = checked_at - timedelta(days=30)
    counts = [0] * len(ACTIVITY_CATEGORIES)
    for event in events:
        category = event_category(event)
        if category is not None and event_datetime(event) >= cutoff:
            counts[category] += 1

    total = sum(counts)
    radius = 68
    circumference = 2 * 3.141592653589793 * radius
    offset = 0.0
    arcs = []
    if total:
        for count, (_, color) in zip(counts, ACTIVITY_CATEGORIES):
            if not count:
                continue
            length = circumference * count / total
            arcs.append(
                f'<circle cx="150" cy="159" r="{radius}" fill="none" '
                f'stroke="{color}" stroke-width="16" '
                f'stroke-dasharray="{length:.2f} {circumference - length:.2f}" '
                f'stroke-dashoffset="{-offset:.2f}" '
                'transform="rotate(-90 150 159)"/>'
            )
            offset += length

    legend = []
    for index, ((label, color), count) in enumerate(
        zip(ACTIVITY_CATEGORIES, counts)
    ):
        y = 116 + index * 36
        legend.append(
            f'<circle cx="326" cy="{y - 4}" r="5" fill="{color}"/>'
            f'<text x="342" y="{y}" fill="#c9d1d9" font-size="13" '
            f'font-family="Arial,sans-serif">{svg_text(label)}</text>'
            f'<text x="850" y="{y}" text-anchor="end" fill="#f0f6fc" '
            f'font-size="14" font-family="Arial,sans-serif" '
            f'font-weight="700">{count}</text>'
        )

    if events:
        latest = max(events, key=event_datetime)
        latest_label = event_datetime(latest).strftime("%b %d, %Y · %H:%M UTC")
    else:
        latest_label = "No public events found"

    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="900" height="290" '
        'viewBox="0 0 900 290" role="img" aria-labelledby="title">'
        '<title id="title">Daily GitHub activity dashboard</title>'
        '<rect width="900" height="290" rx="18" fill="#0d1117" '
        'stroke="#30363d"/>'
        '<text x="30" y="39" fill="#58a6ff" font-size="16" '
        'font-family="Arial,sans-serif" font-weight="700" '
        'letter-spacing="1.5">ACTIVITY PULSE</text>'
        f'<text x="870" y="39" text-anchor="end" fill="#8b949e" '
        f'font-size="11" font-family="Arial,sans-serif">CHECKED '
        f'{checked_at.strftime("%Y-%m-%d %H:%M UTC")}</text>'
        '<circle cx="150" cy="159" r="68" fill="none" stroke="#21262d" '
        'stroke-width="16"/>'
        + "".join(arcs)
        + f'<text x="150" y="155" text-anchor="middle" fill="#f0f6fc" '
        f'font-size="30" font-family="Arial,sans-serif" '
        f'font-weight="700">{total}</text>'
        '<text x="150" y="177" text-anchor="middle" fill="#8b949e" '
        'font-size="11" font-family="Arial,sans-serif">EVENTS · 30 DAYS</text>'
        '<text x="314" y="77" fill="#8b949e" font-size="11" '
        'font-family="Arial,sans-serif" letter-spacing="1">PUBLIC ACTIVITY BREAKDOWN</text>'
        + "".join(legend)
        + '<line x1="30" y1="253" x2="870" y2="253" stroke="#30363d"/>'
        + f'<text x="30" y="274" fill="#8b949e" font-size="11" '
        f'font-family="Arial,sans-serif">LATEST PUBLIC EVENT</text>'
        + f'<text x="870" y="274" text-anchor="end" fill="#c9d1d9" '
        f'font-size="12" font-family="Arial,sans-serif">{svg_text(latest_label)}</text>'
        + "</svg>\n"
    )


def replace_section(readme: str, start_marker: str, end_marker: str, content: str) -> str:
    start = readme.find(start_marker)
    end = readme.find(end_marker)
    if start < 0 or end < 0 or end < start:
        raise ValueError(f"README is missing valid {start_marker} markers")
    if readme.find(start_marker, start + len(start_marker)) >= 0:
        raise ValueError(f"README contains duplicate {start_marker} markers")
    if readme.find(end_marker, end + len(end_marker)) >= 0:
        raise ValueError(f"README contains duplicate {end_marker} markers")
    return (
        readme[:start]
        + f"{start_marker}\n{content}\n{end_marker}"
        + readme[end + len(end_marker) :]
    )


def write_if_changed(path: Path, content: str) -> None:
    if not path.exists() or path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8")


def main() -> None:
    profile = fetch_json(f"users/{USERNAME}")
    repositories = fetch_repositories()
    events = fetch_events()
    if not isinstance(profile, dict):
        raise ValueError("Unexpected response from GitHub profile API")

    ASSETS_DIR.mkdir(exist_ok=True)
    write_if_changed(ASSETS_DIR / "github-stats.svg", render_stats(profile, repositories))
    write_if_changed(
        ASSETS_DIR / "top-languages.svg", render_languages(repositories)
    )
    checked_at = datetime.now(timezone.utc)
    write_if_changed(
        ASSETS_DIR / "activity-dashboard.svg",
        render_activity_dashboard(events, checked_at),
    )

    today = datetime.now(timezone.utc).date()
    quote = QUOTES[today.toordinal() % len(QUOTES)]
    inspiration = (
        f"<p align=\"center\"><i>{html.escape(quote)}</i></p>\n"
        f"<p align=\"center\"><sub>{today.isoformat()} UTC · A daily thought for builders</sub></p>"
    )
    readme = README_PATH.read_text(encoding="utf-8")
    readme = replace_section(
        readme, ACTIVITY_START, ACTIVITY_END, render_activity(events)
    )
    readme = replace_section(
        readme, INSPIRATION_START, INSPIRATION_END, inspiration
    )
    README_PATH.write_text(readme, encoding="utf-8")
    print(
        f"Updated GitHub stats for {len(repositories)} public repositories, "
        f"{len(events)} public events, activity dashboard, and today's inspiration."
    )


if __name__ == "__main__":
    main()

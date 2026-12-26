"""Use GitHub's public calendar and search counts, with dated per-source fallbacks.

The longest daily streak includes the previous verified all-time record.
Only the undisplayed rolling-year commit count uses the optional stats card.
"""

import json
import re
import time
from datetime import date, datetime, timedelta, timezone
from http.client import IncompleteRead
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.etree import ElementTree

USER = "puzi12138"
OUTPUT = Path(__file__).with_name("stats.json")
DAY = timedelta(days=1)


def fetch(url):
    request = Request(url, headers={"Accept-Language": "en", "User-Agent": f"{USER}-readme"})
    # Retry a single transient GET failure. Leave rate limits and bad data alone.
    try:
        return read_page(request)
    except HTTPError as exc:
        if exc.code not in (408, 500, 502, 503, 504) or "Retry-After" in exc.headers:
            raise
    except (URLError, TimeoutError, ConnectionError, IncompleteRead):
        pass
    time.sleep(2)
    return read_page(request)


def read_page(request):
    with urlopen(request, timeout=20) as response:
        return response.read().decode("utf-8")


def calendar_totals(page, today, previous):
    # Some tooltips say "100+". Use the exact header total, not a sum of tooltips.
    header = re.search(
        r'id="js-contribution-activity-description"[^>]*>\s*([\d,]+)\s+contributions?\s+in the last year',
        page,
    )
    days = {
        date.fromisoformat(day): level != "0"
        for day, level in re.findall(r'data-date="([\d-]+)"[^>]*data-level="([0-4])"', page)
    }
    if not header or len(days) < 365 or not all(today - i * DAY in days for i in range(365)):
        raise ValueError("Missing or incomplete public contribution calendar")
    if max(days) != today or (today - min(days)).days + 1 != len(days):
        raise ValueError("Unexpected contribution calendar date range")
    total = int(header[1].replace(",", ""))
    if total < sum(days.values()) or not any(days.values()):
        raise ValueError("Inconsistent contribution total")
    # Include a new record even when it ended between two refreshes.
    longest = previous["longest_streak"]
    first = min(days)
    run = 0
    start, end = previous["streak_start"], previous["streak_end"]
    if start and end and date.fromisoformat(start) < first <= date.fromisoformat(end):
        run = (first - date.fromisoformat(start)).days
    for day in sorted(days):
        if day == today and not days[day]:
            break  # Yesterday's run counts until the end of today.
        run = run + 1 if days[day] else 0
        longest = max(longest, run)
    end = today if days[today] else today - DAY
    return {
        "as_of": today.isoformat(),
        "contributions": total,
        "current_streak": run,
        "longest_streak": longest,
        "streak_start": (end - (run - 1) * DAY).isoformat() if run else None,
        "streak_end": end.isoformat() if run else None,
    }


def public_count(filters):
    query = urlencode({"q": f"author:{USER} is:public {filters}", "per_page": 1})
    data = json.loads(fetch(f"https://api.github.com/search/issues?{query}"))
    if not isinstance(data, dict):
        raise ValueError("Invalid GitHub search response")
    count = data["total_count"]
    if data.get("incomplete_results") is not False or type(count) is not int or count <= 0:
        raise ValueError("Missing or incomplete public search count")
    return count


def pull_requests():
    prs = public_count("is:pr")
    merged = public_count("is:pr is:merged")
    if merged > prs:
        raise ValueError("Inconsistent public PR counts")
    return {"prs": prs, "merged_prs": merged}


def commits():
    svg = fetch(f"https://github-readme-stats.vercel.app/api?username={USER}&show=prs_merged&hide_rank=true")
    description = ElementTree.fromstring(svg).findtext("{*}desc") or ""
    match = re.search(r"Total Commits\s*\(last year\)\s*:\s*(\d+(?:,\d{3})*)(?=, |$)", description)
    if not match or not int(match[1].replace(",", "")):
        raise ValueError("Missing or inexact public commit count")
    return {"commits": int(match[1].replace(",", ""))}


def collect(today, previous):
    snapshot = previous.copy()
    sources = {
        "calendar": lambda: calendar_totals(
            fetch(f"https://github.com/users/{USER}/contributions"), today, previous
        ),
        "prs": pull_requests,
        "issues": lambda: {"issues": public_count("is:issue")},
        "commits": commits,
    }
    for source, load in sources.items():
        stamp = "as_of" if source == "calendar" else f"{source}_as_of"
        try:
            values = load()
        except (OSError, IncompleteRead, ValueError, KeyError, ElementTree.ParseError) as exc:
            snapshot.setdefault(stamp, previous["as_of"])
            print(f"::warning::Keeping {source} from {snapshot[stamp]} ({type(exc).__name__})")
        else:
            snapshot.update(values)
            snapshot[stamp] = today.isoformat()
    return snapshot


def main():
    previous = json.loads(OUTPUT.read_text(encoding="utf-8"))
    snapshot = collect(datetime.now(timezone.utc).date(), previous)
    # Finish all requests and validation before atomically replacing the last good file.
    with NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as temp:
        temp.write((json.dumps(snapshot, indent=2) + "\n").encode("utf-8"))
    Path(temp.name).replace(OUTPUT)


if __name__ == "__main__":
    main()

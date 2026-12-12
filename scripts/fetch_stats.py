"""Refresh stats.json from public pages only. No login or API key is used.

Contributions use GitHub's trailing calendar. Commits are GitHub Readme
Stats' rolling-year commit contributions, not a count across every branch.
PRs, merged PRs, issues and the longest daily streak cover all years.
"""

import json
import re
import time
from datetime import date, datetime, timedelta, timezone
from http.client import IncompleteRead
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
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


def calendar_totals(page, today):
    # Some tooltips say "100+". Use the exact header total, not a sum of tooltips.
    header = re.search(
        r'id="js-contribution-activity-description"[^>]*>\s*([\d,]+)\s+contributions?\s+in the last year',
        page,
    )
    days = {
        date.fromisoformat(day): level != "0"
        for day, level in re.findall(r'data-date="([\d-]+)"[^>]*data-level="([0-4])"', page)
    }
    if not header or not all(today - i * DAY in days for i in range(365)):
        raise ValueError("Missing or incomplete public contribution calendar")
    total = int(header[1].replace(",", ""))
    if total < sum(days.values()):
        raise ValueError("Inconsistent contribution total")
    end = today if days[today] else today - DAY
    start = end
    while days.get(start):
        start -= DAY
    # A run may have begun before GitHub's rolling calendar starts.
    return total, (end - start).days, start not in days


def card_totals(svg):
    # Visible values may be abbreviated. The accessible description has integers.
    description = ElementTree.fromstring(svg).findtext("{*}desc") or ""
    fields = {
        "commits": r"Total Commits\s*\(last year\)",
        "prs": "Total PRs",
        "merged_prs": "Total PRs Merged",
        "issues": "Total Issues",
    }
    counts = {}
    for key, label in fields.items():
        match = re.search(label + r"\s*:\s*(\d+(?:,\d{3})*)(?=, |$)", description)
        if not match:
            raise ValueError(f"Missing or inexact GitHub Readme Stats field: {key}")
        counts[key] = int(match[1].replace(",", ""))
    if not 0 < counts["merged_prs"] <= counts["prs"]:
        raise ValueError("Unavailable or inconsistent public PR counts")
    return counts


def collect(today):
    page = fetch(f"https://github.com/users/{USER}/contributions")
    contributions, recent, cropped = calendar_totals(page, today)
    streak = json.loads(fetch(f"https://streak-stats.demolab.com/?user={USER}&type=json"))
    current = streak["currentStreak"]
    length = current["length"]
    longest = streak["longestStreak"]["length"]
    if (
        streak["mode"] != "daily" or streak["excludedDays"]
        or type(length) is not int or type(longest) is not int
        or not 0 <= length <= longest or longest < 1
        or length < recent or (length > recent and not cropped)
    ):
        raise ValueError("Streak data disagree with the public calendar")
    if length:
        start, end = date.fromisoformat(current["start"]), date.fromisoformat(current["end"])
        if (end - start).days + 1 != length or end not in (today, today - DAY):
            raise ValueError("Stale or invalid streak dates")
    card = fetch(f"https://github-readme-stats.vercel.app/api?username={USER}&show=prs_merged&hide_rank=true")
    return {
        "as_of": today.isoformat(),
        "contributions": contributions,
        "current_streak": length,
        "longest_streak": longest,
        "streak_start": current["start"] if length else None,
        "streak_end": current["end"] if length else None,
        **card_totals(card),
    }


def main():
    snapshot = collect(datetime.now(timezone.utc).date())
    # Finish all requests and validation before atomically replacing the last good file.
    with NamedTemporaryFile(dir=OUTPUT.parent, delete=False) as temp:
        temp.write((json.dumps(snapshot, indent=2) + "\n").encode("utf-8"))
    Path(temp.name).replace(OUTPUT)


if __name__ == "__main__":
    main()

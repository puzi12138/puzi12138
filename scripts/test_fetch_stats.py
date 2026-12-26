"""Offline checks for calendar boundaries and partial source failures."""

import json
import unittest
from datetime import date
from unittest.mock import patch
from urllib.error import HTTPError

import fetch_stats as stats

TODAY = date(2026, 1, 1)
PREVIOUS = {
    "as_of": "2025-12-30", "contributions": 912, "current_streak": 0,
    "longest_streak": 16, "streak_start": None, "streak_end": None,
    "prs": 200, "merged_prs": 150, "issues": 30, "commits": 400,
}


def page(active, size=365):
    header = '<h2 id="js-contribution-activity-description">1,309 contributions in the last year</h2>'
    return header + "".join(
        f'<td data-date="{TODAY - i * stats.DAY}" data-level="{int(i in active)}"></td>'
        for i in range(size)
    )


def count(n):
    return json.dumps({"total_count": n, "incomplete_results": False})


class CalendarTests(unittest.TestCase):
    def calendar(self, active):
        return stats.calendar_totals(page(active), TODAY, PREVIOUS)

    def test_yesterday_survives_an_empty_today(self):
        result = self.calendar({1, 2})
        self.assertEqual(result["current_streak"], 2)
        self.assertEqual(result["streak_end"], "2025-12-31")
        self.assertEqual(result["longest_streak"], 16)

    def test_cross_year(self):
        result = self.calendar({0, 1, 2})
        self.assertEqual(result["current_streak"], 3)
        self.assertEqual(result["streak_start"], "2025-12-30")

    def test_ended_record_and_gap(self):
        result = self.calendar(range(2, 25))
        self.assertEqual(result["longest_streak"], 23)
        self.assertEqual(result["current_streak"], 0)
        self.assertIsNone(result["streak_end"])

    def test_record_started_before_calendar(self):
        previous = dict(PREVIOUS, streak_start="2024-12-31", streak_end="2025-12-31")
        result = stats.calendar_totals(page(range(365)), TODAY, previous)
        self.assertEqual(result["current_streak"], 367)

    def test_partial_calendar(self):
        with self.assertRaises(ValueError):
            stats.calendar_totals(page([], 364), TODAY, PREVIOUS)

    def test_inconsistent_total(self):
        with self.assertRaises(ValueError):
            stats.calendar_totals(page([0, 1]).replace("1,309", "1"), TODAY, PREVIOUS)

    def test_calendar_with_missing_activity_is_not_a_zero_streak(self):
        with self.assertRaises(ValueError):
            self.calendar([])

    def test_future_cells_do_not_extend_streaks(self):
        with self.assertRaises(ValueError):
            stats.calendar_totals(page([0]) + '<td data-date="2026-01-02" data-level="1"></td>',
                                  TODAY, PREVIOUS)


class SourceTests(unittest.TestCase):
    def collect(self, *responses):
        with patch.object(stats, "fetch", side_effect=responses), patch("builtins.print"):
            return stats.collect(TODAY, PREVIOUS)

    def test_stats_card_503_does_not_block_bridge(self):
        unavailable = HTTPError("https://example.invalid", 503, "offline", {}, None)
        result = self.collect(page([1, 2]), count(256), count(207), count(31), unavailable)
        self.assertEqual((result["contributions"], result["current_streak"]), (1309, 2))
        self.assertEqual((result["prs"], result["merged_prs"]), (256, 207))
        self.assertEqual(result["commits"], 400)
        self.assertEqual(result["commits_as_of"], PREVIOUS["as_of"])

    def test_broken_calendar_does_not_falsely_advance_date(self):
        result = self.collect("", count(256), count(207), count(31), "<svg/>")
        self.assertEqual(result["as_of"], PREVIOUS["as_of"])
        self.assertEqual(result["contributions"], 912)
        self.assertEqual(result["prs_as_of"], TODAY.isoformat())

    def test_pr_counts_are_one_snapshot(self):
        result = self.collect(page([1]), count(201), count(202), count(31), "invalid")
        self.assertEqual((result["prs"], result["merged_prs"]), (200, 150))
        self.assertEqual(result["issues"], 31)

    def test_incomplete_search_keeps_verified_count(self):
        result = self.collect(page([1]), count(256), count(207), '{"incomplete_results":true,"total_count":2}',
                              "<svg><desc>Total Commits (last year): 1,234</desc></svg>")
        self.assertEqual(result["issues"], 30)
        self.assertEqual(result["commits"], 1234)

    def test_offline_does_not_reset_stale_dates(self):
        previous = dict(PREVIOUS, commits_as_of="2025-12-01")
        with patch.object(stats, "fetch", side_effect=TimeoutError), patch("builtins.print"):
            result = stats.collect(TODAY, previous)
        self.assertEqual(result["commits_as_of"], "2025-12-01")
        self.assertEqual(result["as_of"], PREVIOUS["as_of"])
        self.assertEqual(result["prs"], 200)

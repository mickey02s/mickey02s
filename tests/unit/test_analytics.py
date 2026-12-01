import datetime as dt
import unittest

from tests.helpers import ROOT  # noqa: F401  (sets sys.path)
from profilekit import analytics as an

D = dt.date


def cal(mapping):
    return an.Calendar({D.fromisoformat(k): v for k, v in mapping.items()})


class CalendarTests(unittest.TestCase):
    def test_compact_round_trip_and_bounds(self):
        c = an.Calendar.from_compact("2024-12-30", [1, 0, 2, 3])
        self.assertEqual(c.count(D(2024, 12, 30)), 1)
        self.assertEqual(c.count(D(2025, 1, 2)), 3)
        self.assertEqual(c.count(D(2030, 1, 1)), 0)  # outside range
        self.assertEqual(c.total(D(2024, 12, 31), D(2025, 1, 1)), 2)  # year boundary, inclusive

    def test_empty_calendar(self):
        c = an.Calendar({})
        self.assertEqual(c.total(D(2024, 1, 1), D(2024, 12, 31)), 0)
        self.assertEqual(an.streaks(c, D(2024, 5, 1))["longest"], 0)
        self.assertEqual(an.consistency(an.window(c, D(2024, 5, 1), 365))["median_active"], 0.0)
        self.assertEqual(an.level_thresholds([0, 0]), [1, 2, 3])

    def test_window_is_inclusive(self):
        days = an.window(cal({}), D(2024, 3, 1), 30)
        self.assertEqual(len(days), 30)
        self.assertEqual(days[0][0], D(2024, 2, 1))
        self.assertEqual(days[-1][0], D(2024, 3, 1))


class LeapYearTests(unittest.TestCase):
    def test_same_day_previous_year_from_feb_29(self):
        self.assertEqual(an.same_day_previous_year(D(2024, 2, 29)), D(2023, 2, 28))
        self.assertEqual(an.same_day_previous_year(D(2025, 3, 1)), D(2024, 3, 1))

    def test_ytd_comparison_on_leap_day(self):
        c = cal({"2023-02-28": 5, "2023-03-01": 7, "2024-02-29": 2, "2024-01-01": 1})
        y = an.ytd_comparison(c, D(2024, 2, 29))
        self.assertEqual(y["current"], 3)
        self.assertEqual(y["previous_same_period"], 5)  # through Feb 28, 2023 only
        self.assertEqual(y["previous_full_year"], 12)

    def test_365_window_spanning_leap_day(self):
        days = an.window(cal({}), D(2024, 12, 31), 366)
        self.assertEqual(days[0][0], D(2024, 1, 1))

    def test_monthly_totals_feb_leap(self):
        c = cal({"2024-02-29": 4, "2024-03-01": 1})
        months = dict(an.monthly_totals(c, D(2024, 3, 1), 2))
        self.assertEqual(months, {"2024-02": 4, "2024-03": 1})


class YearOverYearTests(unittest.TestCase):
    def test_year_totals_cap_at_as_of(self):
        c = cal({"2023-05-01": 3, "2024-01-02": 4, "2024-06-01": 9})
        self.assertEqual(an.year_totals(c, D(2024, 3, 1), 2023), [(2023, 3), (2024, 4)])

    def test_growth_suppresses_small_baseline(self):
        self.assertIsNone(an.growth(100, 5)["pct"])
        self.assertEqual(an.growth(100, 5)["delta"], 95)
        self.assertEqual(an.growth(45, 30)["pct"], 50.0)
        self.assertEqual(an.growth(0, 40)["pct"], -100.0)

    def test_rolling_growth_uses_adjacent_windows(self):
        c = cal({"2024-03-01": 10, "2024-01-30": 40})
        g = an.rolling_growth(c, D(2024, 3, 1), 30)
        self.assertEqual((g["current"], g["previous"]), (10, 40))


class StreakTests(unittest.TestCase):
    def test_current_streak_tolerates_empty_today(self):
        c = cal({"2024-03-01": 1, "2024-03-02": 1, "2024-03-03": 2})
        s = an.streaks(c, D(2024, 3, 4))
        self.assertEqual(s["current"], 3)
        self.assertEqual(s["current_start"], "2024-03-01")

    def test_current_streak_broken(self):
        c = cal({"2024-03-01": 1})
        self.assertEqual(an.streaks(c, D(2024, 3, 3))["current"], 0)

    def test_longest_streak_across_leap_day_and_year(self):
        c = cal({"2024-02-28": 1, "2024-02-29": 1, "2024-03-01": 1, "2023-12-31": 1, "2024-01-01": 1})
        s = an.streaks(c, D(2024, 6, 1))
        self.assertEqual((s["longest"], s["longest_start"], s["longest_end"]), (3, "2024-02-28", "2024-03-01"))

    def test_longest_ignores_days_after_as_of(self):
        c = cal({"2024-03-01": 1, "2024-03-05": 1, "2024-03-06": 1})
        self.assertEqual(an.streaks(c, D(2024, 3, 5))["longest"], 1)


class DistributionTests(unittest.TestCase):
    def test_weekday_distribution_monday_first(self):
        c = cal({"2024-03-04": 2, "2024-03-10": 5})  # Monday, Sunday
        self.assertEqual(an.weekday_distribution(c.days(D(2024, 3, 4), D(2024, 3, 10))), [2, 0, 0, 0, 0, 0, 5])

    def test_consistency_counts_full_weeks_only(self):
        c = cal({"2024-03-01": 4, "2024-02-20": 2})
        res = an.consistency(an.window(c, D(2024, 3, 1), 365))
        self.assertEqual((res["active_days"], res["weeks"], res["active_weeks"], res["median_active"]), (2, 52, 2, 3.0))

    def test_levels_quartiles(self):
        th = an.level_thresholds([1, 2, 3, 4, 5, 6, 7, 8])
        self.assertEqual([an.level(c, th) for c in (0, 1, 3, 5, 8)], [0, 1, 1, 2, 4])


if __name__ == "__main__":
    unittest.main()

"""Run with .venv/bin/python -m unittest discover -s tests -v."""

import contextlib
import io
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pandas as pd

from scripts import question_two as q2


class QuestionTwoTests(unittest.TestCase):
    def test_existing_haul_boundaries(self):
        bands = pd.cut(pd.Series([31, 499, 500, 1249, 1250, 5095]),
                       q2.HAUL_EDGES, labels=q2.HAUL_LABELS, right=False)
        self.assertEqual(bands.tolist(), ["Short", "Short", "Medium", "Medium", "Long", "Long"])

    def test_weighted_baseline_uses_counts_and_preserves_zero_bands(self):
        daily = pd.DataFrame([
            ("2025-01-01", 1, "Short", 10), ("2025-01-01", 1, "Medium", 10),
            ("2025-01-02", 1, "Short", 30), ("2025-01-01", 2, "Long", 20),
            ("2025-01-08", 1, "Short", 100), ("2025-01-09", 1, "Medium", 10),
            ("2025-01-08", 2, "Long", 30), ("2025-01-09", 2, "Long", 40),
        ], columns=["FlightDate", "OriginAirportID", "Haul", "scheduled"])
        daily["FlightDate"] = pd.to_datetime(daily["FlightDate"])
        airports = pd.DataFrame({"OriginAirportID": [1, 2], "Origin": ["AAA", "BBB"]})
        windows = pd.DataFrame({"holiday": ["Example"]})
        matches = pd.DataFrame([
            ("primary", "Example", pd.Timestamp(h), pd.Timestamp(c), .5)
            for h in ["2025-01-01", "2025-01-02"]
            for c in ["2025-01-08", "2025-01-09"]
        ], columns=["variant", "holiday", "holiday_date", "control_date", "weight"])
        result = q2.profiles(daily, airports, windows, matches)
        short = result.loc[result["OriginAirportID"].eq(1) & result["Haul"].eq("Short")].iloc[0]
        self.assertAlmostEqual(short["holiday_share"], .8)
        # Daily baseline shares are 100% and 0%, but the count-weighted share is 100/110.
        self.assertAlmostEqual(short["baseline_share"], 100 / 110)
        self.assertAlmostEqual(short["location_quotient"], 1.4)
        self.assertEqual(result["holiday_flights"].sum(), 70)
        self.assertEqual(len(result), 6)
        self.assertEqual(result.loc[result["OriginAirportID"].eq(1) & result["Haul"].eq("Long"),
                                    "holiday_flights"].iloc[0], 0)

    def test_controls_match_weekdays_and_avoid_all_expanded_windows(self):
        windows = q2.holiday_windows()
        matches = q2.control_calendar(windows)
        self.assertTrue(matches["holiday_date"].dt.day_of_week.eq(matches["control_date"].dt.day_of_week).all())
        self.assertTrue(matches.groupby(["variant", "holiday", "holiday_date"])["weight"].sum().eq(1).all())
        self.assertTrue(matches["offset_days"].abs().le(56).all())
        for row in windows.itertuples():
            self.assertFalse(matches["control_date"].between(row.start - pd.Timedelta(days=2),
                                                           row.end + pd.Timedelta(days=2)).any())
        primary = matches.loc[matches["variant"].eq("primary")]
        self.assertTrue(primary.loc[primary["holiday"].eq("New Year"), "offset_days"].gt(0).all())
        self.assertTrue(primary.loc[primary["holiday"].eq("Christmas"), "offset_days"].lt(0).all())

    def test_audit_reconciles_valid_year_and_rejects_corrupt_records(self):
        with tempfile.TemporaryDirectory(prefix="q2-test-") as temporary:
            base = Path(temporary)
            raw = base / "raw"
            raw.mkdir()
            january = None
            for month in range(1, 13):
                first = pd.Timestamp(2025, month, 1)
                dates = pd.date_range(first, first + pd.offsets.MonthEnd(0))
                frame = pd.DataFrame({
                    "Year": 2025, "Month": month, "DayOfWeek": dates.day_of_week + 1,
                    "FlightDate": dates.strftime("%Y-%m-%d"), "Reporting_Airline": "AA",
                    "Flight_Number_Reporting_Airline": 1, "CRSDepTime": 900,
                    "OriginAirportID": 1, "Origin": "AAA", "OriginCityName": "Example A, XX",
                    "OriginState": "XX", "DestAirportID": 2, "Dest": "BBB", "Distance": 500,
                    "Cancelled": 0, "Diverted": 0,
                })
                frame.to_csv(raw / f"source_2025_{month}.csv", index=False)
                if month == 1:
                    january = frame.copy()
            with contextlib.redirect_stdout(io.StringIO()):
                daily, audit, _, _ = q2.read_and_audit(raw, base / "valid")
            self.assertEqual(daily["scheduled"].sum(), 365)
            self.assertEqual(audit["raw_rows"].sum(), 365)
            corruptions = {
                "duplicate": pd.concat([january, january.iloc[[0]]], ignore_index=True),
                "distance": january.assign(Distance=0),
                "date": january.assign(FlightDate="invalid"),
            }
            for name, invalid in corruptions.items():
                with self.subTest(name=name):
                    invalid.to_csv(raw / "source_2025_1.csv", index=False)
                    with self.assertRaises(ValueError), contextlib.redirect_stdout(io.StringIO()):
                        q2.read_and_audit(raw, base / name)
                    self.assertTrue((base / name / "q2_invalid_month_01.csv").exists())


if __name__ == "__main__":
    unittest.main()

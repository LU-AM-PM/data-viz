"""Audited, local-file preparation for the Question 2 notebook section.

Raw files are never edited. Airport activity means scheduled origin departures,
including cancellations and diversions, within the reporting-carrier dataset.
"""

from pathlib import Path

import numpy as np
import pandas as pd

HAUL_LABELS = ["Short", "Medium", "Long"]
HAUL_EDGES = [0, 500, 1250, np.inf]  # Same left-closed boundaries as Question 1.
HOLIDAY_SOURCE = "https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/#url=2025"
MIN_FLIGHTS = 100


def holiday_windows():
    """Inclusive, analyst-chosen travel windows; dates are not BTS classifications."""
    rows = [
        ("New Year", "2025-01-01", "2025-01-01", "2025-01-05",
         "Available New Year/return period only; December 2024 is unavailable."),
        ("Memorial Day", "2025-05-26", "2025-05-22", "2025-05-27",
         "Thursday before the Monday holiday through Tuesday return travel."),
        ("Independence Day", "2025-07-04", "2025-07-02", "2025-07-07",
         "Wednesday before the Friday holiday through Monday return travel."),
        ("Labor Day", "2025-09-01", "2025-08-28", "2025-09-02",
         "Thursday before the Monday holiday through Tuesday return travel."),
        ("Thanksgiving", "2025-11-27", "2025-11-25", "2025-12-01",
         "Tuesday before Thanksgiving through the following Monday."),
        ("Christmas", "2025-12-25", "2025-12-20", "2025-12-28",
         "Weekend before Christmas through the following Sunday; excludes New Year 2026."),
    ]
    out = pd.DataFrame(rows, columns=["holiday", "holiday_date", "start", "end", "rationale"])
    for column in ["holiday_date", "start", "end"]:
        out[column] = pd.to_datetime(out[column])
    out["days"] = (out["end"] - out["start"]).dt.days + 1
    return out


def read_and_audit(raw_dir, output_dir):
    """Read one month at a time, fail on unresolved eligibility/key problems.

    A composite-key collision is investigated rather than silently deduplicated.
    Problem records are exported before a failure. Unrelated arrival fields are
    deliberately not used to exclude scheduled airport activity.
    """
    raw_dir, output_dir = Path(raw_dir), Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    columns = [
        "Year", "Month", "DayOfWeek", "FlightDate", "Reporting_Airline",
        "Flight_Number_Reporting_Airline", "CRSDepTime", "OriginAirportID",
        "Origin", "OriginCityName", "OriginState", "DestAirportID", "Dest",
        "Distance", "Cancelled", "Diverted",
    ]
    key = ["FlightDate", "Reporting_Airline", "Flight_Number_Reporting_Airline",
           "OriginAirportID", "DestAirportID", "CRSDepTime"]
    numeric = ["Year", "Month", "DayOfWeek", "Flight_Number_Reporting_Airline",
               "CRSDepTime", "OriginAirportID", "DestAirportID", "Distance",
               "Cancelled", "Diverted"]
    audits, daily_parts, metadata, endpoint_parts, carrier_parts, warnings = [], [], [], [], [], []
    reference_schema = None
    for month in range(1, 13):
        paths = list(raw_dir.glob(f"*2025_{month}.csv"))
        if len(paths) != 1:
            raise ValueError(f"Expected exactly one local raw file for month {month}: {paths}")
        path = paths[0]
        schema = list(pd.read_csv(path, nrows=0).columns)
        if reference_schema is None:
            reference_schema = schema
        if schema != reference_schema:
            raise ValueError(f"Unexpected schema difference in {path.name}")
        missing = set(columns) - set(schema)
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        frame = pd.read_csv(path, usecols=columns, low_memory=False)
        frame["source_row"] = np.arange(len(frame)) + 2  # CSV header is row 1.
        normalizations = 0
        for column in ["Reporting_Airline", "Origin", "Dest", "OriginState"]:
            original = frame[column].astype("string")
            cleaned = original.str.strip().str.upper()
            normalizations += int(original.ne(cleaned).fillna(False).sum())
            frame[column] = cleaned
        for column in numeric:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame["FlightDate"] = pd.to_datetime(frame["FlightDate"], format="%Y-%m-%d", errors="coerce")
        day = frame["FlightDate"]
        time = frame["CRSDepTime"]
        conditions = {
            "invalid_date_or_month": day.isna() | day.dt.year.ne(2025) | day.dt.month.ne(month)
                | frame["Year"].ne(2025) | frame["Month"].ne(month),
            "weekday_mismatch": frame["DayOfWeek"].ne(day.dt.day_of_week + 1),
            "invalid_distance": frame["Distance"].isna() | ~np.isfinite(frame["Distance"])
                | frame["Distance"].le(0),
            "invalid_airport_code": ~frame["Origin"].str.fullmatch(r"[A-Z]{3}", na=False)
                | ~frame["Dest"].str.fullmatch(r"[A-Z]{3}", na=False),
            "missing_airport_labels": frame["OriginCityName"].isna()
                | frame["OriginCityName"].astype("string").str.strip().eq("").fillna(True)
                | ~frame["OriginState"].str.fullmatch(r"[A-Z]{2}", na=False),
            "invalid_airport_id": frame[["OriginAirportID", "DestAirportID"]].isna().any(axis=1)
                | frame[["OriginAirportID", "DestAirportID"]].le(0).any(axis=1)
                | frame[["OriginAirportID", "DestAirportID"]].mod(1).ne(0).any(axis=1),
            "invalid_flags": ~frame["Cancelled"].isin([0, 1]) | ~frame["Diverted"].isin([0, 1])
                | (frame["Cancelled"].eq(1) & frame["Diverted"].eq(1)),
            "invalid_flight_identifier": frame["Reporting_Airline"].isna()
                | ~frame["Reporting_Airline"].str.fullmatch(r"[A-Z0-9]{2}", na=False)
                | frame["Flight_Number_Reporting_Airline"].isna()
                | frame["Flight_Number_Reporting_Airline"].le(0)
                | frame["Flight_Number_Reporting_Airline"].mod(1).ne(0),
            "invalid_scheduled_clock": time.isna() | time.mod(1).ne(0)
                | ~(((time // 100).between(0, 23) & (time % 100).between(0, 59)) | time.eq(2400)),
            "duplicate_key_rows": frame.duplicated(key, keep=False),
        }
        problems = pd.DataFrame(conditions, index=frame.index)
        bad = problems.any(axis=1)
        first_day = pd.Timestamp(year=2025, month=month, day=1)
        dates = pd.date_range(first_day, first_day + pd.offsets.MonthEnd(0), freq="D")
        missing_days = dates.difference(pd.DatetimeIndex(day.dropna().unique()))
        audit = dict(month=month, file=path.name, raw_rows=len(frame),
                     first_date=day.min(), last_date=day.max(), source_columns=len(schema),
                     missing_calendar_days=len(missing_days), string_normalizations=normalizations,
                     cancelled=int(frame["Cancelled"].eq(1).sum()),
                     diverted=int(frame["Diverted"].eq(1).sum()),
                     **{name: int(mask.sum()) for name, mask in conditions.items()})
        audits.append(audit)
        pd.DataFrame(audits).to_csv(output_dir / "q2_monthly_audit.csv", index=False)
        if bad.any() or len(missing_days):
            if bad.any():
                frame.loc[bad].join(problems.loc[bad].add_prefix("flag_")).to_csv(
                    output_dir / f"q2_invalid_month_{month:02d}.csv", index=False)
            raise ValueError(f"Month {month}: unresolved audit failures; inspect q2_monthly_audit.csv.")
        same_airport = frame["OriginAirportID"].eq(frame["DestAirportID"])
        if same_airport.any():
            warnings.append(frame.loc[same_airport].assign(reason="same origin/destination; retained"))
        frame["Haul"] = pd.cut(frame["Distance"], HAUL_EDGES, labels=HAUL_LABELS, right=False)
        assert frame["Haul"].notna().all()
        daily_parts.append(frame.groupby(["FlightDate", "OriginAirportID", "Haul"], observed=True)
                           .agg(scheduled=("Distance", "size"), cancelled=("Cancelled", "sum"),
                                diverted=("Diverted", "sum")).reset_index())
        metadata.append(frame[["OriginAirportID", "Origin", "OriginCityName", "OriginState"]].drop_duplicates())
        endpoint_parts.extend([
            frame[["OriginAirportID", "Origin"]].drop_duplicates().rename(
                columns={"OriginAirportID": "airport_id", "Origin": "code"}),
            frame[["DestAirportID", "Dest"]].drop_duplicates().rename(
                columns={"DestAirportID": "airport_id", "Dest": "code"}),
        ])
        carrier_parts.append(frame.groupby("Reporting_Airline", observed=True).size())
        print(f"Month {month:02d}: {len(frame):,} scheduled flights; audit passed.", flush=True)
    daily = pd.concat(daily_parts, ignore_index=True)
    audit = pd.DataFrame(audits)
    airports = pd.concat(metadata).drop_duplicates()
    endpoints = pd.concat(endpoint_parts).drop_duplicates()
    if endpoints.groupby("airport_id")["code"].nunique().gt(1).any() or endpoints.groupby("code")["airport_id"].nunique().gt(1).any():
        endpoints.to_csv(output_dir / "q2_airport_mapping_conflicts.csv", index=False)
        raise ValueError("Airport code/ID mapping is not one-to-one; investigate before joining.")
    # City/state labels must be unique for an origin ID; do not choose a label arbitrarily.
    if airports.duplicated("OriginAirportID").any():
        airports.to_csv(output_dir / "q2_airport_label_conflicts.csv", index=False)
        raise ValueError("Airport label conflict; inspect exported metadata.")
    if warnings:
        pd.concat(warnings).to_csv(output_dir / "q2_retained_unusual_records.csv", index=False)
    else:
        pd.DataFrame(columns=columns + ["source_row", "reason"]).to_csv(
            output_dir / "q2_retained_unusual_records.csv", index=False)
    carriers = pd.concat(carrier_parts).groupby(level=0).sum().rename("scheduled").reset_index()
    assert int(daily["scheduled"].sum()) == int(audit["raw_rows"].sum())
    assert int(daily["cancelled"].sum()) == int(audit["cancelled"].sum())
    assert int(daily["diverted"].sum()) == int(audit["diverted"].sum())
    assert daily["FlightDate"].nunique() == 365
    for name, table in [("q2_daily_airport_haul", daily), ("q2_airports", airports),
                        ("q2_carrier_coverage", carriers)]:
        table.to_csv(output_dir / f"{name}.csv", index=False)
    return daily, audit, airports, carriers


def control_calendar(windows):
    """Four same-weekday controls per holiday date, within 56 days and 2025.

    Prefer two before/two after; fill unavailable sides with nearest eligible
    dates. Controls exclude every expanded study window, other federal holidays
    +/- two days, Jan 1-7, and Dec 20-31. Boundary comparisons are one-sided.
    """
    calendar = pd.date_range("2025-01-01", "2025-12-31")
    blocked = pd.Series(False, index=calendar)
    for row in windows.itertuples():
        blocked.loc[(calendar >= row.start - pd.Timedelta(days=2))
                    & (calendar <= row.end + pd.Timedelta(days=2))] = True
    for date in ["2025-01-20", "2025-02-17", "2025-06-19", "2025-10-13", "2025-11-11"]:
        blocked.loc[np.abs((calendar - pd.Timestamp(date)).days) <= 2] = True
    blocked.loc[(calendar <= "2025-01-07") | (calendar >= "2025-12-20")] = True
    available = calendar[~blocked.to_numpy()]
    rows = []
    for variant, extension in [("primary", 0), ("expanded_2_days", 2)]:
        for row in windows.itertuples():
            start = max(pd.Timestamp("2025-01-01"), row.start - pd.Timedelta(days=extension))
            end = min(pd.Timestamp("2025-12-31"), row.end + pd.Timedelta(days=extension))
            for target in pd.date_range(start, end):
                candidates = available[(available.day_of_week == target.day_of_week)
                                       & (abs((available - target).days) <= 56)]
                before = sorted(candidates[candidates < target], reverse=True)[:2]
                after = sorted(candidates[candidates > target])[:2]
                selected = before + after
                remaining = sorted(set(candidates) - set(selected), key=lambda d: (abs((d - target).days), d))
                selected += remaining[:4 - len(selected)]
                if len(selected) != 4:
                    raise ValueError(f"Insufficient matched controls for {target}")
                for control in sorted(selected):
                    rows.append(dict(variant=variant, holiday=row.holiday, holiday_date=target,
                                     control_date=control, weight=0.25,
                                     offset_days=(control - target).days))
    matches = pd.DataFrame(rows)
    assert (matches["holiday_date"].dt.day_of_week == matches["control_date"].dt.day_of_week).all()
    assert not matches["control_date"].isin(calendar[blocked.to_numpy()]).any()
    assert matches.groupby(["variant", "holiday", "holiday_date"])["weight"].sum().eq(1).all()
    return matches


def profiles(daily, airports, windows, matches, variant="primary"):
    """Compare haul composition with the network and weekday-matched own baseline.

    Control weights sum to one equivalent day per holiday day. Reused control
    dates retain their documented weights. Baseline shares are computed from
    weighted counts, never by averaging percentages.
    """
    selected = matches.loc[matches["variant"].eq(variant)]
    results = []
    ids = airports["OriginAirportID"].sort_values()
    grid = pd.MultiIndex.from_product([ids, HAUL_LABELS], names=["OriginAirportID", "Haul"])
    for row in windows.itertuples():
        pairs = selected.loc[selected["holiday"].eq(row.holiday)]
        target_days = pairs["holiday_date"].drop_duplicates()
        weights = pairs.groupby("control_date")["weight"].sum()
        h = daily.loc[daily["FlightDate"].isin(target_days)].groupby(
            ["OriginAirportID", "Haul"], observed=True)["scheduled"].sum().reindex(grid, fill_value=0)
        b = daily.loc[daily["FlightDate"].isin(weights.index)].copy()
        b["weighted"] = b["scheduled"] * b["FlightDate"].map(weights)
        b = b.groupby(["OriginAirportID", "Haul"], observed=True)["weighted"].sum().reindex(grid, fill_value=0)
        out = pd.DataFrame({"holiday_flights": h, "baseline_equiv_flights": b}).reset_index()
        out["holiday_total"] = out.groupby("OriginAirportID")["holiday_flights"].transform("sum")
        out["baseline_equiv_total"] = out.groupby("OriginAirportID")["baseline_equiv_flights"].transform("sum")
        out["holiday_share"] = out["holiday_flights"] / out["holiday_total"].replace(0, np.nan)
        out["baseline_share"] = out["baseline_equiv_flights"] / out["baseline_equiv_total"].replace(0, np.nan)
        out["network_share"] = out.groupby("Haul", observed=True)["holiday_flights"].transform("sum") / out["holiday_flights"].sum()
        out["location_quotient"] = out["holiday_share"] / out["network_share"].replace(0, np.nan)
        out["share_change_pp"] = 100 * (out["holiday_share"] - out["baseline_share"])
        out["holiday"] = row.holiday
        out["variant"] = variant
        out["window_days"] = len(target_days)
        out["control_dates"] = len(weights)
        out["eligible"] = out["holiday_total"].ge(MIN_FLIGHTS) & out["baseline_equiv_total"].ge(MIN_FLIGHTS)
        out = out.merge(airports, on="OriginAirportID", how="left", validate="many_to_one")
        for total, share in [("holiday_total", "holiday_share"), ("baseline_equiv_total", "baseline_share")]:
            sums = out.groupby("OriginAirportID")[share].sum()
            positive = out.groupby("OriginAirportID")[total].first().gt(0)
            assert np.allclose(sums.loc[positive], 1)
        assert np.isclose(out["holiday_flights"].sum(), h.sum())
        results.append(out)
    return pd.concat(results, ignore_index=True)

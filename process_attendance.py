"""Turns the log of an attendance machine into a daily report (JSON and Excel).

Each line of the log looks like this, with the time in Unix seconds:
    101 Abdul Karim 1760497200 Device Gate-A
"""
import argparse
import json
import sys
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

REPEAT_SECONDS = 60  # A second punch within a minute is the same visit


def parse_line(line):
    """Reads one log line. Raises ValueError with the reason if the line is not usable."""
    parts = line.split()
    if not parts[0].isdecimal():
        raise ValueError("employee ID is missing")

    # The time is the first 10-digit number after the ID. The name is before it, the device after it.
    index = next((i for i, part in enumerate(parts) if i > 0 and part.isdecimal() and len(part) == 10), None)
    if index is None:
        raise ValueError("time is missing or not in Unix seconds")
    name = " ".join(part for part in parts[1:index] if part != "Device")
    if not name:
        raise ValueError("name is missing")
    device = " ".join(parts[index + 1:])
    if not device:
        raise ValueError("device is missing")
    return {"employee_id": int(parts[0]), "name": name, "timestamp": int(parts[index]), "device": device}


def read_log(lines):
    """Returns the good rows, and a (line number, reason) pair for every line that was skipped."""
    rows, errors = [], []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            rows.append(parse_line(line))
        except ValueError as error:
            errors.append((number, str(error)))
    return rows, errors


def remove_repeats(punches):
    """Keeps the first punch when an employee punches again within REPEAT_SECONDS."""
    punches = punches.sort_values(["employee_id", "timestamp"])
    gap = punches.groupby("employee_id")["timestamp"].diff()
    return punches[gap.isna() | (gap > REPEAT_SECONDS)]


def shift_time(day, clock, day_start):
    """The moment of a shift time. A time before day_start belongs to the next calendar day (night shift)."""
    return datetime.combine(day, clock) + timedelta(days=int(clock < day_start))


def summarize(rows, zone, late_after, leave_from, day_start):
    """Makes one row per employee per day."""
    punches = remove_repeats(pd.DataFrame(rows))
    # The log has no time zone, so convert to the office's own time. Never use the time of the computer.
    local = pd.to_datetime(punches["timestamp"], unit="s", utc=True).dt.tz_convert(zone).dt.tz_localize(None)
    start = timedelta(hours=day_start.hour, minutes=day_start.minute)
    punches = punches.assign(local=local, date=(local - start).dt.date)

    report = []
    for (employee_id, day), group in punches.groupby(["employee_id", "date"]):
        first, last = group["local"].min(), group["local"].max()
        minutes = int(group["timestamp"].max() - group["timestamp"].min()) // 60
        only_one = len(group) == 1  # Nobody knows when this person left, so do not call it an early exit
        report.append({
            "date": day.isoformat(),
            "emp_code": str(employee_id),
            "name": group["name"].iloc[0],
            "first_punch": first.strftime("%H:%M"),
            "last_punch": last.strftime("%H:%M"),
            "total_punches": len(group),
            "working_hours": f"{minutes // 60:02d}:{minutes % 60:02d}",
            "late_entry": int(first > shift_time(day, late_after, day_start)),
            "early_exit": int(not only_one and last < shift_time(day, leave_from, day_start)),
            "missing_punch": int(only_one),
        })
    return sorted(report, key=lambda row: (row["date"], int(row["emp_code"])))


def save_json(report, path):
    by_date = {}
    for row in report:
        by_date.setdefault(row["date"], []).append({key: value for key, value in row.items() if key != "date"})
    path.write_text(json.dumps(by_date, indent=4, ensure_ascii=False), encoding="utf-8")


def save_excel(report, path):
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        pd.DataFrame(report).to_excel(writer, sheet_name="Attendance", index=False, freeze_panes=(1, 0))
        sheet = writer.sheets["Attendance"]
        for column in sheet.columns:
            sheet.column_dimensions[column[0].column_letter].width = max(len(str(cell.value)) for cell in column) + 3
        sheet.auto_filter.ref = sheet.dimensions


def clock(text):
    try:
        return datetime.strptime(text, "%H:%M").time()
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}' is not a time like 09:30") from None


def zone_name(text):
    try:
        ZoneInfo(text)
    except (KeyError, ValueError, OSError):
        raise argparse.ArgumentTypeError(f"'{text}' is not a time zone like Asia/Dhaka") from None
    return text


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Make a daily attendance report from a log file.")
    parser.add_argument("log", type=Path, help="the log file of the attendance machine")
    parser.add_argument("--output", type=Path, default=Path("output"), help="folder for the reports (default: output)")
    parser.add_argument("--timezone", type=zone_name, default="Asia/Dhaka", help="time zone of the office (default: Asia/Dhaka)")
    parser.add_argument("--late-after", type=clock, default=time(9, 30), help="a first punch after this is late (default: 09:30)")
    parser.add_argument("--leave-from", type=clock, default=time(17, 0), help="a last punch before this is early (default: 17:00)")
    parser.add_argument("--day-start", type=clock, default=time(0, 0), help="when a work day begins; use 12:00 for night shifts (default: 00:00)")
    options = parser.parse_args(arguments)

    try:
        with options.log.open(encoding="utf-8-sig") as file:
            rows, errors = read_log(file)
    except (OSError, UnicodeDecodeError) as error:
        print(f"Cannot read {options.log}: {error}", file=sys.stderr)
        return 1

    for number, reason in errors:
        print(f"Skipped line {number}: {reason}")
    if not rows:
        print("No usable line found, so no report was made.", file=sys.stderr)
        return 1

    report = summarize(rows, options.timezone, options.late_after, options.leave_from, options.day_start)
    options.output.mkdir(parents=True, exist_ok=True)
    save_json(report, options.output / "attendance_summary.json")
    save_excel(report, options.output / "attendance_summary.xlsx")

    print(f"Punches read: {len(rows)}, lines skipped: {len(errors)}")
    print(f"Late: {sum(row['late_entry'] for row in report)}, early exit: {sum(row['early_exit'] for row in report)}, "
          f"missing punch: {sum(row['missing_punch'] for row in report)}")
    print(f"Saved {len(report)} rows in {options.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

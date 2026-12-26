import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, time
from io import StringIO
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
from process_attendance import main, parse_line, read_log, summarize  # noqa: E402


def punch(text, employee_id=101, name="Abdul Karim", device="Device Gate-A"):
    """A log line for a moment in Dhaka time."""
    moment = datetime.fromisoformat(text).replace(tzinfo=ZoneInfo("Asia/Dhaka"))
    return f"{employee_id} {name} {int(moment.timestamp())} {device}"


def report(*lines, late_after=time(9, 30), leave_from=time(17, 0), day_start=time(0, 0)):
    return summarize(read_log(lines)[0], "Asia/Dhaka", late_after, leave_from, day_start)


class ReadingTests(unittest.TestCase):
    def test_reads_every_part_of_a_line(self):
        self.assertEqual(parse_line("101 Abdul Karim 1760497200 Device Gate-A"),
                         {"employee_id": 101, "name": "Abdul Karim", "timestamp": 1760497200, "device": "Device Gate-A"})

    def test_a_device_can_be_a_number(self):
        self.assertEqual(parse_line("101 Karim 1760497200 Device 2")["device"], "Device 2")
        self.assertEqual(parse_line("101 Karim 1760497200 2")["device"], "2")

    def test_bad_lines_are_skipped_with_their_line_number(self):
        rows, errors = read_log(["101 Karim 1760497200 Gate", "", "Karim 1760497200 Gate", "104 Mitu", "101",
                                 "101 1760497200 Gate", "101 Karim 1760497200", "101 Karim 1760497200000 Gate"])
        self.assertEqual(len(rows), 1)
        self.assertEqual([number for number, _ in errors], [3, 4, 5, 6, 7, 8])
        self.assertEqual(errors[0][1], "employee ID is missing")
        self.assertEqual(errors[3][1], "name is missing")
        self.assertEqual(errors[4][1], "device is missing")


class SummaryTests(unittest.TestCase):
    def test_a_normal_day_in_office_time(self):
        self.assertEqual(report(punch("2025-10-15 17:20:00"), punch("2025-10-15 09:00:00")), [{
            "date": "2025-10-15", "emp_code": "101", "name": "Abdul Karim", "first_punch": "09:00", "last_punch": "17:20",
            "total_punches": 2, "working_hours": "08:20", "late_entry": 0, "early_exit": 0, "missing_punch": 0}])

    def test_late_and_early_limits(self):
        for first, last, late, early in [("09:30:00", "17:00:00", 0, 0), ("09:30:01", "16:59:59", 1, 1)]:
            row = report(punch(f"2025-10-15 {first}"), punch(f"2025-10-15 {last}"))[0]
            self.assertEqual((row["late_entry"], row["early_exit"]), (late, early))

    def test_every_minute_is_counted(self):
        for minutes in range(2, 720):
            row = report(punch("2025-10-15 08:00:00"), punch(f"2025-10-15 {8 + minutes // 60:02d}:{minutes % 60:02d}:00"))[0]
            self.assertEqual(row["working_hours"], f"{minutes // 60:02d}:{minutes % 60:02d}")

    def test_one_punch_is_missing_and_not_an_early_exit(self):
        row = report(punch("2025-10-15 09:10:00"))[0]
        self.assertEqual((row["missing_punch"], row["early_exit"], row["working_hours"]), (1, 0, "00:00"))

    def test_repeated_punches_count_once(self):
        row = report(punch("2025-10-15 09:00:00"), punch("2025-10-15 09:00:00"), punch("2025-10-15 09:00:20", device="Gate-B"))[0]
        self.assertEqual((row["total_punches"], row["missing_punch"]), (1, 1))

    def test_employees_do_not_hide_each_other(self):
        rows = report(punch("2025-10-15 09:00:00"), punch("2025-10-15 09:00:10", employee_id=9, name="Salma"))
        self.assertEqual([row["emp_code"] for row in rows], ["9", "101"])

    def test_night_shift_is_one_day(self):
        night = {"late_after": time(22, 15), "leave_from": time(6, 0), "day_start": time(12, 0)}
        rows = report(punch("2025-10-15 22:00:00"), punch("2025-10-16 06:05:00"), **night)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["date"], rows[0]["working_hours"], rows[0]["late_entry"], rows[0]["early_exit"]),
                         ("2025-10-15", "08:05", 0, 0))
        late = report(punch("2025-10-16 00:30:00"), punch("2025-10-16 05:00:00"), **night)[0]
        self.assertEqual((late["date"], late["late_entry"], late["early_exit"]), ("2025-10-15", 1, 1))


class CommandTests(unittest.TestCase):
    def run_main(self, *arguments):
        self.out, self.err = StringIO(), StringIO()
        with redirect_stdout(self.out), redirect_stderr(self.err):
            return main([str(argument) for argument in arguments])

    def test_writes_both_reports(self):
        with tempfile.TemporaryDirectory() as folder:
            log, output = Path(folder, "a.log"), Path(folder, "new", "reports")
            log.write_text("\n".join([punch("2025-10-15 09:00:00", name="করিম"), punch("2025-10-15 18:00:00", name="করিম"), "104 Mitu"]), encoding="utf-8")
            self.assertEqual(self.run_main(log, "--output", output), 0)
            saved = json.loads((output / "attendance_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["2025-10-15"][0]["name"], "করিম")
            sheet = pd.read_excel(output / "attendance_summary.xlsx")
            self.assertEqual((len(sheet), sheet["working_hours"][0]), (1, "09:00"))
            self.assertIn("Skipped line 3", self.out.getvalue())
            self.assertNotIn("Mitu", self.out.getvalue())

    def test_explains_what_is_wrong(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(self.run_main(Path(folder, "none.log")), 1)
            self.assertIn("Cannot read", self.err.getvalue())
            empty = Path(folder, "empty.log")
            empty.write_text("", encoding="utf-8")
            self.assertEqual(self.run_main(empty), 1)
            for option, value in [("--timezone", "Dhaka"), ("--late-after", "9.30")]:
                with self.assertRaises(SystemExit):
                    self.run_main(empty, option, value)
                self.assertIn(value, self.err.getvalue())


if __name__ == "__main__":
    unittest.main()

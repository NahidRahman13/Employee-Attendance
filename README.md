# Employee Attendance Report

A Python script that turns the raw log of an attendance machine into a clean daily report in Excel and JSON. It shows when each employee came and left, the time in between, and who was late, left early or forgot to punch.

## Example

The machine writes one line per punch: employee ID, name, time in Unix seconds, and device.

```
101 Abdul Karim 1760237772 Device Gate-A
103 Rafi Hasan 1760238751 Device 2
```

The report has one row per employee per day. These rows come from [sample.log](sample.log), which contains made-up people:

| date | emp_code | name | first_punch | last_punch | total_punches | working_hours | late_entry | early_exit | missing_punch |
|---|---|---|---|---|---|---|---|---|---|
| 2025-10-12 | 101 | Abdul Karim | 08:56 | 17:21 | 4 | 08:25 | 0 | 0 | 0 |
| 2025-10-12 | 102 | Salma Akter | 09:41 | 18:04 | 2 | 08:23 | 1 | 0 | 0 |
| 2025-10-12 | 103 | Rafi Hasan | 09:12 | 16:20 | 2 | 07:07 | 0 | 1 | 0 |
| 2025-10-13 | 103 | Rafi Hasan | 09:05 | 09:05 | 1 | 00:00 | 0 | 0 | 1 |

## Run it

You need Python 3.10 or newer.

```
git clone https://github.com/NahidRahman13/Employee-Attendance.git
cd Employee-Attendance
pip install -r requirements.txt
python process_attendance.py sample.log
```

The reports are saved as `output/attendance_summary.xlsx` and `output/attendance_summary.json`.

## Options

| Option | Default | Meaning |
|---|---|---|
| `--late-after` | `09:30` | A first punch after this time is late |
| `--leave-from` | `17:00` | A last punch before this time is an early exit |
| `--timezone` | `Asia/Dhaka` | Time zone of the office |
| `--day-start` | `00:00` | When a work day begins |
| `--output` | `output` | Folder for the reports |

For a night shift from 22:00 to 06:00, start the day at noon, so both punches count as one day:

```
python process_attendance.py night.log --day-start 12:00 --late-after 22:15 --leave-from 06:00
```

## How it handles difficult data

- **Damaged lines** are skipped, and the script prints the line number and the reason.
- **Time zone:** times are always converted to the office's time zone, so the report is the same on every computer.
- **Repeated punches** by one employee within a minute count as one.
- **A single punch** is marked as `missing_punch`, not as an early exit, because nobody knows when the person left.

## Tests

```
python -m unittest discover tests
```

## Limitations

- `working_hours` is the time between the first and last punch, so breaks are included.
- One run uses the same shift times for all employees.
- Weekends, holidays and days without any punch are not reported.

Real attendance logs contain personal data. `.gitignore` keeps every `.log` file except the sample out of Git.

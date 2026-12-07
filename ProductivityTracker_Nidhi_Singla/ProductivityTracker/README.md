# Personal Productivity Tracker

**Capstone - Python Productivity Management System**  
Author: Nidhi Singla

One Python application that lets a user **manage tasks**, **store them in JSON**, **analyse productivity
with Pandas** and **generate charts with Matplotlib** - all from a single menu (`main.py`).

## Features
| Phase | Feature | Where |
|-------|---------|-------|
| 1 | Plan: fields, categories, priority rules, storage design | `docs/PLAN.md`, `tracker/models.py` |
| 2 | Add / update / complete / delete / search / display, JSON storage, CSV export, input validation | `tracker/manager.py`, `tracker/storage.py` |
| 3 | Completion rate, on-time rate, category/priority stats, weekly trend, 6 charts, auto-insights | `tracker/analysis.py`, `tracker/charts.py` |
| 4 | 36 unit tests (valid / invalid / boundary) and layered exception handling | `tests/test_tracker.py`, `tracker/exceptions.py` |
| 5 | Report, output traces, charts, documentation | `Final_Report.pdf`, `outputs/` |

## Requirements
- Python 3.9+
- `pip install pandas matplotlib`

## How to run
```bash
python main.py            # interactive menu (creates sample data on first run)
python main.py seed       # recreate the 64 sample records in data/tasks.json
python main.py report     # print the analysis + save all charts to outputs/charts/
python main.py demo       # scripted walkthrough incl. error handling (works on a temp copy)
python -m unittest discover -s tests -v    # run the test-suite
```

## Menu
```
1 Add task                  6 Show all tasks
2 Update task               7 Today's priority to-do list
3 Mark task complete        8 Productivity report + charts
4 Delete task               9 Export tasks to CSV
5 Search / filter tasks     0 Exit
```

## Task fields
`id, title, description, category, priority, status, created_date, due_date, completed_date,
estimated_minutes, actual_minutes`

* Categories: Study, Work, Personal, Health, Project
* Priority: High, Medium, Low - Status: Pending, In Progress, Completed
* Urgency score = priority x 10, +15 if overdue, +8 if due in <= 2 days (used for the to-do ranking)

## Project structure
```
ProductivityTracker/
|-- main.py                 # single entry point (menu + seed/report/demo modes)
|-- tracker/
|   |-- models.py           # schema, rules, validation
|   |-- manager.py          # add/update/delete/search/display
|   |-- storage.py          # JSON load/save (atomic), CSV export
|   |-- analysis.py         # Pandas metrics and insights
|   |-- charts.py           # Matplotlib charts
|   |-- sample_data.py      # deterministic sample records
|   `-- exceptions.py       # custom exception classes
|-- tests/test_tracker.py
|-- data/tasks.json         # 64 sample records
|-- docs/PLAN.md            # Phase 1 design document
|-- outputs/charts/         # 6 PNG charts
|-- outputs/traces/         # test results, demo run, menu session
|-- outputs/tasks_export.csv
`-- Final_Report.pdf
```

## Sample results (64 sample tasks, as of 7 Dec 2026)
Completion rate 57.8%, on-time rate 73.0%, productivity score 65.5/100, 17 overdue open tasks.
See `outputs/traces/demo_run.txt` for the full output.

# Phase 1 - Task Management Design and Planning

## 1. Problem
Students and professionals lose track of tasks and cannot see *how* they work. This system records tasks,
keeps them in a file, and turns the history into measurable productivity insights and charts.

## 2. Task fields
| Field | Type | Rule |
|-------|------|------|
| id | int | auto-generated, unique, never edited |
| title | text | 3-100 characters, required |
| description | text | optional, max 300 characters |
| category | choice | Study / Work / Personal / Health / Project |
| priority | choice | High / Medium / Low |
| status | choice | Pending / In Progress / Completed |
| created_date | date | auto = today, YYYY-MM-DD |
| due_date | date | required, must not be before created_date |
| completed_date | date/null | set when Completed, not in future, not before created |
| estimated_minutes | int | 1-1440, required |
| actual_minutes | int/null | 1-1440, logged when work is done |

## 3. Category logic
Five categories cover student life: **Study** (academics), **Work** (jobs/clubs), **Project** (capstones, labs),
**Personal** (errands), **Health** (fitness, sleep). Category-level completion rates reveal where effort goes.

## 4. Priority rules
High = 3, Medium = 2, Low = 1 points (x10). Extra urgency: +15 if overdue, +8 if due within two days.
Completed tasks score 0. The "today's to-do" list sorts open tasks by score, then due date.

## 5. Storage method
JSON file (`data/tasks.json`) - human readable, keeps types, easy to extend. Writes are atomic (temp file then
replace) so a crash cannot corrupt data. A corrupt file is backed up as `.corrupt` and reported. CSV export is provided for Excel.

## 6. Task flow
```
Menu -> validate input -> TaskManager (add/update/delete/search) -> JsonStorage.save
                                   |
                                   +-> analysis.to_dataframe -> metrics -> insights -> charts (PNG)
```

## 7. Expected output
* Console tables of tasks, urgency-ranked to-do list
* Summary metrics: completion rate, on-time rate, overdue, avg days to complete, estimate accuracy, productivity score
* 6 labelled charts: weekly trend, category, priority, weekday pattern, estimate vs actual, status share
* Written insights (plain English)

## 8. Architecture
Layers: `main.py` (UI) -> `manager.py` (logic) -> `storage.py` (files); `analysis.py` + `charts.py` read the same data.
Custom exceptions (`ValidationError`, `TaskNotFoundError`, `StorageError`) are caught centrally in `run_safely()`.

## 9. Productivity score
`score = 0.5 x completion% + 0.35 x on-time% + 0.15 x (100 - overdue share%)`

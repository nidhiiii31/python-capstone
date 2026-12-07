"""Personal Productivity Tracker - single entry point.

Usage:
    python main.py            interactive menu
    python main.py seed       (re)create sample records in data/tasks.json
    python main.py report     analysis summary + all charts (no menu)
    python main.py demo       scripted walkthrough incl. error handling (safe copy of data)
"""
import os
import shutil
import sys
import tempfile
from datetime import date

from tracker import analysis, charts, sample_data
from tracker.exceptions import TrackerError
from tracker.manager import TaskManager
from tracker.models import CATEGORIES, PRIORITIES, STATUSES
from tracker.storage import JsonStorage, export_csv

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE, "data", "tasks.json")
CHART_DIR = os.path.join(BASE, "outputs", "charts")
DEMO_DATE = date(2026, 12, 7)  # fixed "today" so sample outputs are reproducible


def banner(text):
    print("\n" + "=" * 60 + f"\n {text}\n" + "=" * 60)


def ask(prompt, options=None, required=True, default=None):
    """Prompt until the answer is non-empty (and in options, if given)."""
    hint = f" [{'/'.join(options)}]" if options else ""
    while True:
        raw = input(f"{prompt}{hint}{f' (Enter={default})' if default else ''}: ").strip()
        if not raw and default:
            return default
        if not raw and not required:
            return None
        if not raw:
            print("  ! This field is required.")
            continue
        if options and raw.lower() not in [o.lower() for o in options]:
            print(f"  ! Choose one of: {', '.join(options)}")
            continue
        return raw


def run_safely(action, *args, **kwargs):
    """Central exception handler: user-facing errors never crash the app."""
    try:
        return action(*args, **kwargs)
    except TrackerError as exc:
        print(f"  ! {type(exc).__name__}: {exc}")
    except (KeyboardInterrupt, EOFError):
        print("\n  (cancelled)")
    except Exception as exc:  # last-resort guard; keeps the menu alive
        print(f"  ! Unexpected error: {exc}")
    return None


# ---------- menu actions ----------
def add_flow(mgr):
    banner("ADD TASK")
    task = mgr.add_task(
        title=ask("Title"),
        description=ask("Description", required=False) or "",
        category=ask("Category", CATEGORIES),
        priority=ask("Priority", PRIORITIES, default="Medium"),
        due_date=ask("Due date YYYY-MM-DD"),
        estimated_minutes=ask("Estimated minutes"),
    )
    print(f"  Added task #{task['id']}: {task['title']}")


def update_flow(mgr):
    banner("UPDATE TASK")
    task = mgr.get(ask("Task id"))
    print(mgr.format_table([task]))
    field = ask("Field to change", ["title", "description", "category", "priority",
                                    "status", "due_date", "estimated_minutes", "actual_minutes"])
    value = ask(f"New {field}")
    mgr.update_task(task["id"], **{field.lower(): value})
    print("  Task updated.")


def complete_flow(mgr):
    banner("MARK COMPLETE")
    task = mgr.complete_task(ask("Task id"), ask("Actual minutes spent", required=False))
    print(f"  Task #{task['id']} completed on {task['completed_date']}.")


def delete_flow(mgr):
    banner("DELETE TASK")
    task = mgr.get(ask("Task id"))
    print(mgr.format_table([task]))
    if ask("Delete this task?", ["y", "n"], default="n").lower() == "y":
        mgr.delete_task(task["id"])
        print("  Deleted.")
    else:
        print("  Kept.")


def search_flow(mgr):
    banner("SEARCH / FILTER")
    results = mgr.search(
        keyword=ask("Keyword (Enter to skip)", required=False),
        category=ask("Category (Enter to skip)", CATEGORIES, required=False),
        priority=ask("Priority (Enter to skip)", PRIORITIES, required=False),
        status=ask("Status (Enter to skip)", STATUSES, required=False),
    )
    print(mgr.format_table(results))
    print(f"  {len(results)} task(s) found.")


def report_flow(mgr, as_of=None):
    banner("ANALYSIS & CHARTS")
    df = analysis.to_dataframe(mgr.tasks, as_of or mgr.today())
    print(analysis.full_report_text(df))
    paths = charts.generate_all(df, CHART_DIR)
    print("\nCharts saved:")
    for p in paths:
        print("  ", os.path.relpath(p, BASE))


def export_flow(mgr):
    path = export_csv(mgr.tasks, os.path.join(BASE, "outputs", "tasks_export.csv"))
    print(f"  Exported to {os.path.relpath(path, BASE)}")


MENU = [
    ("1", "Add task", add_flow), ("2", "Update task", update_flow),
    ("3", "Mark task complete", complete_flow), ("4", "Delete task", delete_flow),
    ("5", "Search / filter tasks", search_flow),
    ("6", "Show all tasks", lambda m: print(m.format_table(m.tasks))),
    ("7", "Today's priority to-do list", lambda m: print(m.format_table(m.sorted_todo()))),
    ("8", "Productivity report + charts", report_flow),
    ("9", "Export tasks to CSV", export_flow),
]


def menu_loop(mgr):
    while True:
        banner("PERSONAL PRODUCTIVITY TRACKER")
        for key, label, _ in MENU:
            print(f"  {key}. {label}")
        print("  0. Exit")
        try:
            choice = input("Choose an option: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            return
        if choice == "0":
            print("Goodbye!")
            return
        action = next((a for k, _, a in MENU if k == choice), None)
        if action is None:
            print("  ! Please enter a number from the menu.")
            continue
        run_safely(action, mgr)


# ---------- non-interactive modes ----------
def seed():
    JsonStorage(DATA_FILE).save(sample_data.generate())
    print(f"Created {len(sample_data.generate())} sample records in data/tasks.json")


def demo():
    """Scripted run that shows normal flow AND error handling on a throw-away copy."""
    tmp = os.path.join(tempfile.mkdtemp(), "tasks.json")
    shutil.copy(DATA_FILE, tmp)
    mgr = TaskManager(JsonStorage(tmp), today=lambda: DEMO_DATE)
    banner("DEMO 1: ADD a valid task")
    t = mgr.add_task(title="Submit Python capstone", description="Final upload", category="Project",
                     priority="High", due_date="2026-12-09", estimated_minutes=90)
    print(mgr.format_table([t]))
    banner("DEMO 2: UPDATE status -> In Progress")
    print(mgr.format_table([mgr.update_task(t["id"], status="In Progress")]))
    banner("DEMO 3: COMPLETE with actual minutes")
    done = mgr.complete_task(t["id"], 105)
    print(mgr.format_table([done]), f"\n  completed_date={done['completed_date']}  actual={done['actual_minutes']}")
    banner("DEMO 4: SEARCH keyword='report', category=Project")
    print(mgr.format_table(mgr.search(keyword="report", category="project")))
    banner("DEMO 5: PRIORITY TO-DO (top 5)")
    print(mgr.format_table(mgr.sorted_todo()[:5]))
    banner("DEMO 6: DELETE the demo task")
    print("  Deleted:", mgr.delete_task(t["id"])["title"])
    banner("DEMO 7: ERROR HANDLING (each line is a caught exception)")
    bad_calls = [
        ("empty title", lambda: mgr.add_task(title=" ", category="Study", priority="High", due_date="2026-12-10", estimated_minutes=30)),
        ("bad category", lambda: mgr.add_task(title="Valid title", category="Hobby", priority="High", due_date="2026-12-10", estimated_minutes=30)),
        ("bad date", lambda: mgr.add_task(title="Valid title", category="Study", priority="High", due_date="31-12-2026", estimated_minutes=30)),
        ("due before created", lambda: mgr.add_task(title="Valid title", category="Study", priority="High", due_date="2026-12-01", estimated_minutes=30)),
        ("minutes = 0", lambda: mgr.add_task(title="Valid title", category="Study", priority="High", due_date="2026-12-10", estimated_minutes=0)),
        ("minutes = abc", lambda: mgr.add_task(title="Valid title", category="Study", priority="High", due_date="2026-12-10", estimated_minutes="abc")),
        ("missing fields", lambda: mgr.add_task(title="Only a title")),
        ("update unknown id", lambda: mgr.update_task(9999, status="Completed")),
        ("delete id='x'", lambda: mgr.delete_task("x")),
        ("update locked field", lambda: mgr.update_task(1, id=5)),
    ]
    for label, call in bad_calls:
        print(f"  [{label}]", end=" ")
        run_safely(call)
    banner("DEMO 8: CORRUPT FILE RECOVERY")
    bad = os.path.join(os.path.dirname(tmp), "broken.json")
    with open(bad, "w") as fh:
        fh.write("{not valid json")
    print("  [corrupt json]", end=" ")
    run_safely(TaskManager, JsonStorage(bad))
    banner("DEMO 9: ANALYSIS")
    report_flow(mgr, DEMO_DATE)


def main(argv):
    mode = argv[1].lower() if len(argv) > 1 else "menu"
    if mode == "seed":
        return seed()
    if not os.path.exists(DATA_FILE):
        seed()
    if mode == "demo":
        return demo()
    mgr = run_safely(TaskManager, JsonStorage(DATA_FILE))
    if mgr is None:
        return 1
    if mode == "report":
        return run_safely(report_flow, mgr)
    if mode == "menu":
        return menu_loop(mgr)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))

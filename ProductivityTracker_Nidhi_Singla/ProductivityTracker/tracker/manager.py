"""Task management logic: add, update, delete, search, display (Phase 2)."""
from datetime import date

from .exceptions import TaskNotFoundError, ValidationError
from .models import (FIELDS, PRIORITY_WEIGHT, clean_field, parse_date,
                     priority_score)

REQUIRED_ON_ADD = ("title", "category", "priority", "due_date", "estimated_minutes")
UPDATABLE = ("title", "description", "category", "priority", "status",
             "due_date", "completed_date", "estimated_minutes", "actual_minutes")


class TaskManager:
    def __init__(self, storage, today=None):
        self.storage = storage
        self._today = today or date.today
        self.tasks = self.storage.load()

    # ---------- helpers ----------
    def today(self):
        return self._today()

    def _save(self):
        self.storage.save(self.tasks)

    def _next_id(self):
        return max((t["id"] for t in self.tasks), default=0) + 1

    def get(self, task_id):
        try:
            task_id = int(task_id)
        except (TypeError, ValueError):
            raise ValidationError("Task id must be a whole number.")
        for task in self.tasks:
            if task["id"] == task_id:
                return task
        raise TaskNotFoundError(f"No task with id {task_id}.")

    def _check_dates(self, task):
        created = parse_date(task["created_date"])
        if parse_date(task["due_date"]) < created:
            raise ValidationError("due_date cannot be earlier than the created date.")
        if task["status"] == "Completed":
            if not task.get("completed_date"):
                task["completed_date"] = self.today().strftime("%Y-%m-%d")
            done = parse_date(task["completed_date"])
            if done < created:
                raise ValidationError("completed_date cannot be earlier than the created date.")
            if done > self.today():
                raise ValidationError("completed_date cannot be in the future.")
            if task.get("actual_minutes") is None:
                task["actual_minutes"] = task["estimated_minutes"]
        else:
            task["completed_date"] = None
            task["actual_minutes"] = None if task["status"] == "Pending" else task.get("actual_minutes")

    # ---------- CRUD ----------
    def add_task(self, **data):
        missing = [f for f in REQUIRED_ON_ADD if data.get(f) in (None, "")]
        if missing:
            raise ValidationError("Missing required field(s): " + ", ".join(missing))
        task = {f: None for f in FIELDS}
        task.update(description="", status="Pending")
        task["created_date"] = data.get("created_date") or self.today().strftime("%Y-%m-%d")
        for name in FIELDS:
            if name == "id":
                continue
            if name in data and data[name] not in (None, "") or name in ("created_date",):
                task[name] = clean_field(name, data.get(name, task[name]))
        for name in ("status", "description"):
            task[name] = clean_field(name, task[name])
        self._check_dates(task)
        task["id"] = self._next_id()
        self.tasks.append(task)
        self._save()
        return task

    def update_task(self, task_id, **changes):
        task = self.get(task_id)
        if not changes:
            raise ValidationError("Nothing to update.")
        candidate = dict(task)
        for name, value in changes.items():
            if name not in UPDATABLE:
                raise ValidationError(f"Field '{name}' cannot be updated.")
            candidate[name] = clean_field(name, value)
        if candidate["status"] == "Completed" and "completed_date" not in changes:
            candidate["completed_date"] = None  # let _check_dates stamp today
        self._check_dates(candidate)
        task.update(candidate)
        self._save()
        return task

    def complete_task(self, task_id, actual_minutes=None):
        changes = {"status": "Completed"}
        if actual_minutes not in (None, ""):
            changes["actual_minutes"] = actual_minutes
        return self.update_task(task_id, **changes)

    def delete_task(self, task_id):
        task = self.get(task_id)
        self.tasks.remove(task)
        self._save()
        return task

    # ---------- search / display ----------
    def search(self, keyword=None, category=None, priority=None, status=None):
        results = list(self.tasks)
        if keyword:
            kw = keyword.strip().lower()
            results = [t for t in results
                       if kw in t["title"].lower() or kw in t["description"].lower()]
        if category:
            category = clean_field("category", category)
            results = [t for t in results if t["category"] == category]
        if priority:
            priority = clean_field("priority", priority)
            results = [t for t in results if t["priority"] == priority]
        if status:
            status = clean_field("status", status)
            results = [t for t in results if t["status"] == status]
        return results

    def sorted_todo(self):
        """Open tasks ranked by urgency score (highest first), then due date."""
        today = self.today()
        open_tasks = [t for t in self.tasks if t["status"] != "Completed"]
        return sorted(open_tasks, key=lambda t: (-priority_score(t, today), t["due_date"]))

    def is_overdue(self, task):
        return task["status"] != "Completed" and parse_date(task["due_date"]) < self.today()

    def format_table(self, tasks):
        if not tasks:
            return "  (no tasks found)"
        head = f"{'ID':>3}  {'Title':<34} {'Category':<9} {'Prio':<6} {'Status':<11} {'Due':<10}"
        lines = [head, "-" * len(head)]
        for t in tasks:
            title = t["title"] if len(t["title"]) <= 34 else t["title"][:31] + "..."
            flag = " !" if self.is_overdue(t) else ""
            lines.append(f"{t['id']:>3}  {title:<34} {t['category']:<9} {t['priority']:<6} "
                         f"{t['status']:<11} {t['due_date']:<10}{flag}")
        return "\n".join(lines)

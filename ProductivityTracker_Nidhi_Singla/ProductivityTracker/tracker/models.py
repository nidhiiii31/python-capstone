"""Task schema, category/priority rules and field validation (Phase 1 + 2)."""
from datetime import date, datetime

from .exceptions import ValidationError

CATEGORIES = ("Study", "Work", "Personal", "Health", "Project")
PRIORITIES = ("High", "Medium", "Low")
STATUSES = ("Pending", "In Progress", "Completed")
PRIORITY_WEIGHT = {"High": 3, "Medium": 2, "Low": 1}
DATE_FMT = "%Y-%m-%d"

TITLE_MIN, TITLE_MAX = 3, 100
DESC_MAX = 300
MINUTES_MIN, MINUTES_MAX = 1, 1440  # one minute .. one day

FIELDS = (
    "id", "title", "description", "category", "priority", "status",
    "created_date", "due_date", "completed_date",
    "estimated_minutes", "actual_minutes",
)


def parse_date(value, field="date"):
    """Convert 'YYYY-MM-DD' (or a date) to a date object, else ValidationError."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be a string in YYYY-MM-DD format.")
    try:
        return datetime.strptime(value.strip(), DATE_FMT).date()
    except ValueError:
        raise ValidationError(f"{field} '{value}' is not a valid date (use YYYY-MM-DD).")


def _choice(value, options, field):
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be one of: {', '.join(options)}.")
    for option in options:
        if option.lower() == value.strip().lower():
            return option
    raise ValidationError(f"{field} '{value}' is invalid. Choose from: {', '.join(options)}.")


def _minutes(value, field):
    if isinstance(value, bool):
        raise ValidationError(f"{field} must be a whole number of minutes.")
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationError(f"{field} must be a whole number of minutes.")
    if not MINUTES_MIN <= number <= MINUTES_MAX:
        raise ValidationError(f"{field} must be between {MINUTES_MIN} and {MINUTES_MAX} minutes.")
    return number


def clean_field(name, value):
    """Validate and normalise a single field. Returns the cleaned value."""
    if name == "title":
        text = str(value or "").strip()
        if not TITLE_MIN <= len(text) <= TITLE_MAX:
            raise ValidationError(f"title must be {TITLE_MIN}-{TITLE_MAX} characters long.")
        return text
    if name == "description":
        text = str(value or "").strip()
        if len(text) > DESC_MAX:
            raise ValidationError(f"description must be at most {DESC_MAX} characters.")
        return text
    if name == "category":
        return _choice(value, CATEGORIES, "category")
    if name == "priority":
        return _choice(value, PRIORITIES, "priority")
    if name == "status":
        return _choice(value, STATUSES, "status")
    if name in ("created_date", "due_date", "completed_date"):
        if value in (None, ""):
            if name == "completed_date":
                return None
            raise ValidationError(f"{name} is required.")
        return parse_date(value, name).strftime(DATE_FMT)
    if name in ("estimated_minutes", "actual_minutes"):
        if value in (None, "") and name == "actual_minutes":
            return None
        return _minutes(value, name)
    raise ValidationError(f"Unknown field '{name}'.")


def priority_score(task, today):
    """Rule-based urgency score used to rank the to-do list.

    score = priority weight * 10, +15 if overdue, +8 if due within 2 days.
    """
    if task["status"] == "Completed":
        return 0
    score = PRIORITY_WEIGHT[task["priority"]] * 10
    days_left = (parse_date(task["due_date"]) - today).days
    if days_left < 0:
        score += 15
    elif days_left <= 2:
        score += 8
    return score

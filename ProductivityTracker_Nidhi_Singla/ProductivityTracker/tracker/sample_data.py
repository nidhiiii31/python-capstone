"""Deterministic sample-record generator (8 weeks of realistic task history)."""
import random
from datetime import date, timedelta

TITLES = {
    "Study": ["Revise Python OOP notes", "Solve DSA practice set", "Read ML chapter 4", "Prepare viva questions",
              "Complete Linux lab record", "Watch statistics lecture", "Make flashcards for SQL", "Attempt mock test"],
    "Work": ["Update project README", "Reply to club emails", "Prepare team meeting slides", "Fix login bug",
             "Write weekly status note", "Review teammate code", "Design poster for event", "Organise shared drive"],
    "Personal": ["Pay mobile recharge", "Clean study desk", "Call family", "Plan weekend trip",
                 "Buy groceries", "Renew library card", "Organise wardrobe", "Backup phone photos"],
    "Health": ["30 minute morning walk", "Gym session", "Meal prep for week", "Sleep before 11 pm",
               "Yoga and stretching", "Dentist appointment", "Drink 3 litres water", "Evening jog"],
    "Project": ["Design database schema", "Build task CRUD module", "Write unit tests", "Create charts script",
                "Prepare final report", "Record demo video", "Push code to GitHub", "Test edge cases"],
}
START = date(2026, 10, 5)   # a Monday
END = date(2026, 12, 6)


def generate(count=64, seed=2026):
    rng = random.Random(seed)
    tasks = []
    weekday_bias = [1, 2, 3, 2, 2, 3, 1]  # Mon..Sun weights for completion days
    span = (END - START).days
    for i in range(1, count + 1):
        cat = rng.choice(list(TITLES))
        title = rng.choice(TITLES[cat])
        priority = rng.choices(["High", "Medium", "Low"], weights=[3, 4, 3])[0]
        created = START + timedelta(days=rng.randint(0, span - 14))
        est = rng.choice([20, 30, 45, 60, 90, 120, 180])
        due = created + timedelta(days=rng.randint(2, 12))
        # High priority and Study/Project tasks finish more often
        p_done = {"High": 0.85, "Medium": 0.7, "Low": 0.5}[priority] + (0.05 if cat in ("Study", "Project") else -0.05)
        task = {"id": i, "title": title, "description": f"{cat} task #{i}: {title.lower()}.",
                "category": cat, "priority": priority, "status": "Pending",
                "created_date": created.isoformat(), "due_date": due.isoformat(),
                "completed_date": None, "estimated_minutes": est, "actual_minutes": None}
        if rng.random() < p_done:
            candidates = [created + timedelta(days=d) for d in range(0, 16)]
            candidates = [d for d in candidates if d <= END]
            weights = [weekday_bias[d.weekday()] * (3 if d <= due else 1) for d in candidates]
            done = rng.choices(candidates, weights=weights)[0]
            task.update(status="Completed", completed_date=done.isoformat(),
                        actual_minutes=max(5, int(est * rng.uniform(0.7, 1.6))))
        else:
            if rng.random() < 0.5:  # still-open tasks that are not yet due
                task["due_date"] = (END + timedelta(days=rng.randint(2, 14))).isoformat()
            if rng.random() < 0.35:
                task.update(status="In Progress", actual_minutes=int(est * rng.uniform(0.1, 0.5)))
        tasks.append(task)
    tasks.sort(key=lambda t: t["created_date"])
    for new_id, t in enumerate(tasks, 1):
        t["id"] = new_id
        t["description"] = f"{t['category']} task: {t['title'].lower()}."
    return tasks

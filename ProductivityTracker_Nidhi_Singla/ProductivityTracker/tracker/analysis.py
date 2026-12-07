"""Productivity analysis with Pandas (Phase 3)."""
from datetime import date

import pandas as pd

from .exceptions import TrackerError

DATE_COLS = ["created_date", "due_date", "completed_date"]


def to_dataframe(tasks, as_of=None):
    """Convert task dicts to a typed DataFrame with derived columns."""
    if not tasks:
        raise TrackerError("No tasks available to analyse. Add some tasks first.")
    as_of = pd.Timestamp(as_of or date.today())
    df = pd.DataFrame(tasks)
    for col in DATE_COLS:
        df[col] = pd.to_datetime(df[col])
    done = df["status"] == "Completed"
    df["is_done"] = done
    df["days_to_complete"] = (df["completed_date"] - df["created_date"]).dt.days
    df["on_time"] = done & (df["completed_date"] <= df["due_date"])
    df["overdue"] = (~done) & (df["due_date"] < as_of)
    df["completed_week"] = df["completed_date"].dt.to_period("W-SUN").dt.start_time
    df["completed_weekday"] = df["completed_date"].dt.day_name()
    return df


def summary_metrics(df):
    """Headline numbers used in the report and the CLI summary."""
    done = df[df["is_done"]]
    total, finished = len(df), len(done)
    est_done = done.dropna(subset=["actual_minutes"])
    metrics = {
        "total_tasks": total,
        "completed": finished,
        "in_progress": int((df["status"] == "In Progress").sum()),
        "pending": int((df["status"] == "Pending").sum()),
        "completion_rate_pct": round(100 * finished / total, 1),
        "on_time_rate_pct": round(100 * done["on_time"].mean(), 1) if finished else 0.0,
        "overdue_open": int(df["overdue"].sum()),
        "avg_days_to_complete": round(done["days_to_complete"].mean(), 1) if finished else 0.0,
        "total_focus_hours": round(est_done["actual_minutes"].sum() / 60, 1),
        "estimation_accuracy_pct": (
            round(100 * est_done["estimated_minutes"].sum() / est_done["actual_minutes"].sum(), 1)
            if len(est_done) and est_done["actual_minutes"].sum() else 0.0),
    }
    metrics["productivity_score"] = productivity_score(metrics)
    return metrics


def productivity_score(m):
    """0-100 score: 50% completion rate, 35% on-time rate, 15% low-overdue bonus."""
    overdue_share = m["overdue_open"] / m["total_tasks"] if m["total_tasks"] else 0
    score = 0.5 * m["completion_rate_pct"] + 0.35 * m["on_time_rate_pct"] + 0.15 * 100 * (1 - overdue_share)
    return round(score, 1)


def by_category(df):
    grp = df.groupby("category").agg(
        total=("id", "count"),
        completed=("is_done", "sum"),
        overdue=("overdue", "sum"),
        avg_days=("days_to_complete", "mean"),
    )
    grp["completion_rate_pct"] = (100 * grp["completed"] / grp["total"]).round(1)
    grp["avg_days"] = grp["avg_days"].round(1)
    return grp.sort_values("completion_rate_pct", ascending=False)


def by_priority(df):
    order = ["High", "Medium", "Low"]
    grp = df.groupby("priority").agg(total=("id", "count"), completed=("is_done", "sum"),
                                     on_time=("on_time", "sum"))
    grp = grp.reindex(order).fillna(0).astype(int)
    grp["completion_rate_pct"] = (100 * grp["completed"] / grp["total"].where(grp["total"] > 0)).round(1)
    return grp


def weekly_trend(df):
    """Tasks completed per week plus a 3-week moving average."""
    weekly = df[df["is_done"]].groupby("completed_week").size().rename("completed")
    if weekly.empty:
        return weekly.to_frame()
    full = pd.date_range(weekly.index.min(), weekly.index.max(), freq="7D")
    weekly = weekly.reindex(full, fill_value=0).to_frame()
    weekly["moving_avg_3w"] = weekly["completed"].rolling(3, min_periods=1).mean().round(2)
    return weekly


def weekday_pattern(df):
    order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    counts = df[df["is_done"]].groupby("completed_weekday").size()
    return counts.reindex(order, fill_value=0)


def generate_insights(df):
    """Plain-English findings derived from the numbers."""
    m = summary_metrics(df)
    cat = by_category(df)
    pri = by_priority(df)
    wd = weekday_pattern(df)
    weekly = weekly_trend(df)
    insights = [
        f"Overall completion rate is {m['completion_rate_pct']}% ({m['completed']} of {m['total_tasks']} tasks), "
        f"with {m['on_time_rate_pct']}% of finished tasks delivered on or before the due date.",
        f"'{cat.index[0]}' is the strongest category ({cat.iloc[0]['completion_rate_pct']}% completed); "
        f"'{cat.index[-1]}' is the weakest ({cat.iloc[-1]['completion_rate_pct']}%).",
    ]
    if pri["total"].min() > 0:
        insights.append(
            f"High-priority tasks are completed at {pri.loc['High', 'completion_rate_pct']}% versus "
            f"{pri.loc['Low', 'completion_rate_pct']}% for Low priority, "
            + ("showing that priorities are being respected." if pri.loc['High', 'completion_rate_pct'] >= pri.loc['Low', 'completion_rate_pct']
               else "so urgent work is being delayed - revisit priorities."))
    if wd.sum():
        insights.append(f"Most work is finished on {wd.idxmax()} ({int(wd.max())} tasks); "
                        f"{wd.idxmin()} is the quietest day ({int(wd.min())}).")
    if len(weekly) >= 2:
        best = weekly["completed"].idxmax()
        insights.append(f"Peak week started {best.date()} with {int(weekly['completed'].max())} completed tasks; "
                        f"the latest week finished {int(weekly['completed'].iloc[-1])}.")
    if m["estimation_accuracy_pct"]:
        ratio = m["estimation_accuracy_pct"]
        verdict = "under-estimated (tasks take longer than planned)" if ratio < 95 else \
                  "over-estimated" if ratio > 105 else "estimated accurately"
        insights.append(f"Time estimates are {ratio}% of actual effort, so work is generally {verdict}.")
    if m["overdue_open"]:
        insights.append(f"{m['overdue_open']} open task(s) are overdue and should be rescheduled or finished first.")
    return insights


def full_report_text(df):
    m = summary_metrics(df)
    lines = ["=" * 60, " PRODUCTIVITY SUMMARY", "=" * 60]
    labels = {
        "total_tasks": "Total tasks", "completed": "Completed", "in_progress": "In progress",
        "pending": "Pending", "completion_rate_pct": "Completion rate (%)",
        "on_time_rate_pct": "On-time rate (%)", "overdue_open": "Overdue open tasks",
        "avg_days_to_complete": "Avg days to complete", "total_focus_hours": "Focus hours logged",
        "estimation_accuracy_pct": "Estimate accuracy (%)", "productivity_score": "Productivity score (/100)",
    }
    for key, label in labels.items():
        lines.append(f"  {label:<28}{m[key]}")
    lines += ["", "BY CATEGORY", by_category(df).to_string(), "",
              "BY PRIORITY", by_priority(df).to_string(), "",
              "COMPLETED PER WEEK", weekly_trend(df).to_string(), "",
              "INSIGHTS"]
    lines += [f"  {i}. {t}" for i, t in enumerate(generate_insights(df), 1)]
    return "\n".join(lines)

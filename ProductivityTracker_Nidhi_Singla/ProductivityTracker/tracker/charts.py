"""Chart generation with Matplotlib (Phase 3). Saves PNG files, never opens windows."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from . import analysis  # noqa: E402

COLORS = {"main": "#3b6fd4", "accent": "#e8833a", "good": "#3a9d6e", "bad": "#d4504a", "grey": "#9aa3b2"}


def _save(fig, out_dir, name):
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, name)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path


def weekly_trend_chart(df, out_dir):
    weekly = analysis.weekly_trend(df)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.bar(weekly.index.strftime("%d %b"), weekly["completed"], color=COLORS["main"], label="Completed per week")
    ax.plot(weekly.index.strftime("%d %b"), weekly["moving_avg_3w"], color=COLORS["accent"],
            marker="o", linewidth=2, label="3-week moving average")
    ax.set_title("Task Completion Trend by Week")
    ax.set_xlabel("Week starting")
    ax.set_ylabel("Tasks completed")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    return _save(fig, out_dir, "1_weekly_completion_trend.png")


def category_chart(df, out_dir):
    cat = analysis.by_category(df)
    open_count = cat["total"] - cat["completed"]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.bar(cat.index, cat["completed"], color=COLORS["good"], label="Completed")
    ax.bar(cat.index, open_count, bottom=cat["completed"], color=COLORS["grey"], label="Open")
    for i, (name, row) in enumerate(cat.iterrows()):
        ax.text(i, row["total"] + 0.3, f"{row['completion_rate_pct']}%", ha="center", fontsize=9)
    ax.set_title("Tasks by Category (completion rate on top)")
    ax.set_xlabel("Category")
    ax.set_ylabel("Number of tasks")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, out_dir, "2_category_completion.png")


def priority_chart(df, out_dir):
    pri = analysis.by_priority(df)
    x = range(len(pri))
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    ax.bar([i - 0.2 for i in x], pri["total"], width=0.4, color=COLORS["grey"], label="Total")
    ax.bar([i + 0.2 for i in x], pri["completed"], width=0.4, color=COLORS["main"], label="Completed")
    ax.set_xticks(list(x))
    ax.set_xticklabels(pri.index)
    ax.set_title("Completion by Priority Level")
    ax.set_xlabel("Priority")
    ax.set_ylabel("Number of tasks")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, out_dir, "3_priority_breakdown.png")


def weekday_chart(df, out_dir):
    wd = analysis.weekday_pattern(df)
    fig, ax = plt.subplots(figsize=(7, 4.2))
    colors = [COLORS["accent"] if v == wd.max() else COLORS["main"] for v in wd.values]
    ax.bar([d[:3] for d in wd.index], wd.values, color=colors)
    ax.set_title("Which Weekday Do You Finish the Most Tasks?")
    ax.set_xlabel("Day of week")
    ax.set_ylabel("Tasks completed")
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, out_dir, "4_weekday_pattern.png")


def estimate_chart(df, out_dir):
    done = df[df["is_done"]].dropna(subset=["actual_minutes"])
    fig, ax = plt.subplots(figsize=(5.8, 5.2))
    ax.scatter(done["estimated_minutes"], done["actual_minutes"], color=COLORS["main"], alpha=0.75)
    top = max(done["estimated_minutes"].max(), done["actual_minutes"].max()) * 1.05
    ax.plot([0, top], [0, top], "--", color=COLORS["bad"], label="Perfect estimate")
    ax.set_title("Estimated vs Actual Time")
    ax.set_xlabel("Estimated minutes")
    ax.set_ylabel("Actual minutes")
    ax.legend()
    ax.grid(alpha=0.3)
    return _save(fig, out_dir, "5_estimate_vs_actual.png")


def status_chart(df, out_dir):
    counts = df["status"].value_counts().reindex(["Completed", "In Progress", "Pending"], fill_value=0)
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    ax.pie(counts.values, labels=counts.index, autopct="%1.0f%%", startangle=90,
           colors=[COLORS["good"], COLORS["accent"], COLORS["grey"]],
           wedgeprops={"width": 0.45, "edgecolor": "white"})
    ax.set_title("Overall Task Status")
    return _save(fig, out_dir, "6_status_share.png")


def generate_all(df, out_dir):
    return [f(df, out_dir) for f in (weekly_trend_chart, category_chart, priority_chart,
                                      weekday_chart, estimate_chart, status_chart)]

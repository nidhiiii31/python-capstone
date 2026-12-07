"""Phase 4 test-suite: valid, invalid and boundary inputs + exception handling.
Run:  python -m unittest discover -s tests -v
"""
import json
import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tracker import analysis, sample_data  # noqa: E402
from tracker.exceptions import StorageError, TaskNotFoundError, TrackerError, ValidationError  # noqa: E402
from tracker.manager import TaskManager  # noqa: E402
from tracker.models import priority_score  # noqa: E402
from tracker.storage import JsonStorage, export_csv  # noqa: E402

TODAY = date(2026, 12, 7)


def valid(**over):
    base = dict(title="Write report", description="desc", category="Project", priority="High",
                due_date="2026-12-10", estimated_minutes=60)
    base.update(over)
    return base


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "t.json")
        self.mgr = TaskManager(JsonStorage(self.path), today=lambda: TODAY)

    def tearDown(self):
        self.dir.cleanup()


class TestValidInputs(Base):
    def test_add_assigns_id_defaults_and_persists(self):
        t = self.mgr.add_task(**valid())
        self.assertEqual((t["id"], t["status"], t["created_date"]), (1, "Pending", "2026-12-07"))
        with open(self.path) as fh:
            self.assertEqual(len(json.load(fh)), 1)

    def test_case_insensitive_category_priority(self):
        t = self.mgr.add_task(**valid(category="study", priority="LOW"))
        self.assertEqual((t["category"], t["priority"]), ("Study", "Low"))

    def test_update_and_complete(self):
        t = self.mgr.add_task(**valid())
        self.mgr.update_task(t["id"], status="In Progress", title="New title")
        self.assertEqual(self.mgr.get(1)["title"], "New title")
        done = self.mgr.complete_task(1, 75)
        self.assertEqual((done["status"], done["completed_date"], done["actual_minutes"]),
                         ("Completed", "2026-12-07", 75))

    def test_reopen_clears_completion_data(self):
        self.mgr.add_task(**valid())
        self.mgr.complete_task(1, 50)
        t = self.mgr.update_task(1, status="Pending")
        self.assertIsNone(t["completed_date"])
        self.assertIsNone(t["actual_minutes"])

    def test_delete_and_ids_not_reused_within_session(self):
        self.mgr.add_task(**valid())
        self.mgr.add_task(**valid(title="Second task"))
        self.mgr.delete_task(1)
        self.assertEqual(self.mgr.add_task(**valid(title="Third task"))["id"], 3)

    def test_search_filters(self):
        self.mgr.add_task(**valid(title="Python report", category="Study"))
        self.mgr.add_task(**valid(title="Gym", category="Health", priority="Low"))
        self.assertEqual(len(self.mgr.search(keyword="PYTHON")), 1)
        self.assertEqual(len(self.mgr.search(category="health", priority="low")), 1)
        self.assertEqual(self.mgr.search(keyword="zzz"), [])

    def test_persistence_across_sessions(self):
        self.mgr.add_task(**valid())
        again = TaskManager(JsonStorage(self.path), today=lambda: TODAY)
        self.assertEqual(len(again.tasks), 1)

    def test_priority_rule_overdue_high_ranks_first(self):
        self.mgr.add_task(**valid(title="Low later", priority="Low", due_date="2026-12-30"))
        self.mgr.add_task(**valid(title="High now", priority="High", due_date="2026-12-08"))
        self.assertEqual(self.mgr.sorted_todo()[0]["title"], "High now")

    def test_csv_export(self):
        self.mgr.add_task(**valid())
        out = export_csv(self.mgr.tasks, os.path.join(self.dir.name, "o.csv"))
        with open(out) as fh:
            self.assertIn("title", fh.readline())


class TestInvalidInputs(Base):
    def test_bad_values_raise_validation_error(self):
        cases = [
            valid(title=""), valid(title="ab"), valid(title="x" * 101),
            valid(description="d" * 301), valid(category="Hobby"), valid(priority="Urgent"),
            valid(due_date="2026-13-40"), valid(due_date="10/12/2026"), valid(due_date="2026-12-01"),
            valid(estimated_minutes="abc"), valid(estimated_minutes=-5), valid(estimated_minutes=1.5 and "1.5"),
            valid(estimated_minutes=True),
        ]
        for case in cases:
            with self.subTest(case=case):
                with self.assertRaises(ValidationError):
                    self.mgr.add_task(**case)
        self.assertEqual(self.mgr.tasks, [])  # nothing half-saved

    def test_missing_required_fields(self):
        with self.assertRaises(ValidationError):
            self.mgr.add_task(title="Only title")

    def test_unknown_id(self):
        for fn in (lambda: self.mgr.get(99), lambda: self.mgr.delete_task(99),
                   lambda: self.mgr.update_task(99, title="Hello")):
            with self.assertRaises(TaskNotFoundError):
                fn()

    def test_non_numeric_id(self):
        with self.assertRaises(ValidationError):
            self.mgr.get("abc")

    def test_cannot_update_id_or_unknown_field(self):
        self.mgr.add_task(**valid())
        for field in ("id", "colour"):
            with self.assertRaises(ValidationError):
                self.mgr.update_task(1, **{field: 5})

    def test_empty_update(self):
        self.mgr.add_task(**valid())
        with self.assertRaises(ValidationError):
            self.mgr.update_task(1)

    def test_future_completion_date_rejected(self):
        self.mgr.add_task(**valid())
        with self.assertRaises(ValidationError):
            self.mgr.update_task(1, status="Completed", completed_date="2027-01-01")

    def test_failed_update_leaves_task_unchanged(self):
        self.mgr.add_task(**valid())
        with self.assertRaises(ValidationError):
            self.mgr.update_task(1, title="Fine title", priority="bad")
        self.assertEqual(self.mgr.get(1)["title"], "Write report")

    def test_invalid_search_filter(self):
        with self.assertRaises(ValidationError):
            self.mgr.search(category="Nope")


class TestBoundaryInputs(Base):
    def test_title_length_limits(self):
        self.mgr.add_task(**valid(title="abc"))
        self.mgr.add_task(**valid(title="x" * 100))
        with self.assertRaises(ValidationError):
            self.mgr.add_task(**valid(title="ab"))
        with self.assertRaises(ValidationError):
            self.mgr.add_task(**valid(title="x" * 101))

    def test_minutes_limits(self):
        self.mgr.add_task(**valid(estimated_minutes=1))
        self.mgr.add_task(**valid(estimated_minutes=1440))
        for bad in (0, 1441):
            with self.assertRaises(ValidationError):
                self.mgr.add_task(**valid(estimated_minutes=bad))

    def test_due_date_equal_to_created_allowed(self):
        self.assertEqual(self.mgr.add_task(**valid(due_date="2026-12-07"))["due_date"], "2026-12-07")

    def test_leap_day(self):
        self.mgr.add_task(**valid(due_date="2028-02-29"))
        with self.assertRaises(ValidationError):
            self.mgr.add_task(**valid(due_date="2027-02-29"))

    def test_whitespace_trimmed(self):
        self.assertEqual(self.mgr.add_task(**valid(title="  padded  "))["title"], "padded")

    def test_priority_score_values(self):
        t = dict(valid(), status="Pending")
        self.assertEqual(priority_score(dict(t, due_date="2026-12-30"), TODAY), 30)
        self.assertEqual(priority_score(dict(t, due_date="2026-12-09"), TODAY), 38)
        self.assertEqual(priority_score(dict(t, due_date="2026-12-01"), TODAY), 45)
        self.assertEqual(priority_score(dict(t, status="Completed"), TODAY), 0)


class TestStorageErrors(Base):
    def test_missing_file_gives_empty_list(self):
        self.assertEqual(self.mgr.tasks, [])

    def test_corrupt_json_raises_and_backs_up(self):
        with open(self.path, "w") as fh:
            fh.write("{broken")
        with self.assertRaises(StorageError):
            TaskManager(JsonStorage(self.path))
        self.assertTrue(os.path.exists(self.path + ".corrupt"))

    def test_wrong_json_shape(self):
        with open(self.path, "w") as fh:
            json.dump({"a": 1}, fh)
        with self.assertRaises(StorageError):
            JsonStorage(self.path).load()

    def test_empty_file_ok(self):
        with open(self.path, "w"):
            pass
        self.assertEqual(JsonStorage(self.path).load(), [])

    def test_unwritable_location(self):
        with self.assertRaises(StorageError):
            JsonStorage("/proc/forbidden/x.json").save([])

    def test_all_errors_share_base_class(self):
        for exc in (ValidationError, TaskNotFoundError, StorageError):
            self.assertTrue(issubclass(exc, TrackerError))


class TestAnalysis(unittest.TestCase):
    def setUp(self):
        self.df = analysis.to_dataframe(sample_data.generate(), TODAY)

    def test_metrics_consistent(self):
        m = analysis.summary_metrics(self.df)
        self.assertEqual(m["completed"] + m["pending"] + m["in_progress"], m["total_tasks"])
        self.assertTrue(0 <= m["completion_rate_pct"] <= 100)
        self.assertTrue(0 <= m["productivity_score"] <= 100)

    def test_weekly_sum_equals_completed(self):
        self.assertEqual(int(analysis.weekly_trend(self.df)["completed"].sum()), int(self.df["is_done"].sum()))

    def test_category_rates_valid(self):
        self.assertTrue(analysis.by_category(self.df)["completion_rate_pct"].between(0, 100).all())

    def test_insights_not_empty(self):
        self.assertGreaterEqual(len(analysis.generate_insights(self.df)), 4)

    def test_empty_data_raises_friendly_error(self):
        with self.assertRaises(TrackerError):
            analysis.to_dataframe([])

    def test_no_completed_tasks_does_not_crash(self):
        tasks = [dict(t, status="Pending", completed_date=None, actual_minutes=None)
                 for t in sample_data.generate()[:5]]
        df = analysis.to_dataframe(tasks, TODAY)
        self.assertEqual(analysis.summary_metrics(df)["completed"], 0)
        self.assertIsInstance(analysis.generate_insights(df), list)


if __name__ == "__main__":
    unittest.main(verbosity=2)

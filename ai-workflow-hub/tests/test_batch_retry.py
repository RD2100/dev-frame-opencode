"""Stage 5: Goal runner per-batch retry with configurable max attempts.

When a batch fails (error, evidence gap, scope violation), the runner
retries the same batch up to max_batch_retries times before giving up.
"""

import json
import pytest
from unittest.mock import patch


def write_run_state(tmp_path, project_id: str, run_id: str, changed_files: list[str]) -> None:
    run_dir = tmp_path / "runs" / project_id / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "state.json").write_text(
        json.dumps({
            "project_id": project_id,
            "run_id": run_id,
            "task_id": f"task-{run_id}",
            "changed_files": changed_files,
        }),
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# Per-batch retry tests
# ---------------------------------------------------------------------------

class TestGoalBatchRetry:
    def test_retries_failed_batch_once_by_default(self):
        """Failed batch is retried one more time before recording failure."""
        from ai_workflow_hub.goal_runner import run_goal

        # Batch with max_batch_retries in goal config
        goal_initial = {
            "goal_id": "g-test-retry",
            "status": "running",
            "max_batch_retries": 1,
            "batches": [
                {
                    "batch_id": "b1",
                    "objective": "flaky batch",
                    "allowed_files": ["a.py"],
                    "risk_level": "low",
                    "status": "planned",
                    "included_tasks": [],
                    "acceptance_gates": {},
                },
            ],
            "replan_count": 0,
            "max_replans": 2,
        }

        # After 2nd attempt: batch passes
        goal_after = {
            "goal_id": "g-test-retry",
            "status": "running",
            "max_batch_retries": 1,
            "batches": [
                {
                    "batch_id": "b1",
                    "objective": "flaky batch",
                    "allowed_files": ["a.py"],
                    "risk_level": "low",
                    "status": "passed",
                    "batch_retry_count": 1,
                    "included_tasks": [],
                    "acceptance_gates": {},
                },
            ],
            "replan_count": 0,
            "max_replans": 2,
        }

        executed = []

        def fake_exec_run(**kwargs):
            executed.append(kwargs)

        with patch(
            "ai_workflow_hub.goal_runner.load_goal",
            side_effect=[
                goal_initial,  # first load
                goal_initial,  # after first attempt fails -> still initial
                goal_after,    # after second attempt passes
                goal_after,    # final status check
            ]
        ), patch(
            "ai_workflow_hub.goal_runner.update_goal_status"
        ), patch(
            "ai_workflow_hub.goal_runner.update_batch_status"
        ), patch(
            "ai_workflow_hub.goal_runner.all_batches_passed", return_value=True
        ), patch(
            "ai_workflow_hub.cli._execute_run", side_effect=fake_exec_run
        ), patch(
            "ai_workflow_hub.task_queue.add_task", return_value="task-test-retry"
        ), patch(
            "ai_workflow_hub.goal_runner._discover_run_id",
            side_effect=["", "run-retry-1"]
        ), patch(
            "ai_workflow_hub.goal_report.generate_goal_report"
        ), patch(
            "ai_workflow_hub.cli.verify_run_evidence",
            return_value={
                "evidence_ok": True,
                "chain_trusted": True,
                "final_report_consistent": True,
            },
        ):
            result = run_goal("g-test-retry", "test-proj", backend="claude")

        # _execute_run should have been called twice (initial + retry)
        assert len(executed) == 2, (
            f"Expected 2 execution attempts (initial + retry), got {len(executed)}"
        )

    def test_exhausts_retries_then_records_failure(self):
        """When max retries are exhausted, batch is recorded as failed."""
        from ai_workflow_hub.goal_runner import run_goal

        goal = {
            "goal_id": "g-test-exhaust",
            "status": "running",
            "max_batch_retries": 2,
            "batches": [
                {
                    "batch_id": "b1",
                    "objective": "always fails",
                    "allowed_files": ["a.py"],
                    "risk_level": "low",
                    "status": "planned",
                    "included_tasks": [],
                    "acceptance_gates": {},
                },
            ],
            "replan_count": 0,
            "max_replans": 2,
        }

        executed = []

        def fake_exec_run(**kwargs):
            executed.append(kwargs)

        with patch(
            "ai_workflow_hub.goal_runner.load_goal",
            side_effect=[goal, goal, goal, goal, goal]
        ), patch(
            "ai_workflow_hub.goal_runner.update_goal_status"
        ), patch(
            "ai_workflow_hub.goal_runner.update_batch_status"
        ), patch(
            "ai_workflow_hub.goal_runner.all_batches_passed", return_value=False
        ), patch(
            "ai_workflow_hub.cli._execute_run", side_effect=fake_exec_run
        ), patch(
            "ai_workflow_hub.task_queue.add_task", return_value="task-test-exhaust"
        ), patch(
            "ai_workflow_hub.goal_runner._discover_run_id", return_value=""
        ), patch(
            "ai_workflow_hub.goal_report.generate_goal_report"
        ):
            result = run_goal("g-test-exhaust", "test-proj", backend="claude")

        # 1 initial + 2 retries = 3 total
        assert len(executed) == 3, (
            f"Expected 3 execution attempts (1 initial + 2 retries), got {len(executed)}"
        )
        assert result["results"][0]["status"] == "failed"

    def test_zero_retries_means_no_retry(self):
        """When max_batch_retries is 0, batch fails immediately."""
        from ai_workflow_hub.goal_runner import run_goal

        goal = {
            "goal_id": "g-test-noretry",
            "status": "running",
            "max_batch_retries": 0,
            "batches": [
                {
                    "batch_id": "b1",
                    "objective": "fails once",
                    "allowed_files": ["a.py"],
                    "risk_level": "low",
                    "status": "planned",
                    "included_tasks": [],
                    "acceptance_gates": {},
                },
            ],
            "replan_count": 0,
            "max_replans": 2,
        }

        executed = []

        def fake_exec_run(**kwargs):
            executed.append(kwargs)

        with patch(
            "ai_workflow_hub.goal_runner.load_goal",
            side_effect=[goal, goal, goal]
        ), patch(
            "ai_workflow_hub.goal_runner.update_goal_status"
        ), patch(
            "ai_workflow_hub.goal_runner.update_batch_status"
        ), patch(
            "ai_workflow_hub.goal_runner.all_batches_passed", return_value=False
        ), patch(
            "ai_workflow_hub.cli._execute_run", side_effect=fake_exec_run
        ), patch(
            "ai_workflow_hub.task_queue.add_task", return_value="task-test-noretry"
        ), patch(
            "ai_workflow_hub.goal_runner._discover_run_id", return_value=""
        ), patch(
            "ai_workflow_hub.goal_report.generate_goal_report"
        ):
            result = run_goal("g-test-noretry", "test-proj", backend="claude")

        assert len(executed) == 1
        assert result["results"][0]["status"] == "failed"

    def test_retries_on_evidence_failure(self):
        """Batch retries when evidence check fails (not just exec_error)."""
        from ai_workflow_hub.goal_runner import run_goal

        goal_initial = {
            "goal_id": "g-test-ev",
            "status": "running",
            "max_batch_retries": 1,
            "batches": [
                {
                    "batch_id": "b1",
                    "objective": "evidence gap",
                    "allowed_files": ["a.py"],
                    "risk_level": "low",
                    "status": "planned",
                    "included_tasks": [],
                    "acceptance_gates": {},
                },
            ],
            "replan_count": 0,
            "max_replans": 2,
        }

        goal_after = {
            "goal_id": "g-test-ev",
            "status": "running",
            "max_batch_retries": 1,
            "batches": [
                {
                    "batch_id": "b1",
                    "objective": "evidence gap",
                    "allowed_files": ["a.py"],
                    "risk_level": "low",
                    "status": "passed",
                    "batch_retry_count": 1,
                    "included_tasks": [],
                    "acceptance_gates": {},
                },
            ],
            "replan_count": 0,
            "max_replans": 2,
        }

        executed = []

        def fake_exec_run(**kwargs):
            executed.append(kwargs)

        with patch(
            "ai_workflow_hub.goal_runner.load_goal",
            side_effect=[goal_initial, goal_initial, goal_after, goal_after]
        ), patch(
            "ai_workflow_hub.goal_runner.update_goal_status"
        ), patch(
            "ai_workflow_hub.goal_runner.update_batch_status"
        ), patch(
            "ai_workflow_hub.goal_runner.all_batches_passed", return_value=True
        ), patch(
            "ai_workflow_hub.cli._execute_run", side_effect=fake_exec_run
        ), patch(
            "ai_workflow_hub.task_queue.add_task", return_value="task-test-ev"
        ), patch(
            "ai_workflow_hub.goal_runner._discover_run_id",
            side_effect=["run-1", "run-2"]
        ), patch(
            "ai_workflow_hub.goal_report.generate_goal_report"
        ), patch(
            "ai_workflow_hub.cli.verify_run_evidence",
            side_effect=[
                {"evidence_ok": False, "chain_trusted": False, "final_report_consistent": False},
                {"evidence_ok": True, "chain_trusted": True, "final_report_consistent": True},
            ]
        ):
            result = run_goal("g-test-ev", "test-proj", backend="claude")

        assert len(executed) == 2


class TestGoalPostRunWriteSetGate:
    def test_batch_description_includes_effective_write_scope(self):
        """Execution prompt must show conflict_registry.write_set scope."""
        from ai_workflow_hub.goal_runner import _build_batch_description

        description = _build_batch_description({
            "batch_id": "b1",
            "objective": "describe scope",
            "risk_level": "low",
            "included_tasks": [],
            "allowed_files": ["src/exact.py"],
            "conflict_registry": {"write_set": ["docs/paper/"]},
            "forbidden_files": [],
            "acceptance_gates": {},
        })

        assert "### WRITE SCOPE" in description
        assert "`src/exact.py`" in description
        assert "`docs/paper`" in description

    def test_post_run_write_set_directory_scope_passes(self, tmp_path):
        """Post-run scope accepts TaskSpec-style write_set directory patterns."""
        from ai_workflow_hub.goal_runner import run_goal

        project_id = "test-proj"
        run_id = "run-scope-pass"
        changed_files = ["docs/paper/report.md", "src/exact.py"]
        write_run_state(tmp_path, project_id, run_id, changed_files)

        goal = {
            "goal_id": "g-test-scope-pass",
            "status": "running",
            "max_batch_retries": 0,
            "batches": [
                {
                    "batch_id": "b1",
                    "objective": "write-set scoped batch",
                    "risk_level": "low",
                    "status": "planned",
                    "included_tasks": [],
                    "allowed_files": ["src/exact.py"],
                    "conflict_registry": {"write_set": ["docs/paper/"]},
                    "acceptance_gates": {},
                },
            ],
            "replan_count": 0,
            "max_replans": 2,
        }

        with patch(
            "ai_workflow_hub.goal_runner.load_goal", return_value=goal
        ), patch(
            "ai_workflow_hub.goal_runner._hub_dir", return_value=tmp_path
        ), patch(
            "ai_workflow_hub.goal_runner.update_goal_status"
        ), patch(
            "ai_workflow_hub.goal_runner.update_batch_status"
        ) as update_batch_status, patch(
            "ai_workflow_hub.goal_runner.all_batches_passed", return_value=True
        ), patch(
            "ai_workflow_hub.cli._execute_run"
        ), patch(
            "ai_workflow_hub.task_queue.add_task", return_value="task-scope-pass"
        ), patch(
            "ai_workflow_hub.goal_runner._discover_run_id", return_value=run_id
        ), patch(
            "ai_workflow_hub.goal_report.generate_goal_report"
        ), patch(
            "ai_workflow_hub.cli.verify_run_evidence",
            return_value={
                "evidence_ok": True,
                "chain_trusted": True,
                "final_report_consistent": True,
            },
        ):
            result = run_goal("g-test-scope-pass", project_id, backend="claude")

        assert result["results"][0]["status"] == "passed"
        update_batch_status.assert_any_call(
            "g-test-scope-pass", "b1", "passed",
            run_id=run_id,
            review_result="pass",
            changed_files=changed_files,
            diff_scope_ok=True,
        )

    def test_post_run_write_set_scope_violation_fails(self, tmp_path):
        """Post-run changed_files outside write_set fail the production run path."""
        from ai_workflow_hub.goal_runner import run_goal

        project_id = "test-proj"
        run_id = "run-scope-fail"
        changed_files = ["docs/paper/report.md", "README.md", "secrets.env"]
        write_run_state(tmp_path, project_id, run_id, changed_files)

        goal = {
            "goal_id": "g-test-scope-fail",
            "status": "running",
            "max_batch_retries": 0,
            "batches": [
                {
                    "batch_id": "b1",
                    "objective": "write-set violation batch",
                    "risk_level": "low",
                    "status": "planned",
                    "included_tasks": [],
                    "allowed_files": [],
                    "conflict_registry": {"write_set": ["docs/paper/**"]},
                    "forbidden_files": ["secrets.env"],
                    "acceptance_gates": {},
                },
            ],
            "replan_count": 0,
            "max_replans": 2,
        }

        with patch(
            "ai_workflow_hub.goal_runner.load_goal", return_value=goal
        ), patch(
            "ai_workflow_hub.goal_runner._hub_dir", return_value=tmp_path
        ), patch(
            "ai_workflow_hub.goal_runner.update_goal_status"
        ), patch(
            "ai_workflow_hub.goal_runner.update_batch_status"
        ) as update_batch_status, patch(
            "ai_workflow_hub.goal_runner.all_batches_passed", return_value=False
        ), patch(
            "ai_workflow_hub.cli._execute_run"
        ), patch(
            "ai_workflow_hub.task_queue.add_task", return_value="task-scope-fail"
        ), patch(
            "ai_workflow_hub.goal_runner._discover_run_id", return_value=run_id
        ), patch(
            "ai_workflow_hub.goal_report.generate_goal_report"
        ), patch(
            "ai_workflow_hub.cli.verify_run_evidence",
            return_value={
                "evidence_ok": True,
                "chain_trusted": True,
                "final_report_consistent": True,
            },
        ):
            result = run_goal("g-test-scope-fail", project_id, backend="claude")

        assert result["results"][0]["status"] == "failed"
        assert "README.md" in result["results"][0]["reason"]
        assert "secrets.env" in result["results"][0]["reason"]
        update_batch_status.assert_any_call(
            "g-test-scope-fail", "b1", "failed",
            run_id=run_id,
            review_result=(
                "out of scope: ['README.md', 'secrets.env']; "
                "forbidden scope: ['secrets.env']"
            ),
            changed_files=changed_files,
            diff_scope_ok=False,
        )

"""P1 Security Preflight regression tests."""

from __future__ import annotations

import json
from unittest.mock import patch

from typer.testing import CliRunner

from ai_workflow_hub.cli import app, _structured_recovered_review_verdict


runner = CliRunner()


def test_go_dispatch_rejects_arbitrary_task_spec_verify_before_execute(tmp_path):
    spec_path = tmp_path / "task-spec.json"
    spec_path.write_text(json.dumps({
        "project_id": "proj-sec",
        "title": "Security verify injection",
        "description": "Do not execute arbitrary verification strings",
        "risk_level": "P2",
        "scope": ["src/app.py"],
        "forbidden": [],
        "verify": ["python -c \"print('should not run')\""],
        "mode": "dry-run",
    }), encoding="utf-8")

    with patch("ai_workflow_hub.cli.init_env"), \
         patch("ai_workflow_hub.cli._execute_run") as mock_execute, \
         patch("ai_workflow_hub.cli.add_task") as mock_add_task:
        result = runner.invoke(app, ["go", str(spec_path)])

    assert result.exit_code == 1
    assert "TaskSpec verify[1] rejected" in result.output
    mock_add_task.assert_not_called()
    mock_execute.assert_not_called()


def test_go_dispatch_allows_structured_local_verify(tmp_path):
    from ai_workflow_hub.cli import _verification_commands_from_spec

    commands = _verification_commands_from_spec([
        "python -m pytest tests/test_example.py -q",
        "npm run lint",
    ])

    assert commands == {
        "verify_1": "python -m pytest tests/test_example.py -q",
        "verify_2": "npm run lint",
    }


def test_task_spec_verify_rejects_write_flags():
    import typer
    from ai_workflow_hub.cli import _verification_commands_from_spec

    try:
        _verification_commands_from_spec(["ruff check --fix src"])
    except typer.Exit as exc:
        assert exc.exit_code == 1
    else:
        raise AssertionError("write-producing verify command should be rejected")


def test_recovered_review_exit_zero_blocked_verdict_does_not_pass(tmp_path):
    goal_id = "goal-sec-review"
    project = "proj-sec"
    run_id = "run-sec-review"
    run_dir = tmp_path / "runs" / project / run_id
    run_dir.mkdir(parents=True)
    (run_dir / "diff.patch").write_text("diff --git a/a.py b/a.py\n", encoding="utf-8")
    (run_dir / "state.json").write_text(json.dumps({
        "status": "blocked",
        "review_required": True,
    }), encoding="utf-8")

    goal = {
        "goal_id": goal_id,
        "batches": [{
            "batch_id": "b1",
            "run_id": run_id,
            "evidence_recovered": True,
            "review_required": True,
            "changed_files": ["a.py"],
            "allowed_files": ["a.py"],
        }],
    }
    reviewer_stdout = json.dumps({
        "verdict": "blocked",
        "reason": "independent gate still requires human review",
        "independent_gate_evidence": {
            "diff_scope_ok": True,
            "reviewed_diff": True,
        },
    })

    with patch("ai_workflow_hub.cli.init_env"), \
         patch("ai_workflow_hub.goal_runner.sync_goal_runs"), \
         patch("ai_workflow_hub.goal_store.load_goal", return_value=goal), \
         patch("ai_workflow_hub.config_loader._hub_dir", return_value=tmp_path), \
         patch("ai_workflow_hub.opencode_client.opencode_run",
               return_value={"exit_code": 0, "stdout": reviewer_stdout, "stderr": ""}), \
         patch("ai_workflow_hub.goal_store.update_batch_status") as update_batch_status, \
         patch("ai_workflow_hub.goal_report.generate_goal_report"):
        result = runner.invoke(
            app,
            ["goal", "review-recovered", goal_id, "--apply", "--project", project],
        )

    assert result.exit_code == 0
    update_batch_status.assert_called_once()
    assert update_batch_status.call_args.args[:3] == (goal_id, "b1", "blocked")
    state = json.loads((run_dir / "state.json").read_text(encoding="utf-8"))
    assert state["review_required"] is True
    assert state["reviewer_structured_verdict"] == "blocked"


def test_recovered_review_requires_structured_pass_evidence():
    status, reason, evidence = _structured_recovered_review_verdict({
        "exit_code": 0,
        "stdout": "plain success text",
        "stderr": "",
    })

    assert status == "blocked"
    assert "structured reviewer JSON" in reason
    assert evidence == {}


def test_recovered_review_preserves_non_pass_verdicts():
    for verdict in ("failed", "blocked", "human_required"):
        status, reason, evidence = _structured_recovered_review_verdict({
            "exit_code": 0,
            "stdout": json.dumps({
                "verdict": verdict,
                "reason": f"{verdict} from reviewer",
            }),
            "stderr": "",
        })

        assert status == verdict
        assert verdict in reason
        assert evidence["verdict"] == verdict


def test_recovered_review_pass_requires_independent_gate_evidence():
    status, reason, _ = _structured_recovered_review_verdict({
        "exit_code": 0,
        "stdout": json.dumps({"verdict": "passed", "reason": "looks fine"}),
        "stderr": "",
    })

    assert status == "blocked"
    assert "independent_gate_evidence" in reason

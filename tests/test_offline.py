"""Offline tests: no model or network needed."""

from minion_triage.agent import (
    COORDINATOR_INSTRUCTIONS,
    INSTRUCTION_LIMIT,
    REPRO_INSTRUCTIONS,
    StepTrace,
    TriageOutcome,
    output_contract,
    render_comment,
    render_markdown,
    save_outcome,
    session_for,
)
from minion_triage.schema import ReproCheck, TriageReport
from minion_triage.tools import build_read_tools, build_write_tools


def _report() -> TriageReport:
    return TriageReport(
        issue="openminion/openminion#1",
        title="Crash on start",
        kind="bug",
        severity="high",
        summary="The CLI crashes on start.",
        repro=ReproCheck(
            has_version=True, has_environment=False, has_steps=True,
            has_expected_actual=False, has_evidence=True,
            missing=["Add OS and Python version"],
        ),
        repro_score=3,
        suggested_labels=["bug", "needs-repro"],
        next_action="Ask for environment details.",
        reply_draft="Thanks for the report!",
    )


def test_session_id_is_stable_per_issue():
    assert session_for("openminion/openminion", 236) == "triage-openminion-openminion-236"


def test_tools_build():
    assert len(build_read_tools("a/b")) == 4
    assert len(build_write_tools("a/b", 1, "body", [])) == 1


def test_render_comment_lists_missing_items():
    body = render_comment(_report())
    assert "- [ ] Add OS and Python version" in body
    assert "3/5" in body


def test_render_markdown_includes_trace():
    outcome = TriageOutcome(
        report=_report(),
        traces=[StepTrace("coordinator", 1.2, "s", "t", "r", "completed")],
    )
    md = render_markdown(outcome)
    assert "| coordinator | 1.2 | completed |" in md
    assert "- [ ] Environment" in md


def test_instructions_fit_under_the_runtime_truncation_limit():
    # openminion#811: longer instructions are cut off without an error.
    assert len(COORDINATOR_INSTRUCTIONS) <= INSTRUCTION_LIMIT
    assert len(REPRO_INSTRUCTIONS) <= INSTRUCTION_LIMIT


def test_output_contract_names_every_field():
    # openminion#853: the runtime does not send the schema to the model.
    contract = output_contract(TriageReport)
    for name in (*TriageReport.model_fields, *ReproCheck.model_fields):
        assert f'"{name}"' in contract


def test_save_outcome_writes_utf8_regardless_of_platform_default(tmp_path):
    # Windows defaults to cp1252, which cannot encode the arrows and emoji models often use.
    report = _report().model_copy(update={"title": "crash → boom", "reply_draft": "Thanks 🙏"})
    path = save_outcome(TriageOutcome(report=report, traces=[]), tmp_path)
    assert "crash → boom" in path.read_text(encoding="utf-8")
    assert "Thanks 🙏" in path.read_text(encoding="utf-8")

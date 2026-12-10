"""Typed triage output, validated by OpenMinion's `output_type`."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Kind = Literal["bug", "feature", "docs", "question", "security", "duplicate", "other"]
Severity = Literal["critical", "high", "medium", "low", "unknown"]


class ReproCheck(BaseModel):
    has_version: bool = Field(description="Affected version/commit is stated")
    has_environment: bool = Field(description="OS / Python / provider is stated")
    has_steps: bool = Field(description="Concrete reproduction steps or a minimal example")
    has_expected_actual: bool = Field(description="Expected vs actual behavior is stated")
    has_evidence: bool = Field(description="Logs, traceback, screenshot or request id")
    missing: list[str] = Field(default_factory=list, description="What the reporter should add")


class TriageReport(BaseModel):
    issue: str = Field(description="owner/repo#number")
    title: str
    kind: Kind
    severity: Severity
    summary: str = Field(description="Two-sentence neutral summary of the problem")
    repro: ReproCheck
    repro_score: int = Field(ge=0, le=5, description="Count of true fields in repro")
    suspected_files: list[str] = Field(default_factory=list, description="Repo paths read or found")
    related_issues: list[str] = Field(default_factory=list, description="Possible duplicates, as #n")
    suggested_labels: list[str] = Field(default_factory=list)
    next_action: str = Field(description="One concrete next step for a maintainer")
    reply_draft: str = Field(description="Polite markdown reply to post on the issue")

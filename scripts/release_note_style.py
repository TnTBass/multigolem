"""Shared player-facing release-note checks."""
from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path


DEVELOPMENT_LOG_PATTERNS = [
    (re.compile(r"\bTasks?\s+\d+(?:[–-]\d+)?:", re.IGNORECASE), "task-numbered implementation log"),
    (re.compile(r"\b[A-Za-z0-9_]+Mixin\b"), "mixin implementation detail"),
    (re.compile(r"\bSTREAM_CODEC\b"), "network implementation detail"),
    (re.compile(r"\bALLOW_DAMAGE\b"), "event-hook implementation detail"),
    (re.compile(r"\bTAIL inject\b", re.IGNORECASE), "mixin injection detail"),
    (re.compile(r"\bentrypoint\b", re.IGNORECASE), "loader implementation detail"),
    (re.compile(r"\bdrafted at\b", re.IGNORECASE), "document workflow note"),
    (re.compile(r"\bCodex-reviewed\b", re.IGNORECASE), "agent workflow note"),
    (re.compile(r"\bimplementation plan\b", re.IGNORECASE), "planning workflow note"),
    (re.compile(r"\bdocs/superpowers/"), "internal planning path"),
]


def development_log_findings(lines: Iterable[tuple[int, str]]) -> list[str]:
    findings: list[str] = []
    for line_number, line in lines:
        for pattern, reason in DEVELOPMENT_LOG_PATTERNS:
            match = pattern.search(line)
            if match:
                findings.append(f"line {line_number}: {reason}: {match.group(0)}")
    return findings


def read_loader_notes(path: Path) -> str:
    notes = path.read_text(encoding="utf-8")
    if not notes.strip():
        raise ValueError(f"Loader notes override is empty: {path}.")
    findings = development_log_findings(enumerate(notes.splitlines(), start=1))
    if findings:
        details = "\n".join(f"- {finding}" for finding in findings)
        raise ValueError(
            f"Loader notes override {path} must be written for players/server admins.\n{details}"
        )
    return notes.strip()

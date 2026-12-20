#!/usr/bin/env python3
"""Require release notes to be written for players and server admins."""
from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from release_note_style import development_log_findings, read_loader_notes


DEFAULT_CHANGELOG = Path(__file__).resolve().parent.parent / "CHANGELOG.md"


@dataclass
class CheckResult:
    ok: bool
    message: str


def target_section_from_env() -> str:
    ref_name = os.environ.get("GITHUB_REF_NAME", "")
    if ref_name.startswith("v"):
        return ref_name[1:]
    return "Unreleased"


def section_name_from_header(line: str) -> str | None:
    match = re.match(r"^##\s+(.+?)\s*$", line)
    if not match:
        return None

    name = match.group(1).strip()
    return re.split(r"\s+[—-]\s+", name, maxsplit=1)[0].strip()


def read_section(changelog: Path, section: str) -> list[tuple[int, str]] | None:
    lines = changelog.read_text(encoding="utf-8").splitlines()
    in_section = False
    section_lines: list[tuple[int, str]] = []

    for index, line in enumerate(lines, start=1):
        header = section_name_from_header(line)
        if header is not None:
            if in_section:
                break
            if header == section:
                in_section = True
            continue

        if in_section:
            section_lines.append((index, line))

    return section_lines if in_section else None


def check_changelog(changelog: Path, section: str) -> CheckResult:
    section_lines = read_section(changelog, section)
    if section_lines is None:
        return CheckResult(False, f"Could not find changelog section '{section}' in {changelog}.")

    findings = development_log_findings(section_lines)

    if not findings:
        return CheckResult(True, f"Changelog section '{section}' is written in release-note style.")

    details = "\n".join(f"- {finding}" for finding in findings)
    return CheckResult(
        False,
        "CHANGELOG.md release notes must be written for players/server admins, not as a development log.\n"
        "Rewrite the section to describe visible gameplay changes, admin/config impact, compatibility, and fixes.\n\n"
        f"Flagged development-log markers in section '{section}':\n{details}",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--changelog", type=Path, default=DEFAULT_CHANGELOG)
    parser.add_argument("--section", default=target_section_from_env())
    args = parser.parse_args(argv)

    result = check_changelog(args.changelog, args.section)
    print(result.message, file=sys.stderr if not result.ok else sys.stdout)
    ok = result.ok
    for override in sorted((args.changelog.parent / "changelogs").glob("*/*.md")):
        if override.name in ("fabric.md", "neoforge.md"):
            try:
                read_loader_notes(override)
            except (ValueError, OSError) as error:
                print(error, file=sys.stderr)
                ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
